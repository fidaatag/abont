"""Route typed worker results through the durable MakeFun lifecycle."""

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from control.core import binding, identity
from control.intent import named_target, parse
from . import artifacts, evidence, operations, outcomes
from .dispatcher import ModelError, RejectedResult, StaleResult
from .contracts import canonical_sha, check_review, validate
from .recovery_manager import project, room_path
from .retry_manager import reconciliation_at, retry_at
from .scheduler import parse_time, select, within_deadline
from .state_machine import AUTOMATIC, BEFORE_SEND


def permitted(room):
    controls = room.get("controls", {})
    if room["mode"] == "live" and not controls.get("mandate_id"):
        return False
    if controls.get("allow_submit") is not True:
        return False
    # Revalidate older grants, including already queued jobs. Explicit preview
    # decisions are bound separately by digest and version.
    if controls.get("approval_digest") and controls.get("decision_id"):
        return True
    if "instruction" not in controls:
        return room["mode"] == "simulation" and not controls.get("mandate_id")
    if not isinstance(controls["instruction"], str):
        return False
    try:
        target = named_target(controls["instruction"])
        if target and len(target) > 1 and not target.isdigit() and "@scout-" not in target:
            if target != room["bounty_id"]:
                return False
        return parse(controls["instruction"], "work").allow_submit
    except ValueError:
        return False


def hold(room):
    controls = room.get("controls")
    state = room["status"]
    if state not in BEFORE_SEND:
        return None
    if not controls:
        return "preview" if state == "APPROVED" and room["mode"] == "live" else None
    if controls.get("cancelled"):
        return "cancelled"
    if controls.get("paused"):
        return "paused"
    if (state == "APPROVED" and room["opportunity"].get("requires_manual_post")
            and controls.get("post_attempt") != room["attempt"]):
        return "post"
    if state == "APPROVED" and not permitted(room):
        return "preview"
    if state in controls["gates"]:
        return controls["gates"][state]
    if state == "APPROVED" and controls.get("version") not in (None, room["attempt"]):
        return "preview"
    return None


def utc_now():
    return datetime.now(timezone.utc)


def read_policies(path):
    budget = validate("budget", json.loads((path / "budget.json").read_text()))
    quality = validate("quality", json.loads((path / "quality.json").read_text()))
    submission = validate("submission-policy", json.loads((path / "submission.json").read_text()))
    if sum(Decimal(str(weight)) for weight in quality["weights"].values()) != 100:
        raise ValueError("quality weights must sum to 100")
    return budget, quality, submission


