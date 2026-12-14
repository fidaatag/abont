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
