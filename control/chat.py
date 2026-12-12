"""Workspace-scoped operator commands. All mutations run under workspace_lock."""

import json
import re
from datetime import timedelta, timezone

from control.orchestrator.contracts import canonical_sha
from control.orchestrator.engine import hold
from control.orchestrator.scheduler import parse_time
from control.orchestrator.state_machine import AUTOMATIC, BEFORE_SEND

MODES = {"manual", "semi-auto", "auto"}
COMMANDS = ("help status mode scout filter select research plan execute review revise "
            "approve reject submit workers jobs queue progress pause resume retry cancel "
            "stop policy report history").split()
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
    if first in ("cari", "carikan") and "approve" in text:
        return "work"
    if first in ("cari", "carikan") and re.search(r"\b(garap|kerjakan|langsung submit)\b", text):
        return "work"
    if "mock judgment" in text and first == "lakukan":
        return "review"
    return aliases.get(first, first)


class Session:
    def __init__(self, engine):
        self.engine = engine
        self.store = engine.store
        self.db = self.store.db
        self.db.execute("CREATE TABLE IF NOT EXISTS chat (id INTEGER PRIMARY KEY, data TEXT)")
        row = self.db.execute("SELECT data FROM chat WHERE id=1").fetchone()
        self.state = json.loads(row[0]) if row else {"mode": "manual", "choices": {}, "filters": {}}

    def persist(self):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO chat VALUES (1, ?)", (json.dumps(self.state),))

    def describe(self, room):
        info = {key: room.get(key) for key in ("bounty_id", "status", "attempt", "mode", "cost_usd")}
        info["waiting"] = hold(room)
        info["last"] = self.store.events(room["bounty_id"])[-1]
        if room.get("controls"):
            info["gates"] = room["controls"]["gates"]
        if room.get("research"):
            info["strategy"] = room["research"]["strategy"]
        if room.get("execution"):
            info["preview"] = "rooms/" + room["bounty_id"] + "/deliverables/"
        if room["reviews"]:
            info["review"] = room["reviews"][-1]["decision"]
        if room.get("execution"):
            info["execution_sha256"] = canonical_sha(room["execution"])
        if room.get("result"):
            info["result"] = room["result"]
        if room.get("receipt"):
            info["receipt"] = room["receipt"]
        return info

    def search(self, text, refine=False):
        rules = filters(text, self.state["filters"] if refine else {})
        source = self.state["choices"].values() if refine else self.engine.catalog(chat=True)
        items = [item for item in source if matches(item, rules, self.engine.clock())]
        items.sort(key=priority)
        choices = {chr(97+i) if i < 26 else str(i+1): item for i, item in enumerate(items)}
        self.state.update(choices=choices, filters=rules, selected=None)
        self.persist()
        return {"filters": rules, "choices": choices}

    def target(self, text):
        words = text.replace(",", " ").split()[1:]
        known = {room["bounty_id"] for room in self.store.all()}
        known.update(item["bounty_id"] for item in self.state["choices"].values())
        ids = set()
        for word in words:
            key = word.rstrip(".?!")
            if key in known:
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
        if schedule and now >= parse_time(schedule["end"]):
            self.state.pop("schedule")
            self.persist()
        elif schedule and now >= parse_time(schedule["next"]):
            try:
                admitted = self.automatic(schedule["prompt"])
            except (ValueError, OSError) as error:
                schedule["last_error"] = str(error)
                admitted = {}
            else:
                schedule.pop("last_error", None)
            schedule["next"] = (now + timedelta(hours=schedule["hours"])).isoformat()
            self.persist()
            if "bounty_id" in admitted and hold(admitted):
                return self.describe(admitted)
        room = self.engine.tick()
        return self.describe(room) if room else {"status": "IDLE"}

    def automatic(self, text):
        # Only verified free, open entries qualify for unattended selection.
        rules = filters(text + " free open server")
        items = [item for item in self.engine.catalog(chat=True)
                 if matches(item, rules, self.engine.clock())]
        items.sort(key=priority)
        rooms = self.store.all()
        known = {room["bounty_id"] for room in rooms}
        limit = re.search(r"maksimal (\d+) submit", text)
        if limit:
            today = self.engine.clock().astimezone(WIB).date()
            reserved = sum(r["status"] in BEFORE_SEND or r["status"] in {"WAITING_HUMAN", "BLOCKED"}
                           or (r.get("intent") and parse_time(r["intent"]["created_at"]).astimezone(WIB).date() == today)
                           or False for r in rooms)
            if reserved >= int(limit[1]):
                return {"status": "QUOTA"}
        for item in items:
            if item["bounty_id"] not in known:
                return self.start(item["bounty_id"], "work", text, item)
        return {"status": "Tidak ada kandidat baru", "filters": rules}

    def start(self, key, action, text, candidate=None):
        gates = {}
        if action in {"research", "plan"}:
            gates["PLANNED"] = "plan"
        if action == "execute":
            gates["REVIEWING"] = "build"
        preview = re.search(r"preview|sebelum (?:kirim|submit)|jangan (?:kirim|submit)|tahan", text)
        if (action != "work" or preview or re.search(r"\b(tanpa|belum|tidak|jangan dulu) (?:kirim|submit)", text)
                or ("submit" not in text and self.state["mode"] == "manual")):
            gates["APPROVED"] = "preview"
        if self.state["mode"] == "semi-auto" and action == "work":
            if "plan" in text or "sebelum build" in text:
                gates["PLANNED"] = "plan"
            if ("pilih" in text and "approve" in text) or (not preview and "PLANNED" not in gates):
                gates["DISCOVERED"] = "selection"
        if re.search(r"\b(jangan|tanpa|belum|tidak|tahan)\b", text):
            gates["APPROVED"] = "preview"
        controls = {"gates": gates, "instruction": text, "mode": self.state["mode"]}
        revisions = re.search(r"maksimal (\d+) revisi", text)
        if revisions:
            controls["max_revisions"] = int(revisions[1])
        quota = re.search(r"maksimal (\d+) submit", text)
        if quota:
            controls["daily_limit"] = int(quota[1])
        existing = next((r for r in self.store.all() if r["bounty_id"] == key), None)
        if existing:
            if not existing.get("controls"):
                raise ValueError("Gunakan CLI untuk room yang didaftarkan lewat add atau discover")
            if existing["status"] not in {"DISCOVERED", "RESEARCHING", "PLANNED"} or hold(existing) in {"paused", "cancelled"}:
                raise ValueError("Gunakan /progress, /resume atau /approve untuk pekerjaan aktif")

            if action in {"research", "plan"} and existing.get("research"):
                return existing
            return self.change(existing, controls)
        item = candidate or next((item for item in self.state["choices"].values() if item["bounty_id"] == key), None)
        if item and self.engine.submission["mode"] == "live" and (
                item.get("entry_fee_usd") != 0 or item.get("registration_open") is not True):
            raise ValueError("Chat live membutuhkan bukti free entry dan pendaftaran terbuka")
        if not item or (not candidate and not matches(item, self.state["filters"], self.engine.clock())):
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
            options.update(instruction=text, version=None)
            gates["APPROVED"] = "preview"
            return self.engine.revise(room, "Operator requested revision", controls=options)
        elif action == "review" and state == "REVIEWING":
            gates.pop(state, None)
            gates["APPROVED"] = "preview"
        elif action in {"approve", "submit"}:
            if options.get("paused"):
                raise ValueError("Gunakan /resume sebelum memberi persetujuan")
            if state == "WAITING_HUMAN" and room.get("resume_to") == "APPROVED":
                raise ValueError("Gunakan /authorize dengan ID dan execution_sha256 dari /progress")
            if state == "APPROVED" and hold(room) == "preview":
                version = re.search(r"\b(?:v|versi )(\d+)\b", text)
                if not version or int(version[1]) != room["attempt"]:
                    raise ValueError(f"Periksa preview lalu gunakan /approve {room['bounty_id']} v{room['attempt']}")
                options["version"] = room["attempt"]
            elif action != "approve" or gates.get(state) not in {"selection", "plan"}:
                raise ValueError("Tidak ada approval yang sesuai")
            gates.pop(state, None)
        else:
            raise ValueError("Tahap belum sesuai. Cek /progress")
        return self.change(room, options)

    def handle(self, message, enqueue=False):
        text = message.lower().strip()
        if not text:
            raise ValueError("Gunakan /help")
        action = command(text)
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
            if action == "report" and ("today" in text or "hari ini" in text):
                today = self.engine.clock().astimezone(WIB).date()
                rooms = [r for r in rooms if any(parse_time(e["at"]).astimezone(WIB).date() == today
                                                for e in self.store.events(r["bounty_id"]))]
            if action == "queue":
                rooms = [r for r in rooms if r["status"] in AUTOMATIC and not hold(r)]
            return {"mode": self.state["mode"], "submission": self.engine.submission,
                    "budget": self.engine.budget, "schedule": self.state.get("schedule"),
                    "jobs": [self.describe(r) for r in rooms]}
        if action == "stop":
            self.state.pop("schedule", None)
            self.persist()
            return {"schedule": None, "jobs": self.handle("/queue")["jobs"]}
        if action == "work" and re.search(r"\$0\b", text) and self.engine.budget["max_cost_usd"] > 0:
            raise ValueError("Atur max_cost_usd ke 0 sebelum menjalankan pekerjaan ini")
        batch = re.fullmatch(r"/?(garap|approve) ([a-z](?:(?: dan |, *)[a-z])+)( sampai submit| sampai preview)?", text)
        if batch:
            keys = re.split(r" dan |, *", batch[2])
            if any(key not in self.state["choices"] for key in keys):
                raise ValueError("Periksa ID pada daftar terakhir")
            return [self.handle(batch[1]+" "+key+(batch[3] or ""), enqueue)
                    for key in dict.fromkeys(keys)]
        key = self.target(text)
        if action == "work" and not key and self.state["mode"] != "manual":
            if not re.search(r"\b(gratis|free|bounty|reward|setiap)\b", text):
                raise ValueError("Sebutkan ID yang valid atau kriteria pencarian")
            if re.match(r"garap [a-z]\b", text):
                raise ValueError("ID tidak ditemukan")
            interval = re.search(r"setiap (\d+) jam selama (\d+) jam", text)
            if text.startswith("setiap") and not interval:
                raise ValueError("Gunakan setiap N jam selama M jam")
            if interval:
                hours, duration = map(int, interval.groups())
                if not 0 < hours <= duration <= 8760:
                    raise ValueError("Periksa interval dan durasi")
                now = self.engine.clock()
                self.state["schedule"] = dict(prompt=text, hours=hours,
                    next=(now+timedelta(hours=hours)).isoformat(),
                    end=(now+timedelta(hours=duration)).isoformat())
                self.persist()
            room = self.automatic(text)
            if "bounty_id" not in room:
                return room
            key = room["bounty_id"]
            self.state["choices"] = {"a": room["opportunity"]}
            self.state["filters"] = filters(text + " free open server")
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
                    break
                room = advanced
        result = self.describe(room)
        if room.get("research") and action in {"research", "plan"}:
            result["brief"] = room["research"]["brief"]
        return result
