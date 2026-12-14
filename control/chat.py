"""Workspace-scoped operator commands. All mutations run under workspace_lock."""

import json
import re
from datetime import timedelta, timezone

from control.core import Core, identity, binding
from control.intent import named_target, parse
from control.orchestrator.contracts import canonical_sha
from control.orchestrator.engine import hold
from control.orchestrator import operations, outcomes
from control.orchestrator.scheduler import parse_time, within_deadline
from control.orchestrator.state_machine import AUTOMATIC, BEFORE_SEND

MODES = {"manual", "semi-auto", "auto"}
COMMANDS = ("help status mode scout filter select research plan execute review revise "
            "approve reject submit workers jobs queue progress pause resume retry cancel "
            "stop policy report history doctor diagnose logs context work").split()
WIB = timezone(timedelta(hours=7))


def filters(message, previous=None):
    result = dict(previous or {})
    if re.search(r"\b(free|gratis)\b", message):
        result["free"] = True
    if re.search(r"\b(open|terbuka)\b", message):
        result["open"] = True
    if "server" in message or "vps" in message or "hilangkan" in message:
        result["hands_off"] = True
    span = re.search(r"\$?(\d+(?:\.\d+)?)\s*(?:[-–—]|sampai)\s*\$?(\d+(?:\.\d+)?)", message)
    if span:
        result.update(min_reward=float(span[1]), max_reward=float(span[2]))
    for match in re.finditer(r"--(min-reward|max-reward|min-hours)\s+(\d+(?:\.\d+)?)", message):
        result[match[1].replace("-", "_")] = float(match[2])
    hours = re.search(r"minimal (\d+) jam", message)
    if hours:
        result["min_hours"] = int(hours[1])
    if result.get("min_reward", 0) > result.get("max_reward", float("inf")):
        raise ValueError("Rentang reward terbalik")
    return result


def matches(item, rules, now):
    reward = item["reward_usd"]
    deadline = parse_time(item["deadline_at"])
    return (rules.get("min_reward", 0) <= reward <= rules.get("max_reward", float("inf"))
            and deadline > now + timedelta(hours=rules.get("min_hours", 0))
            and (not rules.get("free") or item.get("entry_fee_usd") == 0)
            and (not rules.get("open") or item.get("registration_open") is True)
            and (not rules.get("hands_off") or item.get("requires_manual_post") is False))


def priority(item):
    return (item.get("requires_manual_post", False), item["competition_count"] is None,
            item["competition_count"], -item["reward_usd"], item["bounty_id"])


def command(text):
    first = text.split()[0].split("@")[0]
    if first.startswith("/"):
        return first[1:]
    aliases = {"carikan": "scout", "cari": "scout", "saring": "filter", "hilangkan": "filter",
               "pilih": "select", "analisis": "research", "riset": "research", "bikin": "plan",
               "buatkan": "plan", "garap": "work", "kerjakan": "work", "lanjut": "work",
               "revisi": "revise", "perbaiki": "revise", "rekap": "report", "setiap": "work"}
    if first == "pilih" and re.search(r"\b(garap|kerjakan|submit)\b", text):
        return "work"
    if first in ("cari", "carikan") and re.search(r"\b(garap|kerjakan)\b", text):
        return "work"
    if "mock judgment" in text and first == "lakukan":
        return "review"
    return aliases.get(first, first)