class Engine:
    def __init__(self, workspace, store, worker, policies, clock=utc_now):
        self.workspace = workspace
        self.store = store
        self.worker = worker
        self.budget, self.quality, self.submission = policies
        self.clock = clock

    def sync(self, room):
        project(self.workspace, room, self.store.events(room["bounty_id"]))
        return room

    def save(self, room, state, detail, **fields):
        return self.sync(self.store.update(room, state, self.clock().isoformat(), detail, **fields))

    def add(self, opportunity, controls=None):
        validate("opportunity", opportunity)
        room_path(self.workspace, opportunity["bounty_id"])
        if controls is None:
            controls = self.import_controls()
        runtime = getattr(self.worker, "runtime", None)
        pin = runtime.fingerprint if runtime and runtime.routes else None
        self.store.add(opportunity, self.clock().isoformat(), self.submission["mode"], controls, pin)
        return self.sync(self.store.get(opportunity["bounty_id"]))

    def catalog(self, chat=False):
        flags = self.store.flags()
        if flags["paused"] or flags["stopped"] or self.store.workers():
            raise ValueError("Scout belum tersedia. Periksa /workers dan /status")
        context = {"budget": self.budget, "remaining_cost_usd": 0, "submission": self.submission}
        if chat:
            context["chat"] = True
        catalog, cost = self.worker.call("scout", "discover", self.workspace, context)
        flags = self.store.flags()
        if flags["stopped"] or flags["paused"]:
            raise ValueError("Pencarian ditahan oleh operator")
        if cost:
            raise ValueError("discovery adapter must report zero cost")
        validate("catalog", catalog)
        ids = [item["bounty_id"] for item in catalog]
        if len(set(ids)) != len(ids):
            raise ValueError("discovery returned duplicate bounty IDs")
        return catalog

    def import_controls(self):
        if self.submission["mode"] == "live":
            return {"allow_submit": False, "gates": {"APPROVED": "preview"},
                    "mandate_id": identity("mandate"), "action": "import"}
        return None

    def discover(self):
        catalog = self.catalog()
        existing = {room["bounty_id"] for room in self.store.all()}
        return [self.add(item, self.import_controls()) for item in catalog if item["bounty_id"] not in existing]

    def tick(self, bounty_id=None, *, background=False):
        flags = self.store.flags()
        if self.store.workers():
            return None

        def ready(r):
            if r["status"] not in AUTOMATIC or hold(r):
                return False
            if r["status"] in {"RECONCILING", "SUBMITTED"}:
                return True
            if flags["paused"] or flags["stopped"]:
                return False
            return not (flags["submit_paused"] and r["status"] in {"APPROVED", "SUBMITTING"})

        rooms = [self.store.get(bounty_id)] if bounty_id else self.store.all()
        candidates = [r for r in rooms if ready(r)]
        while candidates:
            room = select(candidates, self.clock(), self.budget)
            if room is None:
                return None
            try:
                return self.advance(room)
            except (ValueError, OSError):
                if not background or self.store.get(room["bounty_id"])["checkpoint_version"] != room["checkpoint_version"]:
                    raise
                # Leave the checkpoint intact for recovery with the original configuration.
                self.store.audit(self.clock().isoformat(), "deferred", {"bounty": room["bounty_id"],
                                                                        "stage": room["status"]})
                candidates.remove(room)
        return None

    def advance(self, room):
        if room["status"] in BEFORE_SEND and not operations.allowed(self, room):
            return self.save(room, "BLOCKED", "Schedule expired, stopped or changed", resume_to=room["status"])
        controls = room.get("controls", {})
        if room["status"] in {"APPROVED", "SUBMITTING"} and (controls or room["mode"] == "live"):
            if not permitted(room):
                if room["status"] == "SUBMITTING":
                    return self.save(room, "APPROVED", "Unconfirmed mandate. Review before send",
                                     live_approved_sha=None, preflight_at=None,
                                     intent=None, prior_intent=room.get("intent"))
                return None
            if room["mode"] == "live" and not self.submission.get("account_id"):
                raise ValueError("Set account_id pada submission.json sebelum kirim live")
            if controls.get("approval_digest") and controls["approval_digest"] != binding(room, "preview", self):
                raise ValueError("Kandidat atau policy berubah. Periksa kembali approval")
            if controls.get("policy_sha") and controls["policy_sha"] != canonical_sha(
                    [self.budget, self.quality, self.submission]):
                raise ValueError("Policy berubah. Periksa kembali mandat")
        if room["mode"] != self.submission["mode"]:
            raise ValueError("restore the room submission mode or use a separate workspace")
        state = room["status"]
        runtime = getattr(self.worker, "runtime", None)
        if runtime and room.get("runtime_sha") and room["runtime_sha"] != runtime.fingerprint:
            raise ValueError("Restore original runtime profile")
        if runtime and runtime.routes and not room.get("runtime_sha") and state in {"DISCOVERED", "RESEARCHING", "PLANNED"}:
            room = self.save(room, state, "Pinned role profiles for legacy room", runtime_sha=runtime.fingerprint)
        if state in {"APPROVED", "SUBMITTING", "REVIEWING"} and not room.get("package"):
            return self.save(room, "BLOCKED", "Legacy candidate needs package verification", resume_to=state)
        if state in BEFORE_SEND and room["cost_usd"] > self.budget["max_cost_usd"]:
            return self.save(room, "FAILED", "Recorded cost exceeds budget")
        if state in BEFORE_SEND and controls.get("max_cost_usd", self.budget["max_cost_usd"]) < self.budget["max_cost_usd"]:
            raise ValueError("Budget saat ini melebihi mandat")
        if state in BEFORE_SEND and not within_deadline(room, self.clock(), self.budget):
            return self.save(room, "EXPIRED", "Deadline buffer has been reached")
        if room.get("not_before") and parse_time(room["not_before"]) > self.clock():
            return None
        self.sync(room)
        if state in {"EXECUTING", "REVIEWING", "REVISION_REQUIRED", "APPROVED", "SUBMITTING"}:
            elapsed = (self.clock() - parse_time(room["execution_started_at"])).total_seconds()
            if elapsed >= self.budget["max_execution_time_minutes"] * 60:
                return self.save(room, "FAILED", "Execution time budget exhausted")
        routes = {
            "DISCOVERED": self.scout, "RESEARCHING": self.research,
            "PLANNED": self.start_execution, "EXECUTING": self.execute,
            "REVIEWING": self.review, "REVISION_REQUIRED": self.start_execution,
            "APPROVED": self.prepare_submission, "SUBMITTING": self.send,
            "RECONCILING": self.reconcile, "SUBMITTED": self.await_result,
        }
        try:
            return routes[state](room)
        except StaleResult:
            return None

    def call(self, room, role, action, schema, timeout_override=None, folder=None):
        context = {
            "room": room, "budget": self.budget, "quality": self.quality,
            "submission": self.submission,
            "remaining_cost_usd": max(0, self.budget["max_cost_usd"] - room["cost_usd"]),
        }
        if role == "results":
            context["remaining_cost_usd"] = 0
        timeout = timeout_override if timeout_override is not None else self.budget["worker_timeout_seconds"]
        if room["status"] in BEFORE_SEND:
            deadline = parse_time(room["opportunity"]["deadline_at"])
            timeout = min(timeout, (deadline - self.clock()).total_seconds() -
                          self.budget["deadline_buffer_minutes"] * 60)
        if room["status"] in BEFORE_SEND and room.get("execution_started_at"):
            elapsed = (self.clock() - parse_time(room["execution_started_at"])).total_seconds()
            timeout = min(timeout, self.budget["max_execution_time_minutes"] * 60 - elapsed)
        if timeout <= 0:
            raise ValueError("no execution time remaining")
        try:
            value, cost = self.worker.call(role, action, folder or room_path(self.workspace, room["bounty_id"]),
                                           context, timeout)
        except RejectedResult as error:
            if error.cost:
                total = Decimal(str(room["cost_usd"])) + Decimal(str(error.cost))
                room.update(self.save(room, room["status"], "Rejected worker result cost", cost_usd=float(total)))
            raise
        if cost:
            total = Decimal(str(room["cost_usd"])) + Decimal(str(cost))
            room.update(self.save(room, room["status"], "Worker reported cost", cost_usd=float(total)))
            if role == "results":
                raise ValueError("Result lookup must be free")
            if total > Decimal(str(self.budget["max_cost_usd"])) and room["status"] != "RECONCILING":
                raise ValueError("reported cost exceeds the configured budget")
        if schema is None:
            if not isinstance(value, dict):
                raise ValueError("Expected an adapter report")
            return value
        validate(schema, value)
        if schema != "scout" and value["bounty_id"] != room["bounty_id"]:
            raise ValueError("worker result targets another bounty")
        return value

    def failure(self, room, error):
        failures = room["failures"] + 1
        due = retry_at(self.clock(), failures, self.budget)
        if room["cost_usd"] > self.budget["max_cost_usd"]:
            return self.save(room, "FAILED", "Reported cost exceeded the configured budget", failures=failures)
        if isinstance(error, ModelError):
            return self.save(room, "BLOCKED", str(error), failures=failures, resume_to=room["status"])
        state = room["status"] if due else "FAILED"
        return self.save(room, state, str(error), failures=failures, not_before=due)

    def scout(self, room):
        try:
            scout = self.call(room, "scout", "run", "scout")
            matches = [item for item in scout["opportunities"] if item["bounty_id"] == room["bounty_id"]]
            if len(matches) != 1:
                raise ValueError("shortlist must include the selected opportunity exactly once")
            item = matches[0]
            for field in ("source_url", "deadline_at", "reward_usd"):
                if item[field] != room["opportunity"][field]:
                    raise ValueError(f"scout changed the source {field}")
        except (OSError, ValueError) as exc:
            return self.failure(room, exc)
        if item["estimated_cost_usd"] > self.budget["max_cost_usd"]:
            return self.save(room, "REJECTED", "Estimated cost exceeds the budget", scout=scout)
        if item["decision"] == "BLOCKED":
            return self.save(room, "BLOCKED", item["reason"], scout=scout, resume_to="DISCOVERED")
        state = "RESEARCHING" if item["decision"] == "PROCEED" else "REJECTED"
        return self.save(room, state, item["reason"], scout=scout, failures=0, not_before=None)

    def research(self, room):
        try:
            result = self.call(room, "research", "run", "research")
            if (room["opportunity"].get("requires_bundle") and result["decision"] == "PROCEED"
                    and not any(c["kind"] == "transcript" for c in result["requirements"])):
                raise ValueError("Bundle required: research must include a transcript criterion")
            ids = {criterion["id"] for criterion in result["requirements"]}
            if len(ids) != len(result["requirements"]):
                raise ValueError("requirement IDs must be unique")
            if result["decision"] == "PROCEED" and not (ids and result["acceptance_criteria"]):
                raise ValueError("an accepted research brief needs requirements and acceptance criteria")
        except (OSError, ValueError) as exc:
            return self.failure(room, exc)
        state = {"PROCEED": "PLANNED", "REJECT": "REJECTED", "BLOCKED": "BLOCKED"}[result["decision"]]
        return self.save(room, state, result["reason"], research=result, failures=0, not_before=None,
                         resume_to="RESEARCHING" if state == "BLOCKED" else None)

    def start_execution(self, room):
        runtime = getattr(self.worker, "runtime", None)
        needs_session = evidence.recorded(room)
        try:
            if runtime:
                runtime.check(needs_session, room["mode"] == "live")
            fingerprint = runtime.fingerprint if runtime else "in-process"
            if room.get("runtime_sha", fingerprint) != fingerprint:
                raise ValueError("Restore original runner profile")
            if (needs_session or room["mode"] == "live") and room.get("kit_checked_for") != room["attempt"] + 1:
                report = self.call(room, "kit", "inspect", None)
                evidence.require(report, compatible=True, eligible=True, bounty_id=room["bounty_id"],
                                 requires_recording=bool(needs_session), human_required=False,
                                 scope="execution", channel=room["research"]["submission_channel"])
                if room["mode"] == "live":
                    if not self.submission.get("account_id", "").strip():
                        raise ValueError("Configure account_id before building")
                    evidence.require(report, account_id=self.submission["account_id"])
                version = evidence.label(report, "kit_version")
                if version != room["opportunity"].get("kit_version", version):
                    raise ValueError("Incompatible kit version")
                return self.save(room, room["status"], "Kit and recording scope checked",
                                 runtime_sha=fingerprint, kit_checked_for=room["attempt"]+1,
                                 kit_version=version, failures=0, not_before=None)
            if needs_session:
                rules = room["research"].get("recording", {})
                if rules.get("human_required") or rules.get("scope", "execution") != "execution":
                    raise ValueError("Recording needs human action or earlier history")
                if not room.get("session") and (room["attempt"] or room.get("execution_history")):
                    raise ValueError("Cannot reconstruct missing session")
            if runtime and not room.get("capabilities"):
                report = self.call(room, "executor", "probe", None)
                return self.save(room, room["status"], "Runtime capabilities checked",
                                 runtime=runtime.executor_name, runtime_sha=fingerprint,
                                 capabilities=evidence.capabilities(room, report), failures=0, not_before=None)
        except (OSError, ValueError) as exc:
            return self.save(room, "BLOCKED", str(exc), resume_to=room["status"])
        return self.save(room, "EXECUTING", "Execution attempt queued",
                         runtime_sha=fingerprint, runtime=runtime.executor_name if runtime else "in-process",
                         session_key=room.get("session_key") or identity("session"),
                         request_id=room.get("request_id") or self.store.request or identity("job"),
                         attempt=room["attempt"] + 1, execution=None, intent=None,
                         package=None, draft=None, session_ready=False, preflight_at=None,
                         failures=0, not_before=None, live_approved_sha=None,
                         execution_started_at=room.get("execution_started_at") or self.clock().isoformat())

    def execute(self, room):
        root = room_path(self.workspace, room["bounty_id"])
        recorded = evidence.recorded(room)
        if recorded and room.get("session_ready") and not room.get("session"):
            return self.save(room, "BLOCKED", "Missing original recording", resume_to="EXECUTING")
        if not room.get("runtime_sha") or not room.get("session_key"):
            return self.save(room, "BLOCKED", "Legacy build needs original session and runtime verification",
                             resume_to="EXECUTING")
        try:
            if recorded and not room.get("session_ready"):
                action = "resume" if room.get("session") else "start"
                report = self.call(room, "session", action, None)
                session = evidence.session(room, report, self.clock().isoformat())
                return self.save(room, "EXECUTING", "Session verified before build", session=session,
                                 session_ready=True, failures=0, not_before=None)
            with artifacts.stage(root, room) as working:
                path = Path(working)
                proof = None
                if room.get("draft"):
                    report = self.call(room, "kit", "bundle", None, folder=path)
                    execution, proof = evidence.bundle(room, report, path)
                else:
                    if recorded:
                        report = self.call(room, "session", "execute", None, folder=path)
                        evidence.require(report, session_id=room["session"]["session_id"],
                                         attempt=room["attempt"], recording=True)
                        execution = validate("execution", report.get("execution"))
                    else:
                        execution = self.call(room, "executor", "run", "execution", folder=path)
                    evidence.require(execution, attempt=room["attempt"], bounty_id=room["bounty_id"])
                    if recorded or room["mode"] == "live":
                        name, _ = artifacts.snapshot(root, path, execution, "drafts")
                        return self.save(room, "EXECUTING", "Draft saved for independent packaging",
                                         draft=dict(directory=name, execution=execution),
                                         failures=0, not_before=None)
                package = artifacts.freeze(root, path, execution, proof)
            artifacts.preview(root, package, execution, room["execution_history"])
        except (OSError, ValueError) as exc:
            if room["cost_usd"] > self.budget["max_cost_usd"]:
                return self.failure(room, exc)
            if room.get("draft") or (recorded and not room.get("session_ready")):
                return self.save(room, "BLOCKED", str(exc), resume_to="EXECUTING")
            return self.failure(room, exc)
        return self.save(room, "REVIEWING", "Candidate and package frozen", execution=execution,
                         package=package, packages=[*room.get("packages", []), package], draft=None,
                         execution_history=[*room["execution_history"], execution], failures=0, not_before=None)

    def revise(self, room, message, **fields):
        controls = dict(fields.get("controls", room.get("controls", {})))
        if controls.get("approval_digest"):
            controls.pop("approval_digest")
            controls.update(allow_submit=False, version=None, gates=dict(controls["gates"], APPROVED="preview"))
            fields["controls"] = controls
        limit = self.budget["max_revisions"]
        if room["attempt"] > min(limit, room.get("controls", {}).get("max_revisions", limit)):
            return self.save(room, "FAILED", "Revision limit reached. " + message, **fields)
        return self.save(room, "REVISION_REQUIRED", message, **fields)

    def review(self, room):
        try:
            folder = room_path(self.workspace, room["bounty_id"])
            artifacts.verify(folder, room)
        except (OSError, ValueError) as exc:
            return self.revise(room, str(exc))
        try:
            result = self.call(room, "reviewer", "run", "review")
            artifacts.verify(folder, room)
            verdict = check_review(room["execution"], room["research"], result, self.quality)
        except (OSError, ValueError) as exc:
            return self.failure(room, exc)
        previous = [entry for entry in room["reviews"] if entry["iteration"] != verdict["iteration"]]
        fields = {"reviews": [*previous, verdict], "failures": 0, "not_before": None}
        if verdict["decision"] == "REVISE":
            return self.revise(room, "Quality gate requests targeted revision", **fields)
        if verdict["decision"] == "BLOCKED":
            return self.save(room, "BLOCKED", "Review cannot evaluate a mandatory criterion",
                             resume_to="REVIEWING", **fields)
        return self.save(room, "APPROVED", "Hard requirements and minimum score passed", **fields)

    def prepare_submission(self, room):
        try:
            artifacts.verify(room_path(self.workspace, room["bounty_id"]), room)
            review = check_review(room["execution"], room["research"], room["reviews"][-1], self.quality)
        except (OSError, ValueError) as exc:
            return self.revise(room, str(exc))
        mode = self.submission["mode"]
        execution_sha = canonical_sha(room["execution"])
        if mode == "live" and not self.submission.get("account_id", "").strip():
            return self.save(room, "BLOCKED", "Missing effective account", resume_to="APPROVED")
        if mode == "live" and self.submission["live_approval"] == "per-room":
            if (room.get("live_approved_sha") != execution_sha or
                    room.get("authorized_package") != canonical_sha(evidence.identity(room, self.submission))):
                return self.save(room, "WAITING_HUMAN", "Live approval required for this candidate",
                                 resume_to="APPROVED")
        intent = {
            "bounty_id": room["bounty_id"], "execution_sha256": execution_sha, "mode": mode,
            **evidence.identity(room, self.submission),
            "review_sha256": canonical_sha(review), "created_at": self.clock().isoformat(),
        }
        intent["intent_id"] = canonical_sha(intent)
        validate("intent", intent)
        return self.save(room, "SUBMITTING", "Submission intent persisted", intent=intent)

    def daily_usage(self, include_queued=False):
        return operations.usage(self, operations.active(self.store), include_queued)["daily_used"]

    def send(self, room):
        wait = operations.check_send(self, room)
        if wait:
            return wait
        if room["intent"]["mode"] != self.submission["mode"]:
            return self.save(room, "WAITING_HUMAN", "Mode changed after intent was created", resume_to="SUBMITTING")
        if self.submission["mode"] == "live" and self.submission["live_approval"] == "per-room":
            if room.get("live_approved_sha") != room["intent"]["execution_sha256"]:
                return self.save(room, "WAITING_HUMAN", "Approval policy changed before send",
                                 resume_to="APPROVED")
        try:
            artifacts.verify(room_path(self.workspace, room["bounty_id"]), room)
            review = check_review(room["execution"], room["research"], room["reviews"][-1], self.quality)
            if canonical_sha(review) != room["intent"]["review_sha256"]:
                raise ValueError("review or quality policy changed after intent")
        except (OSError, ValueError) as exc:
            return self.revise(room, str(exc))
        intent = room["intent"]
        try:
            evidence.require(intent, **evidence.identity(room, self.submission),
                             execution_sha256=canonical_sha(room["execution"]), bounty_id=room["bounty_id"])
            if canonical_sha({k:v for k,v in intent.items() if k != "intent_id"}) != intent["intent_id"]:
                raise ValueError("Invalid intent identity")
            if room["mode"] == "live":
                if self.submission["live_approval"] == "per-room":
                    expected = canonical_sha(evidence.identity(room, self.submission))
                    if room.get("authorized_package") != expected:
                        raise ValueError("Live permission does not cover this package")
                if not room["package"].get("proof"):
                    raise ValueError("Missing verified kit output")
                stamp = room.get("preflight_at")
                if not stamp or not 0 <= (self.clock()-parse_time(stamp)).total_seconds() < 60:
                    started = self.clock()
                    report = self.call(room, "kit", "preflight", None,
                                       timeout_override=min(60, self.budget["worker_timeout_seconds"]))
                    evidence.preflight(room, report)
                    if not 0 <= (self.clock() - started).total_seconds() < 60:
                        raise ValueError("Preflight expired before response")
                    return self.save(room, "SUBMITTING", "Account, package and destination checked",
                                     preflight_at=started.isoformat(), not_before=None)
        except (ValueError, OSError) as exc:
            return self.save(room, "BLOCKED", str(exc), resume_to="SUBMITTING", preflight_at=None)
        wait = operations.check_send(self, room)
        if wait:
            return wait
        send_time = self.clock()
        cutoff = parse_time(room["opportunity"]["deadline_at"]) - send_time
        available = cutoff.total_seconds() - self.budget["deadline_buffer_minutes"] * 60
        elapsed = (send_time - parse_time(room["execution_started_at"])).total_seconds()
        timeout = min(self.budget["worker_timeout_seconds"], available,
                      self.budget["max_execution_time_minutes"] * 60 - elapsed)
        if timeout <= 0:
            return self.save(room, "FAILED", "Time budget exhausted before send")
        room = self.save(room, "RECONCILING", "Submit call reserved durably before dispatch",
                         reconcile_checks=0, send_reserved_at=send_time.isoformat(), not_before=None)
        return self.finish_submission(room, "send", timeout)

    def finish_submission(self, room, action, timeout=None):
        try:
            result = self.call(room, "submitter", action, "submission", timeout_override=timeout)
            intent = room["intent"]
            bindings = ("bounty_id", "intent_id", "execution_sha256", "mode")
            if "package_sha256" in intent:
                bindings += evidence.FIELDS
            elif room["mode"] == "live":
                raise ValueError("Legacy receipt needs manual verification")
            evidence.require(result, **{key: intent[key] for key in bindings})
            if result["outcome"] == "VERIFIED":
                receipt = validate("receipt", result["receipt"])
                evidence.require(receipt, **{key: intent[key] for key in bindings})
                return self.save(room, "SUBMITTED", "Receipt verified for the persisted intent",
                                 receipt=receipt, receipt_at=self.clock().isoformat(), not_before=None)
            if result["outcome"] == "REJECTED":
                return self.save(room, "FAILED", "Provider reports a definitive rejection", not_before=None)
            detail = "Submission receipt is pending"
        except (OSError, ValueError) as exc:
            detail = f"Submission outcome uncertain. {exc}"
        checks = room["reconcile_checks"]
        if checks >= self.budget["max_reconciliation_checks"]:
            return self.save(room, "WAITING_HUMAN", detail, resume_to="RECONCILING", not_before=None)
        return self.save(room, "RECONCILING", detail, not_before=reconciliation_at(self.clock(), self.budget))

    def reconcile(self, room):
        if (room["intent"]["mode"] != self.submission["mode"] or
                (room["mode"] == "live" and (not room["intent"].get("account_id") or
                 room["intent"]["account_id"] != self.submission.get("account_id")))):
            return self.save(room, "WAITING_HUMAN", "Restore original provider mode before lookup",
                             resume_to="RECONCILING")
        if room["reconcile_checks"] >= self.budget["max_reconciliation_checks"]:
            return self.save(room, "WAITING_HUMAN", "Receipt lookup allowance already reserved",
                             resume_to="RECONCILING", not_before=None)
        room = self.save(room, "RECONCILING", "Receipt lookup reserved",
                         reconcile_checks=room["reconcile_checks"] + 1)
        return self.finish_submission(room, "reconcile")

    def await_result(self, room):
        return self.save(room, "AWAITING_RESULT", "Receipt stored, awaiting the final bounty result")

    def record_result(self, room, outcome, source, amount=None, currency=None):
        if room["status"] != "AWAITING_RESULT":
            raise ValueError("only a room with a verified receipt can record a final result")
        if outcome not in {"WON", "LOST", "CANCELLED"} or not source.strip():
            raise ValueError("a final result needs a source")
        result = {"outcome": outcome, "source": source, "recorded_at": self.clock().isoformat(),
                  "mode": room["intent"]["mode"]}
        value = outcomes.money(amount, currency)
        if value and outcome != "WON":
            raise ValueError("Only a win can record an award")
        result.update(value)
        return self.save(room, "COMPLETED", "Final bounty result recorded", result=result,
                         result_due=None, monitor_blocked=False)

    def authorize(self, room, sha, approval=None):
        if (room["status"] != "WAITING_HUMAN" or room.get("resume_to") != "APPROVED"
                or self.submission["mode"] != "live" or sha != canonical_sha(room["execution"])):
            raise ValueError("no pending live approval for this execution")
        artifacts.verify(room_path(self.workspace, room["bounty_id"]), room)
        if approval:
            from control.core import Core
            Core(self).approval(room, "authorize", decision="authorize", expected=approval)
        return self.save(room, "APPROVED", "Operator approved this exact execution for live submission",
                         authorized_package=canonical_sha(evidence.identity(room, self.submission)),
                         live_approved_sha=sha, resume_to=None, not_before=None)

    def resume(self, room):
        if room["status"] == "AWAITING_RESULT" and room.get("monitor_blocked"):
            return self.save(room, "AWAITING_RESULT", "Operator resumed result monitoring",
                             result_errors=0, monitor_blocked=False, result_due=self.clock().isoformat())
        target = room.get("resume_to")
        if room["status"] not in {"BLOCKED", "WAITING_HUMAN"} or target not in AUTOMATIC:
            raise ValueError("no resumable checkpoint")
        if room["status"] == "WAITING_HUMAN" and target == "APPROVED":
            raise ValueError("use authorize with the exact candidate hash")
        fields = {"resume_to": None, "not_before": None, "failures": 0}
        if target == "RECONCILING":
            fields["reconcile_checks"] = 0
        return self.save(room, target, "Operator resumed the recorded checkpoint", **fields)
