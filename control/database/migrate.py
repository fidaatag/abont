"""Upgrade the single-host workspace before accepting commands."""

import json
import sqlite3


def migrate(db, path):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version > 1:
        raise ValueError("Workspace requires a newer Control")
    if version:
        return
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='rooms'").fetchone():
        backup = path.with_suffix(".pre-v1.sqlite")
        with backup.open("xb"):
            pass
        backup.chmod(0o600)
        target = sqlite3.connect(backup)
        try:
            db.backup(target)
            if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("Invalid migration backup")
        finally:
            target.close()
    db.executescript("""
        BEGIN IMMEDIATE;
        CREATE TABLE IF NOT EXISTS rooms(bounty_id TEXT PRIMARY KEY, status TEXT NOT NULL, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, bounty_id TEXT NOT NULL REFERENCES rooms,
            at TEXT NOT NULL, status TEXT NOT NULL, detail TEXT NOT NULL);
        ALTER TABLE rooms ADD COLUMN checkpoint_version INTEGER NOT NULL DEFAULT 0;
        CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY, data TEXT);
        CREATE TABLE requests(source TEXT, request_id TEXT, digest TEXT, created TEXT,
            result TEXT, PRIMARY KEY(source,request_id));
        CREATE TABLE catalog_snapshots(id TEXT PRIMARY KEY, created TEXT, data TEXT);
        CREATE TABLE control_events(id INTEGER PRIMARY KEY, at TEXT, request TEXT, kind TEXT, detail TEXT);
        CREATE TABLE settings(id INTEGER PRIMARY KEY, data TEXT);
        CREATE TABLE assignments(id TEXT PRIMARY KEY, owner TEXT, bounty TEXT, version INTEGER,
            role TEXT, action TEXT, started TEXT, heartbeat TEXT, expires TEXT, state TEXT, detail TEXT);
        CREATE UNIQUE INDEX single_worker ON assignments(state) WHERE state='active';
        CREATE TABLE approvals(id TEXT PRIMARY KEY, bounty TEXT, gate TEXT, digest TEXT,
            operator TEXT, created TEXT, expires TEXT, decision TEXT, decided TEXT, request TEXT);
        CREATE TABLE mandates(id TEXT PRIMARY KEY, bounty TEXT, at TEXT, request TEXT, data TEXT);
    """)
    # Older schedules and permission defaults cannot prove the operator's intent.
    with db:
        row = db.execute("SELECT data FROM chat WHERE id=1").fetchone()
        if row:
            state = json.loads(row[0])
            if "schedule" in state:
                state["disabled_legacy_schedule"] = state.pop("schedule")
            state.update(choices={}, selected=None)
            db.execute("UPDATE chat SET data=? WHERE id=1", (json.dumps(state),))
        for row in db.execute("SELECT * FROM rooms"):
            data = json.loads(row["payload"])
            if row["status"] in {"RECONCILING", "SUBMITTED", "AWAITING_RESULT", "COMPLETED"}:
                continue
            controls = data.setdefault("controls", {"gates": {}})
            controls.update(allow_submit=False, legacy=True)
            controls["gates"]["APPROVED"] = "preview"
            data["live_approved_sha"] = None
            pending = row["status"] == "SUBMITTING" or data.get("resume_to") == "SUBMITTING"
            if pending:
                # Intent exists but no send reservation. Keep intent as audit evidence.
                data["legacy_intent"] = data.pop("intent", None)
                if data.get("resume_to") == "SUBMITTING":
                    data["resume_to"] = "APPROVED"
            status = "APPROVED" if row["status"] == "SUBMITTING" else row["status"]
            db.execute("UPDATE rooms SET payload=?,status=? WHERE bounty_id=?",
                       (json.dumps(data), status, row["bounty_id"]))
        db.execute("PRAGMA user_version=1")
