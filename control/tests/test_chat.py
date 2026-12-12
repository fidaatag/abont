import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from control.cli import main
from control.chat import filters, matches
from control.orchestrator.engine import utc_now
from control.adapters import hermes, telegram


class ChatTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def cli(self, *args, expected=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--workspace", str(self.root), *args])
        self.assertEqual(code, expected, err.getvalue())
        return json.loads(out.getvalue()) if not code else err.getvalue()

    def chat(self, message, **kwargs):
        return self.cli("chat", message, **kwargs)

    def test_manual(self):
        found = self.chat("Carikan bounty gratis yang masih open, reward $1–2.")
        self.assertEqual(list(found["choices"]), ["a"])
        self.assertEqual(self.cli("run"), [])
        self.assertEqual(self.chat("Analisis A dulu")["waiting"], "plan")
        self.assertEqual(self.cli("run"), [])
        result = self.chat("Garap A sampai submit")
        self.assertEqual(result["attempt"], 2)
        self.assertEqual(result["status"], "AWAITING_RESULT")
        self.assertEqual(result["receipt"]["mode"], "simulation")

    def test_preview_is_durable(self):
        self.chat("/mode semi-auto")
        result = self.chat("Garap bounty gratis $1–2, tunjukkan preview sebelum submit")
        self.assertEqual(result["waiting"], "preview")
        self.assertEqual(self.cli("tick", "example-bounty")["status"], "IDLE")
        self.chat("/approve A v1", expected=2)
        self.assertEqual(self.cli("run"), [])
        self.assertEqual(self.chat("/approve A v2")["status"], "AWAITING_RESULT")

    def test_selection_pause_and_cancel(self):
        self.chat("/mode semi-auto")
        self.assertEqual(self.chat("Garap yang free reward $1–2")["waiting"], "selection")
        self.cli("chat", "--enqueue", "/approve A")
        self.chat("/pause A")
        self.assertEqual(self.cli("run"), [])
        self.cli("chat", "--enqueue", "/resume A")
        self.assertEqual(self.cli("cycle")["status"], "RESEARCHING")
        self.chat("/cancel A")
        self.assertEqual(self.cli("run"), [])

    def test_auto_and_schedule(self):
        self.chat("/mode auto")
        self.chat("Garap Z sampai submit", expected=2)
        result = self.chat("Setiap 2 jam selama 24 jam cari yang gratis, reward $1–2, maksimal 5 submit")
        self.assertEqual(result["status"], "AWAITING_RESULT")
        self.assertEqual(self.chat("/policy")["schedule"]["hours"], 2)
        self.assertEqual(self.cli("cycle")["status"], "IDLE")
        self.assertIsNone(self.chat("/stop")["schedule"])
        self.assertEqual(len(self.cli("status")), 1)

    def test_unknown_fee_and_closed_registration(self):
        item = {"deadline_at": "2099-01-01T00:00:00Z", "reward_usd": 2}
        rules = filters("/scout --free --open --max-reward 2")
        self.assertFalse(matches(item, rules, utc_now()))
        item.update(entry_fee_usd=0, registration_open=False)
        self.assertFalse(matches(item, rules, utc_now()))

    def test_private_chat(self):
        message = {"chat": {"type": "private", "id": 12}, "from": {"id": 12}, "text": "Garap A"}
        self.assertIsNone(telegram.requested_command(message, 42, True))
        self.assertEqual(telegram.requested_command(message, 12, True), ["chat", "--enqueue", "--", "Garap A"])

    def test_recorded_revisions(self):
        room = {"bounty_id": "test", "execution_history": [], "attempt": 1}
        request = {"room_path": str(self.root), "context": {"room": room}}
        actions = []

        def run(command, **kwargs):
            action = command[-1]
            actions.append(action)
            data = json.loads(kwargs["input"])
            if action != "start":
                self.assertEqual(data["session_id"], "recorded")
            output = {"session_id": "recorded", "recording": True, "valid": True,
                      "attempt": room["attempt"], "evidence": [{"kind": "transcript"}],
                      "payload": {"evidence": []}}
            return type("Response", (), {"stdout": json.dumps(output)})

        with patch.dict("os.environ", {"ABONT_SESSION_RUNNER": "test"}):
            with patch.object(hermes.subprocess, "run", side_effect=run):
                hermes.recorded_execution(request)
                room.update(attempt=2, execution_history=[{}])
                hermes.recorded_execution(request)
        self.assertEqual(actions, ["start", "execute", "bundle", "execute", "bundle"])

    def test_batch_and_post(self):
        item = self.chat("/scout")["choices"]["a"]
        other = dict(item, bounty_id="other", requires_manual_post=True)
        with patch("control.orchestrator.engine.Engine.catalog", return_value=[item, other]):
            self.chat("/scout")
        results = self.chat("Garap A dan B sampai submit")
        self.assertEqual(results[0]["status"], "AWAITING_RESULT")
        self.assertEqual(results[1]["waiting"], "post")
        self.assertEqual(self.cli("run"), [])
        self.chat("/post B https://example.com/status/123", expected=2)
        self.assertEqual(self.chat("/post B https://x.com/Author/status/123")["waiting"], "preview")
        self.assertEqual(self.chat("/approve B v2")["status"], "AWAITING_RESULT")

    def test_schedule_runs_again_without_duplicate(self):
        self.chat("/mode auto")
        self.chat("Setiap 1 jam selama 24 jam cari bounty gratis reward $1-2")
        import sqlite3
        with sqlite3.connect(self.root / "control/database/control.sqlite") as db:
            db.execute("""UPDATE chat SET data=json_set(data, '$.schedule.next', '2001-01-01T00:00:00Z')""")
        self.assertEqual(self.cli("cycle")["status"], "IDLE")
        self.assertEqual(len(self.cli("status")), 1)

    def test_revision_cap(self):
        self.chat("/scout")
        result = self.chat("Garap A sampai submit, maksimal 0 revisi")
        self.assertEqual(result["status"], "FAILED")
        self.assertNotIn("receipt", result)

    def test_telegram_queue_end_to_end(self):
        message = {"chat": {"type": "private", "id": 123}, "from": {"id": 123}}
        updates = [{"update_id": i, "message": dict(message, text=text)}
                   for i, text in enumerate(["/scout --free", "Garap A sampai preview"])]
        with patch.object(telegram, "call_api", side_effect=[updates, {}, {}]):
            telegram.poll("fake", 123, self.root, Path("control/policies"), self.root / "cursor", True)
        self.assertEqual(self.cli("status")[0]["status"], "DISCOVERED")
        self.cli("run")
        self.assertEqual(self.chat("/progress A")["waiting"], "preview")
