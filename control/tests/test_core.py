import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from control.tests import test_chat


class CoreTests(unittest.TestCase):
    setUp = test_chat.ChatTests.setUp
    cli = test_chat.ChatTests.cli
    chat = test_chat.ChatTests.chat

    def test_search_is_not_consent(self):
        self.chat("/mode auto")
        self.assertIn("choices", self.chat("Cari bounty gratis, jangan garap dulu"))
        self.assertEqual(self.cli("status"), [])
        response = self.chat("Garap A")
        self.assertEqual(response["waiting"], "preview")
        self.chat("/approve A v2", expected=2)
        self.assertEqual(self.cli("run"), [])

    def test_scout_schedule(self):
        result = self.chat("Scout tiap 2 jam selama 24 jam, maksimal 5 submit per hari WIB, pengeluaran $0.")
        self.assertEqual(result["schedule"]["daily_limit"], 5)
        self.assertEqual(result["schedule"]["action"], "scout")
        self.assertEqual(self.cli("status"), [])

    def test_stop_and_global_pause(self):
        self.chat("/mode auto")
        self.cli("chat", "--enqueue", "Setiap 1 jam selama 24 jam garap bounty gratis")
        self.chat("/pause")
        self.assertEqual(self.cli("run"), [])
        self.chat("/stop")
        self.assertEqual(self.cli("cycle")["status"], "IDLE")
        self.assertEqual(self.cli("status")[0]["status"], "DISCOVERED")
        self.assertIsNone(self.chat("/resume")["schedule"])

    def test_catalog_binding(self):
        first = self.chat("/scout")
        item = first["choices"]["a"]
        with patch("control.orchestrator.engine.Engine.catalog", return_value=[dict(item, bounty_id="other")]):
            self.chat("/scout")
        self.chat("Garap A", expected=2)
        saved = self.cli("chat", "--enqueue", "Garap A@" + first["snapshot_id"])
        self.assertEqual(saved["bounty_id"], item["bounty_id"])

    def test_submit_pause(self):
        self.chat("/scout")
        self.chat("/pause submit")
        result = self.chat("Garap A sampai submit, maksimal dua revisi")
        self.assertEqual(result["mandate"]["max_revisions"], 2)
        self.assertEqual(result["status"], "APPROVED")
        self.chat("/resume submit")
        self.assertEqual(self.cli("run")[-1]["status"], "AWAITING_RESULT")

    def test_busy_worker(self):
        self.chat("/scout")
        self.cli("chat", "--enqueue", "Garap A")
        script = self.root / "slow.py"
        script.write_text("import time,sys\ntime.sleep(4)\nsys.exit(7)\n")
        with subprocess.Popen([sys.executable, "-m", "control.cli", "--workspace", str(self.root),
                               "--worker", f"{sys.executable} {script}", "tick"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            for _ in range(60):
                if self.chat("/workers").get("workers"):
                    break
                time.sleep(.05)
            self.assertTrue(self.chat("/status")["workers"])
            self.assertTrue(self.chat("/pause")["control"]["paused"])
            self.assertIsNone(proc.poll())
            self.assertEqual(self.cli("run"), [])
            proc.communicate(timeout=8)
        self.assertEqual(self.chat("/workers")["workers"], [])
        self.assertIn("exit code 7", self.chat("/progress A")["last"]["detail"])

    def test_request_identity_and_collision(self):
        args = ["--request-id", "example-12", "chat"]
        answer = self.cli(*args, "/scout")
        self.assertEqual(answer, self.cli(*args, "/scout"))
        self.cli(*args, "Garap A", expected=2)
        self.assertEqual(self.cli("status"), [])
        self.assertEqual(self.chat("/context " + answer["snapshot_id"])["choices"], answer["choices"])

    def test_approval_consumed_and_revision_supersedes(self):
        self.chat("/scout")
        v2 = self.chat("Garap A sampai preview")
        v3 = self.chat("/revise A ubah judul")
        old = v2["approval"]["id"]
        current = v3["approval"]["id"]
        self.assertNotEqual(old, current)
        self.chat("/submit A v3 " + old, expected=2)
        self.assertEqual(self.chat("/submit A v3 " + current)["status"], "AWAITING_RESULT")
        self.chat("/submit A v3 " + current, expected=2)

    def test_independent_rooms(self):
        item = self.chat("/scout")["choices"]["a"]
        with patch("control.orchestrator.engine.Engine.catalog", return_value=[item, dict(item, bounty_id="other")]):
            self.chat("/scout")
        self.cli("chat", "--enqueue", "Garap A dan B sampai preview")
        self.chat("/pause")
        self.assertEqual(self.cli("run"), [])
        self.chat("/pause A")
        self.chat("/resume")
        self.assertEqual(self.cli("cycle")["bounty_id"], "other")

    def test_migrate_and_cas(self):
        import sqlite3
        from control.database.store import Store
        path = self.root / "legacy.sqlite"
        db = sqlite3.connect(path)
        db.executescript("""
            CREATE TABLE rooms(bounty_id TEXT PRIMARY KEY,status TEXT,payload TEXT);
            CREATE TABLE events(id INTEGER PRIMARY KEY,bounty_id TEXT,at TEXT,status TEXT,detail TEXT);
            INSERT INTO rooms VALUES('demo','RECONCILING','{"intent":{"intent_id":"old"}}');
            INSERT INTO events VALUES(1,'demo','2026-01-01','RECONCILING','prior');
        """)
        db.close()
        store = Store(path)
        self.addCleanup(store.close)
        prior = store.get("demo")
        self.assertEqual(prior["intent"]["intent_id"], "old")
        self.assertTrue(path.with_suffix(".pre-v1.sqlite").exists())
        store.update(prior, "RECONCILING", "2026-01-02", "updated")
        with self.assertRaisesRegex(ValueError, "Stale"):
            store.update(prior, "RECONCILING", "2026-01-02", "stale")
        self.assertEqual([e["detail"] for e in store.events("demo")], ["prior", "updated"])

    def test_stale_worker_and_log_filter(self):
        self.chat("/scout")
        self.cli("chat", "--enqueue", "Garap A")
        script = self.root / "worker.py"
        script.write_text("import time,sys,json\njson.load(sys.stdin)\nprint('SECRET_1',file=sys.stderr)\n"
                          "time.sleep(1.8)\nprint(json.dumps(dict(payload={},cost_usd=0)))")
        with subprocess.Popen([sys.executable, "-m", "control.cli", "--workspace", str(self.root),
                               "--worker", f"{sys.executable} {script}", "tick"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            for _ in range(60):
                workers = self.chat("/workers")["workers"]
                if workers:
                    break
                time.sleep(.05)
            self.assertTrue(workers)
            self.chat("/pause A")
            proc.communicate(timeout=6)
        result = self.chat("/diagnose A")
        self.assertEqual(result["assignments"][0]["state"], "stale")
        self.assertEqual(result["job"]["waiting"], "paused")
        self.assertNotIn("SECRET_1", json.dumps(self.chat("/logs")))

    def test_search_mentions_approval_without_work_order(self):
        self.chat("/mode auto")
        for prompt in ("Cari bounty gratis, jangan langsung submit",
                       "Cari bounty gratis, tunggu approve"):
            with self.subTest(prompt=prompt):
                self.assertIn("choices", self.cli("chat", "--enqueue", prompt))
                self.assertEqual(self.cli("status"), [])

    def test_question_does_not_create_mandate(self):
        self.chat("/scout")
        self.cli("chat", "--enqueue", "Garap A sampai submit?", expected=2)
        self.assertEqual(self.cli("status"), [])
        order = self.cli("chat", "--enqueue", "Cari dan garap A sampai submit")
        self.assertTrue(order["mandate"]["allow_submit"])
