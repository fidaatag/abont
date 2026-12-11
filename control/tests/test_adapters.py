"""Test the adapter boundaries without contacting any real provider."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from control.adapters import hermes, telegram
from control.orchestrator.contracts import CONTROL


class AdapterTests(unittest.TestCase):
    def test_hermes_runtime_prompt_and_json_response(self):
        request = {
            "role": "research", "action": "run", "room_path": "/tmp/abont-test",
            "control_path": str(CONTROL), "role_path": "agents/research.md", "context": {},
        }

        def simulated_run(command, **kwargs):
            args = ["hermes-test", "chat", "--query-file", "-", "--oneshot"]
            self.assertEqual(command, args)
            self.assertEqual(kwargs["cwd"], request["room_path"])
            self.assertNotIn("ABONT_TELEGRAM_TOKEN", kwargs["env"])
            line = next(line for line in kwargs["input"].splitlines() if line.startswith("Response file: "))
            output = Path(line.removeprefix("Response file: "))
            output.write_text(json.dumps({"payload": {}, "cost_usd": 0}))

        with patch.dict("os.environ", {"ABONT_HERMES_BIN": "hermes-test", "ABONT_TELEGRAM_TOKEN": "mock"}):
            with patch.object(hermes.subprocess, "run", side_effect=simulated_run):
                self.assertEqual(hermes.generate(request), {"payload": {}, "cost_usd": 0})

    def test_telegram_restricts_sender_and_arguments(self):
        message = {"chat": {"type": "private", "id": 123}, "from": {"id": 123},
                   "text": "/authorize example-bounty " + "a" * 64}
        self.assertEqual(telegram.requested_command(message, 123),
                         ["authorize", "example-bounty", "a" * 64])
        self.assertIsNone(telegram.requested_command(message | {"from": {"id": 999}}, 123))
        self.assertIsNone(telegram.requested_command(message | {"chat": {"type": "group", "id": 123}}, 123))
        self.assertEqual(telegram.requested_command(message | {"text": "/resume ../unsafe"}, 123), [])
        self.assertEqual(telegram.requested_command(message | {"text": "/submit example-bounty"}, 123), [])
        self.assertEqual(telegram.requested_command(message | {"text": "/"}, 123), [])

    def test_telegram_retries_busy_queue_without_advancing_cursor(self):
        message = {"chat": {"type": "private", "id": 123}, "from": {"id": 123}, "text": "/status"}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cursor = root / "offset"
            with patch.object(telegram, "call_api", return_value=[{"update_id": 4, "message": message}]):
                with patch.object(telegram.subprocess, "run") as cli:
                    cli.return_value.returncode = 2
                    cli.return_value.stderr = "control: workspace busy"
                    telegram.poll("fake", 123, root, root, cursor)
            self.assertFalse(cursor.exists())
