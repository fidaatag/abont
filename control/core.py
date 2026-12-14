"""Trusted local Core boundary. Channel adapters authenticate the workspace owner."""

import json
import shutil
import sqlite3
from datetime import timedelta
from uuid import uuid4

from control.orchestrator.contracts import canonical_sha
from control.orchestrator.scheduler import parse_time


def identity(prefix):
    return prefix + "-" + uuid4().hex


def binding(room, gate, engine):
    controls = room["controls"]
    return canonical_sha([room["bounty_id"], controls.get("snapshot_id"), controls.get("mandate_id"),
                          gate, room["attempt"], room["opportunity"], room.get("research"),
                          room.get("execution"), room.get("package"), room["reviews"][-1:], controls.get("post_url"),
                          engine.quality, engine.submission, engine.budget])


class Core:
    def __init__(self, engine):
        self.engine = engine
        self.store = engine.store
        self.db = self.store.db

    def now(self):
        return self.engine.clock().isoformat()

    def watch_cycle(self, recipient):
        from control.orchestrator.engine import hold

        def notify(room):
            if hold(room) or room.get("monitor_blocked") or (room["status"] == "AWAITING_RESULT"
                    and not room.get("result_due")) or room["status"] in {
                    "WAITING_HUMAN", "COMPLETED", "BLOCKED", "FAILED", "EXPIRED", "REJECTED"}:
                key = f"job-{room['bounty_id']}-{room['checkpoint_version']}"
                self.store.enqueue(recipient, key, room=room)

        self.store.notify = notify
        self.store.recipient = recipient

    def context(self, room):
        from control.orchestrator.engine import hold

        info = {key: room.get(key) for key in ("bounty_id", "status", "attempt", "mode", "cost_usd")}
        info["title"] = room["opportunity"].get("title")
        info["waiting"] = hold(room)
        if room["status"] == "WAITING_HUMAN" and room.get("resume_to") == "APPROVED":
            info["waiting"] = "authorize"
        info["account_id"] = self.engine.submission.get("account_id")
        info["runtime"] = room.get("runtime")
        if room.get("runtime_sha"):
            models = {}
            for row in self.db.execute(
                    "SELECT role,action,state,detail FROM assignments WHERE bounty=? "
                    "AND detail LIKE '{\"selection\":%' ORDER BY rowid DESC", (room["bounty_id"],)):
                role = "executor" if row["role"] == "session" else row["role"]
                if role not in models:
                    trace = json.loads(row["detail"])["selection"]
                    models[role] = dict(profile=trace["profile"], provider=trace["provider"],
                                        requested=trace["model"], reported=trace["reported"],
                                        identity=trace["identity"], action=row["action"], state=row["state"])
            if models:
                info["models"] = models
        info["package"] = room.get("package")
        info["session_id"] = (room.get("session") or {}).get("session_id")
        info["channel"] = (room.get("research") or {}).get("submission_channel")
        info["checkpoint_version"] = room["checkpoint_version"]
        info["mandate"] = {k: v for k, v in room.get("controls", {}).items() if k != "instruction"}
        info["next"] = info["waiting"] or room.get("not_before") or {
            "DISCOVERED": "scout", "RESEARCHING": "research", "PLANNED": "queue build",
            "EXECUTING": "executor", "REVIEWING": "review", "REVISION_REQUIRED": "queue revision",
            "APPROVED": "check submission", "SUBMITTING": "reserve send", "RECONCILING": "lookup only",
            "SUBMITTED": "await result", "AWAITING_RESULT": "record result",
        }.get(room["status"], "inspect checkpoint")
        if info["waiting"] in {"selection", "plan", "preview", "authorize"}:
            info["approval"] = self.approval(room, info["waiting"])
        info["last"] = self.store.events(room["bounty_id"])[-1]
        if room.get("controls"):
            info["gates"] = room["controls"]["gates"]
        if room.get("research"):
            info["strategy"] = room["research"]["strategy"]
        if room.get("execution"):
            info["preview"] = "rooms/" + room["bounty_id"] + "/" + (room["package"]["directory"] + "/" if room.get("package") else "") + "deliverables/"
        if room["reviews"]:
            info["review"] = room["reviews"][-1]["decision"]
        if room.get("execution"):
            info["execution_sha256"] = canonical_sha(room["execution"])
        for key in ("result", "claim", "payment", "result_due", "monitor_blocked", "not_before"):
            if room.get(key):
                info[key] = room[key]
        if room.get("monitor_blocked"):
            info["next"] = "check result source or resume monitoring"
        if room.get("receipt"):
            info["receipt"] = room["receipt"]
        return info

    def request(self, source, request_id, payload, execute):
        key = (source, request_id or identity("req"))
        digest = canonical_sha(payload)
        row = self.db.execute("SELECT * FROM requests WHERE source=? AND request_id=?", key).fetchone()
        if row:
            if row["digest"] != digest:
                raise ValueError("Request ID sudah digunakan untuk isi berbeda")
            if row["result"] is None:
                raise ValueError("Request belum selesai. Periksa /status dan /logs sebelum melanjutkan")
            record = json.loads(row["result"])
            if "error" in record:
                raise ValueError(record["error"])
            return record["output"]
        self.store.request = "/".join(key)
        with self.db:
            self.db.execute("INSERT INTO requests VALUES(?,?,?,?,NULL)", (*key, digest, self.now()))
            self.store.audit(self.now(), "request", {"channel": source.partition("-")[0] if source.startswith("telegram-") else "local",
                                                "action": payload["action"]})
        try:
            output = execute()
        except (ValueError, OSError) as exc:
            self.finish(key, {"error": str(exc)})
            raise
        self.finish(key, {"output": output})
        return output

    def finish(self, key, result):
        with self.db:
            self.db.execute("UPDATE requests SET result=? WHERE source=? AND request_id=?",
                            (json.dumps(result), *key))

    def control(self, command):
        flags = self.store.flags()
        if command == "stop":
            flags.update(stopped=True)
        elif command.endswith(" submit"):
            flags.update(submit_paused=command.startswith("pause"))
        else:
            flags.update(paused=command == "pause", stopped=False if command == "resume" else flags["stopped"])
        flags["changed_at"] = self.now()
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES(1,?)", (json.dumps(flags),))
            if command == "stop":
                self.db.execute("UPDATE chat SET data=json_remove(data,'$.schedule') WHERE id=1")
            self.store.audit(self.now(), "control", {"command": command, **flags})
        return flags

    def approval(self, room, gate, *, decision=None, expected=None):
        digest = binding(room, gate, self.engine)
        now = self.now()
        args = (room["bounty_id"], gate, digest, self.store.operator, now)
        row = self.db.execute(
            "SELECT * FROM approvals WHERE bounty=? AND gate=? AND digest=? AND operator=? "
            "AND expires>? AND decision IS NULL", args).fetchone()
        if decision:
            if not row or (expected and expected != row["id"]):
                raise ValueError("Approval kedaluwarsa atau berbeda. Periksa /progress")
            cursor = self.db.execute("UPDATE approvals SET decision=?,decided=?,request=? "
                                     "WHERE id=? AND decision IS NULL",
                                     (decision, now, self.store.request, row["id"]))
            if not cursor.rowcount:
                raise ValueError("Approval sudah dipakai")
            return row["id"]
        if not row:
            expires = min(parse_time(room["opportunity"]["deadline_at"]),
                          self.engine.clock() + timedelta(hours=24)).isoformat()
            identifier = identity("ap")
            with self.db:
                self.db.execute("INSERT INTO approvals VALUES(?,?,?,?,?,?,?,NULL,NULL,NULL)",
                                (identifier, *args, expires))
            return {"id": identifier, "gate": gate, "digest": digest, "expires": expires}
        return {k: row[k] for k in ("id", "gate", "digest", "expires")}

    def inspect(self, after=0, bounty=None):
        events = [dict(row) for row in self.db.execute(
            "SELECT id,at,kind,detail FROM control_events WHERE id>? ORDER BY id LIMIT 100", (after,))]
        workers = [dict(row) for row in self.db.execute(
            "SELECT id,bounty,role,action,started,heartbeat,expires,state,detail FROM assignments "
            "WHERE ? IS NULL OR bounty=? ORDER BY rowid DESC LIMIT 20", (bounty, bounty))]
        return {"events": events, "assignments": workers, "control": self.store.flags()}

    def doctor(self):
        worker = self.engine.worker
        command = getattr(worker, "command", [])
        runtime = getattr(worker, "runtime", None)
        profiles = {role: dict(profile=r["profile"], provider=r["provider"], model=r["model"],
                               executable=bool(shutil.which(r["worker"][0])))
                    for role, r in getattr(runtime, "routes", {}).items()}
        return {"profiles": profiles, "sqlite": self.db.execute("PRAGMA quick_check(1)").fetchone()[0],
                "schema": self.db.execute("PRAGMA user_version").fetchone()[0],
                "disk_free_bytes": shutil.disk_usage(self.engine.workspace).free,
                "worker_executable": bool(command and shutil.which(command[0])),
                "workers": self.store.workers(), "control": self.store.flags(),
                "provider_verified": False, "sqlite_version": sqlite3.sqlite_version}
