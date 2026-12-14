"""Private Telegram and local CLI share one Core. All network calls are replaced."""
import os
import subprocess
import sys
import time
import unittest
from unittest.mock import Mock, patch

from control.adapters import telegram
from control.adapters.notifications import flush, render
from control.core import Core
from control.orchestrator.contracts import CONTROL, canonical_sha
from control.tests import test_chat, test_workflow

POLICY = CONTROL / "policies"


class ChannelTests(unittest.TestCase):
    setUp = test_chat.ChatTests.setUp
    cli = test_chat.ChatTests.cli
    chat = test_chat.ChatTests.chat

    def poll(self, number, text, fail=False, **fields):
        message = {"chat": {"type": "private", "id": 123}, "from": {"id": 123}, "text": text, **fields}
        updates = [{"update_id": number, "message": message}]
        replies = []

        def api(token, method, payload):
            if method == "getUpdates":
                return updates
            if fail:
                raise ValueError("Offline")
            replies.append(payload["text"])

        with patch.object(telegram, "call_api", side_effect=api):
            telegram.poll("fake", 123, self.root, POLICY, self.root / "cursor", True)
        return replies

    def test_private_owner_only(self):
        for number, fields in enumerate([{"from": {"id": 999}}, {"chat": {"type": "group", "id": 123}},
                                         {"via_bot": {}}, {"forward_origin": {}}, {"from": {"id": 123, "is_bot": True}}]):
            self.assertEqual(self.poll(number, "/pause", **fields), [])
        self.assertFalse(self.chat("/status")["control"]["paused"])

    def test_duplicate_and_failed_reply(self):
        self.chat("/scout")
        with self.assertRaisesRegex(ValueError, "Offline"):
            self.poll(9, "Garap A sampai preview", fail=True)
        self.assertEqual((self.root / "cursor").read_text(), "10")
        job = self.chat("/context A")
        other = Mock()
        flush(other, "fake", 999, self.root, POLICY)
        other.assert_not_called()
        with patch.object(telegram.subprocess, "run", side_effect=AssertionError("replayed")):
            self.assertIn("DISCOVERED", self.poll(9, "Garap A sampai preview")[0])
        self.assertEqual(self.poll(9, "/pause"), [])
        (self.root / "cursor").unlink()
        self.poll(9, "Garap A sampai preview")
        self.assertEqual(self.chat("/context A"), job)
        self.assertEqual(len(self.cli("status")), 1)

    def test_old_decision_and_cross_channel_approval(self):
        self.chat("/scout")
        self.poll(1, "Garap A sampai preview")
        self.cli("run")
        preview = self.poll(2, "/progress A")[0]
        old = self.chat("/progress A")["approval"]["id"]
        self.assertIn("/submit example-bounty v2 " + old, preview)
        current = self.chat("/revise A ubah judul")
        for i, command in enumerate(["/submit A v2 " + old, "/submit A v3 " + old, "/submit A v3"], 3):
            self.assertIn("ditolak", self.poll(i, command)[0])
        self.assertEqual(self.chat("/progress A")["waiting"], "preview")
        valid = "/submit A v3 " + current["approval"]["id"]
        self.poll(6, valid)
        self.chat(valid, expected=2)
        self.cli("run")
        self.assertEqual(self.chat("/progress A")["status"], "AWAITING_RESULT")
        self.assertEqual(self.poll(6, valid), [])
        self.assertEqual(sum(e["status"] == "RECONCILING" for e in self.chat("/history A")), 1)

    def test_pause_while_worker_active(self):
        self.chat("/scout")
        self.poll(1, "Garap A")
        script = self.root / "slow.py"
        script.write_text("import time,sys\ntime.sleep(4)\nsys.exit(7)\n")
        with subprocess.Popen([sys.executable, "-m", "control.cli", "--workspace", str(self.root),
                               "--worker", f"{sys.executable} {script}", "tick"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as worker:
            for _ in range(60):
                if self.chat("/workers")["workers"]:
                    break
                time.sleep(.05)
            self.assertTrue(self.chat("/status")["workers"])
            self.assertIn("Worker aktif 1", self.poll(2, "/status")[0])
            self.poll(3, "/pause A")
            self.assertIsNone(worker.poll())
            self.assertEqual(self.chat("/progress A")["waiting"], "paused")
            worker.communicate(timeout=8)
        self.assertEqual(self.chat("/diagnose A")["assignments"][0]["state"], "failed")
        self.assertEqual(self.cli("run"), [])
        self.cli("chat", "--enqueue", "/resume A")
        self.assertIsNone(self.chat("/progress A")["waiting"])

    def test_lost_receipt_notification_flush_only(self):
        self.chat("/scout")
        self.cli("chat", "--enqueue", "Garap A sampai submit")
        for _ in range(24):
            report = self.cli("--source-id", "telegram-123", "cycle")
            if report["status"] == "AWAITING_RESULT":
                break
        self.assertEqual(report["status"], "AWAITING_RESULT")
        with self.assertRaises(ValueError):
            flush(Mock(side_effect=ValueError("offline")), "fake", 123, self.root, POLICY)
        with patch.dict(os.environ, ABONT_TELEGRAM_TOKEN="1:fake", ABONT_TELEGRAM_CHAT_ID="123"), \
                patch.object(sys, "argv", ["telegram", "--workspace", str(self.root), "--flush"]), \
                patch.object(telegram, "call_api") as api, patch.object(telegram.subprocess, "run") as run:
            self.assertEqual(telegram.main(), 0)
            self.assertEqual(telegram.main(), 0)
            api.assert_called_once()
            self.assertIn(report["receipt"]["receipt_id"], api.call_args.args[2]["text"])
            run.assert_not_called()
        self.assertEqual(self.chat("/progress A")["checkpoint_version"], report["checkpoint_version"])

    def test_superseded_preview_not_delivered(self):
        self.chat("/scout")
        self.cli("chat", "--enqueue", "Garap A sampai preview")
        for _ in range(22):
            report = self.cli("--source-id", "telegram-123", "cycle")
            if report.get("waiting") == "preview":
                break
        self.assertEqual(report["waiting"], "preview")
        self.chat("/revise A ubah judul")
        api = Mock()
        flush(api, "fake", 123, self.root, POLICY)
        api.assert_not_called()

    def test_delayed_progress_after_revision(self):
        self.chat("/scout")
        self.chat("Garap A sampai preview")
        with self.assertRaises(ValueError):
            self.poll(11, "/progress A", fail=True)
        self.chat("/revise A ubah judul")
        self.assertEqual(self.poll(11, "/progress A"), [])

    def test_adapter_cycle_and_preview(self):
        self.chat("/scout")
        self.cli("chat", "--enqueue", "Garap A sampai preview")
        for _ in range(20):
            room = self.cli("cycle")
            if room["status"] == "REVIEWING" and room["attempt"] == 2:
                break
        with patch.dict(os.environ, ABONT_TELEGRAM_TOKEN="1:fake", ABONT_TELEGRAM_CHAT_ID="123"), \
                patch.object(sys, "argv", ["telegram", "--workspace", str(self.root), "--cycle"]), \
                patch.object(telegram, "call_api") as api:
            self.assertEqual(telegram.main(), 0)
            api.assert_called_once()
            job = self.chat("/progress A")
            self.assertIn("/submit example-bounty v2 " + job["approval"]["id"], api.call_args.args[2]["text"])

    def test_summary_excludes_private_fields(self):
        self.chat("/scout")
        job = self.chat("Garap A sampai preview")
        text = render(dict(job, brief="private-text", last={"detail": "private-text"}, strategy="private-text"))
        self.assertNotIn("private-text", text)
        self.assertIn(job["package"]["package_sha256"], text)


class LiveGateTests(unittest.TestCase):
    setUp = test_workflow.WorkflowTests.setUp
    advance = test_workflow.WorkflowTests.advance

    def test_notification_failure_rolls_back_checkpoint(self):
        core = Core(self.engine)
        core.watch_cycle("telegram-123")
        with patch.object(self.store, "enqueue", side_effect=ValueError("disk")):
            with self.assertRaisesRegex(ValueError, "disk"):
                self.engine.add(self.opportunity, dict(gates={"DISCOVERED": "selection"}))
        self.assertEqual(self.store.all(), [])
        self.assertEqual(self.store.events(self.key), [])

    def test_account_change_invalidates_remote_authorization(self):
        self.policies[2].update(mode="live", account_id="synthetic")
        self.engine.add(self.opportunity, dict(gates={}, mandate_id="test",
                                               instruction="garap a sampai submit", allow_submit=True))
        room = self.advance("WAITING_HUMAN")
        core = Core(self.engine)
        old = core.context(room)["approval"]["id"]
        sha = canonical_sha(room["execution"])
        self.policies[2]["account_id"] = "changed"
        with self.assertRaisesRegex(ValueError, "Approval"):
            self.engine.authorize(room, sha, old)
        self.assertEqual(self.store.get(self.key)["status"], "WAITING_HUMAN")
        self.assertNotIn(("submitter", "send"), self.worker.calls)
