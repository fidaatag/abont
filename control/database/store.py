"""Store room checkpoints and events atomically in SQLite."""

import json
import sqlite3

from control.orchestrator.state_machine import check_transition


class Store:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("PRAGMA synchronous = FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS rooms (
                bounty_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY,
                bounty_id TEXT NOT NULL REFERENCES rooms(bounty_id),
                at TEXT NOT NULL,
                status TEXT NOT NULL,
                detail TEXT NOT NULL
            );
        """)

    def close(self):
        self.db.close()

    def add(self, opportunity, now, mode, controls=None):
        bounty_id = opportunity["bounty_id"]
        payload = {"opportunity": opportunity, "mode": mode, "attempt": 0, "cost_usd": 0,
                   "failures": 0, "reconcile_checks": 0, "execution_history": [], "reviews": []}
        if controls is not None:
            payload["controls"] = controls
        try:
            with self.db:
                self.db.execute("INSERT INTO rooms VALUES (?, ?, ?)",
                                (bounty_id, "DISCOVERED", json.dumps(payload)))
                self._event(bounty_id, now, "DISCOVERED", "Opportunity registered")
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"room already exists: {bounty_id}") from exc

    def _event(self, bounty_id, now, status, detail):
        self.db.execute("INSERT INTO events(bounty_id, at, status, detail) VALUES (?, ?, ?, ?)",
                        (bounty_id, now, status, detail))

    @staticmethod
    def _decode(row):
        return {**json.loads(row["payload"]), "bounty_id": row["bounty_id"], "status": row["status"]}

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
                   if key not in {"bounty_id", "status"}}
        with self.db:
            self.db.execute("UPDATE rooms SET status = ?, payload = ? WHERE bounty_id = ?",
                            (status, json.dumps(payload, allow_nan=False), room["bounty_id"]))
            self._event(room["bounty_id"], now, status, detail)
        return self.get(room["bounty_id"])

    def events(self, bounty_id):
        return [dict(row) for row in self.db.execute(
            "SELECT at, status, detail FROM events WHERE bounty_id = ? ORDER BY id", (bounty_id,))]
