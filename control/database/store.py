"""Store room checkpoints and events atomically in SQLite."""

import json
import sqlite3

from .migrate import migrate

from control.orchestrator.state_machine import check_transition


class Store:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("PRAGMA synchronous = FULL")
        migrate(self.db, path)
        self.db.execute("CREATE TABLE IF NOT EXISTS notifications("
                        "recipient TEXT, token_id TEXT, bounty TEXT, version INTEGER, reply TEXT, "
                        "PRIMARY KEY(recipient, token_id))")
        self.notify = None
        self.recipient = None
        self.request = None
        self.operator = "owner"

    def audit(self, now, kind, detail):
        with self.db:
            self.db.execute("INSERT INTO control_events(at, request, kind, detail) VALUES (?,?,?,?)",
                            (now, self.request, kind, json.dumps(detail)))

    def flags(self):
        row = self.db.execute("SELECT data FROM settings WHERE id=1").fetchone()
        return json.loads(row[0]) if row else dict(paused=False, stopped=False, submit_paused=False)

    def workers(self):
        return [dict(row) for row in self.db.execute(
            "SELECT id,bounty,role,action,started,heartbeat,expires FROM assignments WHERE state='active'")]

    def record_mandate(self, key, controls, now):
        if controls and controls.get("mandate_id"):
            self.db.execute("INSERT OR IGNORE INTO mandates VALUES(?,?,?,?,?)",
                            (controls["mandate_id"], key, now, self.request, json.dumps(controls)))

    def close(self):
        self.db.close()

    def add(self, opportunity, now, mode, controls=None, runtime_sha=None):
        bounty_id = opportunity["bounty_id"]
        payload = {"request_id": self.request, "opportunity": opportunity, "mode": mode, "attempt": 0, "cost_usd": 0,
                   "failures": 0, "reconcile_checks": 0, "execution_history": [], "reviews": []}
        if runtime_sha:
            payload["runtime_sha"] = runtime_sha
        if controls is not None:
            payload["controls"] = controls
        try:
            with self.db:
                self.db.execute("INSERT INTO rooms(bounty_id,status,payload) VALUES (?, ?, ?)",
                                (bounty_id, "DISCOVERED", json.dumps(payload)))
                self.record_mandate(bounty_id, controls, now)
                self._event(bounty_id, now, "DISCOVERED", "Opportunity registered")
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"room already exists: {bounty_id}") from exc

    def _event(self, bounty_id, now, status, detail):
        self.db.execute("INSERT INTO events(bounty_id, at, status, detail) VALUES (?, ?, ?, ?)",
                        (bounty_id, now, status, detail))

        if self.notify:
            self.notify(self.get(bounty_id))

    def enqueue(self, recipient, token_id, *, room=None, reply=None):
        # The caller owns the transaction, including the associated checkpoint.
        self.db.execute("INSERT OR IGNORE INTO notifications VALUES(?,?,?,?,?)",
                        (recipient, token_id, room and room["bounty_id"],
                         room and room["checkpoint_version"], reply))

    @staticmethod
    def _decode(row):
        return {"checkpoint_version": row["checkpoint_version"], **json.loads(row["payload"]), "bounty_id": row["bounty_id"], "status": row["status"]}

    def all(self):
        return [self._decode(row) for row in self.db.execute("SELECT * FROM rooms ORDER BY bounty_id")]

    def get(self, bounty_id):
        row = self.db.execute("SELECT * FROM rooms WHERE bounty_id = ?", (bounty_id,)).fetchone()
        if row is None:
            raise ValueError(f"room not found: {bounty_id}")
        return self._decode(row)

    def update(self, room, status, now, detail, **changes):
        check_transition(room["status"], status, room.get("resume_to"))
        payload = {key: value for key, value in (room | changes).items()
                   if key not in {"bounty_id", "status", "checkpoint_version"}}
        with self.db:
            saved = self.db.execute(
                "UPDATE rooms SET status=?,payload=?,checkpoint_version=checkpoint_version+1 "
                "WHERE bounty_id=? AND checkpoint_version=?",
                (status, json.dumps(payload, allow_nan=False), room["bounty_id"], room["checkpoint_version"]))
            if not saved.rowcount:
                raise ValueError("Stale checkpoint, reload the room")
            self.record_mandate(room["bounty_id"], changes.get("controls"), now)
            if status != room["status"] or "controls" in changes:
                self.db.execute("UPDATE approvals SET decision='superseded',decided=? "
                                "WHERE bounty=? AND decision IS NULL", (now, room["bounty_id"]))
            self._event(room["bounty_id"], now, status, detail)
        return self.get(room["bounty_id"])

    def events(self, bounty_id):
        return [dict(row) for row in self.db.execute(
            "SELECT at, status, detail FROM events WHERE bounty_id = ? ORDER BY id", (bounty_id,))]