class Session:
    def __init__(self, engine):
        self.engine = engine
        self.store = engine.store
        self.db = self.store.db
        self.core = Core(engine)
        self.reference = None
        self.reload()

    def reload(self):
        row = self.db.execute("SELECT data FROM chat WHERE id=1").fetchone()
        self.state = json.loads(row[0]) if row else {"mode": "manual", "choices": {}, "filters": {}}

    def persist(self):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO chat VALUES (1, ?)", (json.dumps(self.state),))

    def describe(self, room):
        return self.core.context(room)

    def snapshot(self, choices, rules):
        identifier = identity("scout")
        old = self.state["choices"]
        ambiguous = set(self.state.get("ambiguous", []))
        ambiguous.update(k for k in old.keys() & choices.keys()
                         if old[k]["bounty_id"] != choices[k]["bounty_id"])
        self.state.update(choices=choices, filters=rules, selected=None, snapshot_id=identifier,
                          ambiguous=sorted(ambiguous))
        data = {"snapshot_id": identifier, "choices": choices, "filters": rules}
        with self.db:
            self.db.execute("INSERT INTO catalog_snapshots VALUES(?,?,?)",
                            (identifier, self.core.now(), json.dumps(data)))
            self.persist()
        return data

    def catalog_ref(self, identifier):
        row = self.db.execute("SELECT data FROM catalog_snapshots WHERE id=?", (identifier,)).fetchone()
        if not row:
            raise ValueError("Snapshot tidak ditemukan")
        return json.loads(row[0])

    def schedule(self, intent, text):
        hours, duration = intent.interval
        now = self.engine.clock()
        if self.store.flags()["stopped"]:
            raise ValueError("Gunakan /resume sebelum memasang jadwal")
        if self.state.get("schedule"):
            raise ValueError("Jadwal sudah aktif. Periksa /policy")
        self.state["schedule"] = dict(id=identity("schedule"), config=operations.config(self.engine),
            target=intent.target, period_limit=intent.period_limit, prompt=text, action=intent.action, hours=hours, start=now.isoformat(),
            daily_limit=intent.daily_limit, allow_submit=intent.allow_submit,
            max_cost_usd=self.engine.budget["max_cost_usd"], timezone="Asia/Jakarta",
            next=(now+timedelta(hours=hours)).isoformat(),
            end=(now+timedelta(hours=duration)).isoformat())
        self.persist()

    def search(self, text, refine=False):
        rules = filters(text, self.state["filters"] if refine else {})
        source = self.state["choices"].values() if refine else self.engine.catalog(chat=True)
        if not refine:
            self.reload()
        items = [item for item in source if matches(item, rules, self.engine.clock())]
        items.sort(key=priority)
        choices = {chr(97+i) if i < 26 else str(i+1): item for i, item in enumerate(items)}
        result = self.snapshot(choices, rules)
        result["schedule"] = self.state.get("schedule")
        return result

    def target(self, text):
        words = text.replace(",", " ").split()[1:]
        if command(text) == "work" and re.search(r"(?:^|[ /])(?:garap|kerjakan|work) ", text):
            target = named_target(text)
            if target is None:
                return None
            words = [target]
        known = {room["bounty_id"] for room in self.store.all()}
        known.update(item["bounty_id"] for item in self.state["choices"].values())
        ids = set()
        if text.split()[0].lstrip("/") in {"submit", "approve", "revise", "revisi", "post"}:
            words = words[:1]
        for word in words:
            key = word.rstrip(".?!")
            if "@" in key and "@scout-" in key:
                label, identifier = key.split("@", 1)
                self.reference = self.catalog_ref(identifier)
                if label not in self.reference["choices"]:
                    raise ValueError("Pilihan tidak ada di snapshot")
                ids.add(self.reference["choices"][label]["bounty_id"])
            elif key in self.state.get("ambiguous", []):
                raise ValueError("Daftar berubah. Gunakan ID penuh atau A@scout-ID")
            elif key in self.state["choices"] and key in known and self.state["choices"][key]["bounty_id"] != key:
                raise ValueError("ID sama dengan alias. Gunakan A@scout-ID")
            elif key in known:
                ids.add(key)
            elif key in self.state["choices"]:
                ids.add(self.state["choices"][key]["bounty_id"])
        if len(ids) > 1:
            raise ValueError("Gunakan satu ID per instruksi")
        if ids:
            return ids.pop()
        if not words or words[0] in {"sesuai", "dulu", "sampai", "hasilnya", "plan", "judgment"}:
            return self.state.get("selected")
        return None

    def cycle(self):
        schedule = self.state.get("schedule")
        now = self.engine.clock()
        flags = self.store.flags()
        if self.store.workers() or flags["paused"] or flags["stopped"]:
            room = self.engine.tick(background=True)
            return self.describe(room) if room else {"status": "IDLE"}
        for job in self.store.all():
            if job["status"] in {"RECONCILING", "SUBMITTED"}:
                room = self.engine.tick(job["bounty_id"], background=True)
                if room:
                    return self.describe(room)
        reason = schedule and operations.finish_reason(self.engine, schedule)
        if reason:
            summary = dict(operations.usage(self.engine, schedule), reason=reason,
                           target=schedule.get("target"), ended_at=now.isoformat())
            self.state["last_schedule"] = {**self.state.pop("schedule"), **summary}
            with self.db:
                if self.store.recipient:
                    self.store.enqueue(self.store.recipient, schedule.get("id") or identity("legacy"),
                                       reply="Jadwal selesai · " + json.dumps(summary))
                self.persist()
            return {"status": "SCHEDULE_ENDED", "summary": summary, "period_id": schedule.get("id")}
        if operations.valid(self.engine, schedule) and now >= parse_time(schedule["next"]):
            schedule["last"] = now.isoformat()
            schedule["next"] = (now + timedelta(hours=schedule["hours"])).isoformat()
            self.persist()
            try:
                if schedule["action"] == "scout":
                    return self.search(schedule["prompt"])
                admitted = self.automatic(schedule["prompt"])
            except (ValueError, OSError):
                return {"status": "DEFERRED", "reason": "Periksa /diagnose"}
            if "bounty_id" in admitted:
                return self.describe(admitted)
            return admitted
        # Interleave due result checks with production, even on a continuously busy queue.
        latest = self.db.execute("SELECT status FROM events ORDER BY id DESC LIMIT 1").fetchone()
        prefer_lookup = latest and latest[0] not in {"AWAITING_RESULT", "COMPLETED"}
        room = outcomes.monitor(self.engine) if prefer_lookup else None
        if not room:
            room = self.engine.tick(background=True)
        if not room and not prefer_lookup:
            room = outcomes.monitor(self.engine)
        return self.describe(room) if room else {"status": "IDLE"}

    def automatic(self, text):
        # Only verified free, open entries qualify for unattended selection.
        rules = filters(text + " free open server")
        intent = parse(text, "work")
        if named_target(text):
            raise ValueError("ID tidak ditemukan. Periksa /scout atau /jobs")
        schedule = self.state.get("schedule") if intent.interval else None
        if intent.interval and (not operations.valid(self.engine, schedule) or schedule["prompt"] != text):
            raise ValueError("Jadwal tidak aktif atau konfigurasi berubah")
        counts = operations.usage(self.engine, schedule, queued=True)
        if ((intent.daily_limit is not None and counts["daily_used"] >= intent.daily_limit)
                or (schedule and operations.full(schedule, counts))):
            return {"status": "QUOTA", **counts}
        items = [item for item in self.engine.catalog(chat=True)
                 if matches(item, rules, self.engine.clock())
                 and within_deadline({"opportunity": item}, self.engine.clock(), self.engine.budget)]
        self.reload()
        if schedule and (schedule != self.state.get("schedule") or not operations.valid(self.engine, schedule)):
            raise ValueError("Jadwal berakhir atau berubah selama pencarian")
        items.sort(key=priority)
        known = {room["bounty_id"] for room in self.store.all()}
        for item in items:
            if item["bounty_id"] not in known:
                self.snapshot({"a": item}, rules)
                return self.start(item["bounty_id"], "work", text, item)
        return {"status": "Tidak ada kandidat baru", "filters": rules}

    def start(self, key, action, text, candidate=None):
        gates = {}
        if action in {"research", "plan"}:
            gates["PLANNED"] = "plan"
        if action == "execute":
            gates["REVIEWING"] = "build"
        intent = parse(text, action)
        if not intent.allow_submit:
            gates["APPROVED"] = "preview"
        if self.state["mode"] == "semi-auto" and action == "work":
            if "plan" in text or "sebelum build" in text:
                gates["PLANNED"] = "plan"
            if ("pilih" in text and "approve" in text) or ("preview" not in text and "PLANNED" not in gates):
                gates["DISCOVERED"] = "selection"
        controls = {"gates": gates, "instruction": text, "mode": self.state["mode"],
                    "action": action, "allow_submit": intent.allow_submit,
                    "mandate_id": identity("mandate"), "snapshot_id": self.state.get("snapshot_id"),
                    "policy_sha": canonical_sha([self.engine.budget, self.engine.quality, self.engine.submission]),
                    "max_cost_usd": self.engine.budget["max_cost_usd"],
                    "max_revisions": min(self.engine.budget["max_revisions"], intent.max_revisions
                                         if intent.max_revisions is not None else self.engine.budget["max_revisions"])}
        if intent.interval:
            schedule = self.state.get("schedule")
            if not candidate or not operations.valid(self.engine, schedule) or schedule["prompt"] != text:
                raise ValueError("Gunakan pencarian tanpa ID untuk jadwal")
            controls.update(schedule_id=schedule["id"], schedule_end=schedule["end"])
        if intent.daily_limit is not None:
            controls["daily_limit"] = intent.daily_limit
        existing = next((r for r in self.store.all() if r["bounty_id"] == key), None)
        if existing:
            if not existing.get("controls"):
                raise ValueError("Gunakan CLI untuk room yang didaftarkan lewat add atau discover")
            if existing["status"] not in {"DISCOVERED", "RESEARCHING", "PLANNED"} or hold(existing) in {"paused", "cancelled"}:
                raise ValueError("Gunakan /progress, /resume atau /approve untuk pekerjaan aktif")

            if action in {"research", "plan"} and existing.get("research"):
                return existing
            prior = existing["controls"]
            controls["snapshot_id"] = prior.get("snapshot_id")
            for field in ("daily_limit", "max_revisions", "max_cost_usd"):
                if field in prior:
                    controls[field] = min(prior[field], controls.get(field, prior[field]))
            if prior.get("legacy"):
                controls.update(allow_submit=False, legacy=True)
                controls["gates"]["APPROVED"] = "preview"
            return self.change(existing, controls)
        source = self.reference or self.state
        controls["snapshot_id"] = source.get("snapshot_id")
        item = candidate or next((item for item in source["choices"].values() if item["bounty_id"] == key), None)
        if item and self.engine.submission["mode"] == "live" and (
                item.get("entry_fee_usd") != 0 or item.get("registration_open") is not True):
            raise ValueError("Chat live membutuhkan bukti free entry dan pendaftaran terbuka")
        if not item or (not candidate and not matches(item, source["filters"], self.engine.clock())):
            raise ValueError("Cari ulang kandidat yang masih tersedia")
        if item.get("requires_manual_post"):
            gates["APPROVED"] = "post"
        return self.engine.add(item, controls)

    def change(self, room, controls):
        return self.engine.save(room, room["status"], "Operator updated job controls", controls=controls)

    def operate(self, room, action, text):
        options = dict(room.get("controls", {"gates": {}}))
        gates = dict(options["gates"])
        options["gates"] = gates
        state = room["status"]
        if options.get("cancelled"):
            raise ValueError("Pekerjaan sudah dibatalkan")
        if action in {"pause", "cancel", "reject"}:
            if state not in BEFORE_SEND:
                raise ValueError("Periksa status pengiriman dan checkpoint terakhir")
            options["cancelled" if action == "cancel" else "paused"] = True
        elif action in {"resume", "retry"}:
            if not options.get("paused"):
                return self.engine.resume(room)
            options["paused"] = False
        elif action == "revise" and state == "APPROVED":
            options.update(instruction=text, version=None, allow_submit=False)
            gates["APPROVED"] = "preview"
            return self.engine.revise(room, "Operator requested revision", controls=options)
        elif action == "review" and state == "REVIEWING":
            gates.pop(state, None)
            gates["APPROVED"] = "preview"
        elif action in {"approve", "submit"}:
            parts = text.split()
            if not re.fullmatch(r"/?(?:approve|submit) [a-z0-9@-]+(?: (?:v|versi )\d+)?(?: ap-[a-f0-9]+)?", text):
                raise ValueError("Gunakan /approve ID atau /submit ID vN [ap-ID]")
            expected = parts[-1] if parts[-1].startswith("ap-") else None
            if room["mode"] == "live" and action == "submit" and not self.engine.submission.get("account_id"):
                raise ValueError("Set account_id di submission.json sebelum meminta approval live")
            if not expected and (room["mode"] == "live" or (self.store.request or "").startswith("telegram-")):
                raise ValueError("Lampirkan ap-ID dari /progress untuk keputusan ini")
            if options.get("paused"):
                raise ValueError("Gunakan /resume sebelum memberi persetujuan")
            if state == "WAITING_HUMAN" and room.get("resume_to") == "APPROVED":
                raise ValueError("Gunakan /authorize dengan ID dan execution_sha256 dari /progress")
            if state == "APPROVED" and hold(room) == "preview":
                version = re.match(r"(?:v|versi )(\d+)\b", " ".join(parts[2:]))
                if not version or int(version[1]) != room["attempt"]:
                    raise ValueError(f"Periksa preview lalu gunakan /submit {room['bounty_id']} v{room['attempt']}")
                if action != "submit":
                    raise ValueError("Gunakan /submit ID vN untuk memberi izin kirim")
                options.update(version=room["attempt"], allow_submit=True,
                               mandate_id=identity("mandate"), policy_sha=canonical_sha(
                                   [self.engine.budget, self.engine.quality, self.engine.submission]))
                options["approval_digest"] = binding(dict(room, controls=options), "preview", self.engine)
            elif action != "approve" or re.search(r"\b(?:v|versi )\d+", text) or gates.get(state) not in {"selection", "plan"}:
                raise ValueError("Tidak ada approval yang sesuai")
            options["decision_id"] = self.core.approval(room, hold(room), decision=action, expected=expected)
            gates.pop(state, None)
        else:
            raise ValueError("Tahap belum sesuai. Cek /progress")
        return self.change(room, options)

    def handle(self, message, enqueue=False):
        text = message.lower().strip()
        if not text:
            raise ValueError("Gunakan /help")
        action = command(text)
        self.reference = None
        if action in {"pause", "resume"} and len(text.split()) > 2:
            raise ValueError("Gunakan /pause, /pause submit atau /pause ID dan pasangan /resume")
        if action == "stop" and text.lstrip("/") != "stop":
            raise ValueError("Gunakan /stop atau /pause ID")
        if action == "work" and self.store.flags()["stopped"]:
            raise ValueError("Gunakan /resume sebelum memulai pekerjaan baru")
        if action in {"pause", "resume", "stop"} and text.lstrip("/") in {
                "pause", "resume", "stop", "pause submit", "resume submit"}:
            flags = self.core.control(text.lstrip("/"))
            if action == "stop":
                self.state.pop("schedule", None)
            return {"control": flags, "workers": self.store.workers(), "schedule": self.state.get("schedule"),
                    "jobs": [self.describe(r) for r in self.store.all()]}
        if action == "doctor":
            return self.core.doctor()
        if action in {"diagnose", "logs"}:
            parts = text.split()
            after = int(parts[1]) if action == "logs" and len(parts) == 2 and parts[1].isdigit() else 0
            key = self.target(text) if action == "diagnose" and len(parts) > 1 else None
            if action == "diagnose" and len(parts) > 1 and not key:
                raise ValueError("ID tidak ditemukan")
            result = self.core.inspect(after, key)
            if key:
                room = self.store.get(key)
                result["job"] = {k: room.get(k) for k in ("bounty_id", "status", "checkpoint_version",
                                                          "attempt", "failures", "not_before")}
                result["job"]["waiting"] = hold(room)
                result["job"]["next"] = "lookup only" if room["status"] == "RECONCILING" else (
                    "check gate" if hold(room) else "check /queue")
            return result
        if action == "context":
            if text.split()[-1].startswith("scout-"):
                return self.catalog_ref(text.split()[-1])
            action = "status"
        if action in {"work", "scout", "filter", "plan", "research", "execute", "tiap"}:
            intent = parse(text, action)
            action = intent.action
            if re.search(r"\$0\b", text) and self.engine.budget["max_cost_usd"] > 0:
                raise ValueError("Atur max_cost_usd ke 0 sebelum menjalankan pekerjaan ini")
            if intent.interval:
                if self.store.workers() or self.store.flags()["paused"]:
                    raise ValueError("Jadwal belum dipasang. Periksa /status")
                if action not in {"scout", "work"} or (action == "work" and self.state["mode"] == "manual"):
                    raise ValueError("Gunakan Scout atau pilih mode otomatis untuk jadwal kerja")
                self.schedule(intent, text)
        if action == "post":
            parts = message.split()
            if len(parts) != 3 or not re.fullmatch(r"https://(?:www\.)?(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+", parts[2]):
                raise ValueError("/post ID https://x.com/USER/status/NUMBER")
            key = self.target(text)
            if not key:
                raise ValueError("Sebutkan ID bounty")
            room = self.store.get(key)
            if hold(room) != "post":
                raise ValueError("Tidak ada permintaan posting untuk versi ini")
            options = dict(room["controls"], post_url=parts[2], post_attempt=room["attempt"])
            options["gates"] = dict(options["gates"], APPROVED="preview")
            return self.describe(self.change(room, options))
        if action not in COMMANDS and action != "work":
            raise ValueError("Instruksi belum dikenali. Gunakan /help")
        if action == "help":
            return ["/"+name for name in COMMANDS] + ["/post"]
        if action == "mode":
            mode = text.partition(" ")[2]
            if mode not in MODES:
                raise ValueError("/mode manual | semi-auto | auto")
            if mode != self.state["mode"] and self.state.get("schedule"):
                raise ValueError("Gunakan /stop sebelum mengganti mode jadwal")
            self.state["mode"] = mode
            self.persist()
            return {"mode": mode, "schedule": self.state.get("schedule")}
        if action in {"scout", "filter"}:
            return self.search(text, action == "filter")
        if action == "status" and len(text.split()) == 2:
            target = self.target(text)
            if not target:
                raise ValueError("ID tidak ditemukan")
            return self.describe(self.store.get(target))
        if action in {"jobs", "workers", "queue", "report", "status", "policy"}:
            rooms = self.store.all()
            today_only = action == "report" and ("today" in text or "hari ini" in text)
            summary = outcomes.report(rooms, self.engine.clock(), today_only) if action == "report" else None
            if today_only:
                today = self.engine.clock().astimezone(WIB).date()
                rooms = [r for r in rooms if any(parse_time(e["at"]).astimezone(WIB).date() == today
                                                for e in self.store.events(r["bounty_id"]))]
            if action == "queue":
                rooms = [r for r in rooms if r["status"] in AUTOMATIC and not hold(r)]
            schedule = self.state.get("schedule")
            return {"control": self.store.flags(), "workers": self.store.workers(),
                    "usage": operations.usage(self.engine, schedule), "report": summary,
                    "last_schedule": self.state.get("last_schedule"),
                    "schedule_active": bool(operations.valid(self.engine, schedule)),
                    "snapshot_id": self.state.get("snapshot_id"), "mode": self.state["mode"], "submission": self.engine.submission,
                    "budget": self.engine.budget, "schedule": self.state.get("schedule"),
                    "jobs": [self.describe(r) for r in rooms]}
        batch = re.fullmatch(r"/?(garap|approve) ([a-z](?:(?: dan |, *)[a-z])+)( sampai submit| sampai preview)?", text)
        if batch:
            keys = re.split(r" dan |, *", batch[2])
            if any(key not in self.state["choices"] for key in keys):
                raise ValueError("Periksa ID pada daftar terakhir")
            if set(keys) & set(self.state.get("ambiguous", [])):
                raise ValueError("Daftar berubah. Gunakan ID penuh")
            return [self.handle(batch[1]+" "+key+(batch[3] or ""), enqueue)
                    for key in dict.fromkeys(keys)]
        key = None if action == "work" and intent.interval else self.target(text)
        if action == "work" and not key and self.state["mode"] != "manual":
            if not re.search(r"\b(gratis|free|bounty|reward|setiap)\b", text):
                raise ValueError("Sebutkan ID yang valid atau kriteria pencarian")
            if re.match(r"garap [a-z]\b", text):
                raise ValueError("ID tidak ditemukan")
            room = self.automatic(text)
            if "bounty_id" not in room:
                return room
            key = room["bounty_id"]
        elif not key:
            raise ValueError("Sebutkan ID dari /scout atau /jobs")
        elif action == "select":
            self.state["selected"] = key
            self.persist()
            return {"selected": key}
        elif action in {"work", "research", "plan", "execute"}:
            room = self.start(key, action, text)
        else:
            room = self.store.get(key)
            if action == "history":
                return self.store.events(key)
            if action == "progress" or (action == "review" and room["status"] == "APPROVED"):
                return self.describe(room)
            room = self.operate(room, action, text)
        self.state["selected"] = key
        self.persist()
        if not enqueue and action not in {"pause", "cancel", "reject"}:
            for _ in range(50):
                advanced = self.engine.tick(key)
                if advanced is None:
                    room = self.store.get(key)
                    break
                room = advanced
        result = self.describe(room)
        if room.get("research") and action in {"research", "plan"}:
            result["brief"] = room["research"]["brief"]
        return result
