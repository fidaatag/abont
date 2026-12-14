"""Phase 2 regression tests. No credentials or provider access."""
import json
import shutil
import sys
import subprocess
import time
import unittest
from datetime import timedelta
from unittest.mock import patch

from control.orchestrator.contracts import CONTROL
from control.orchestrator.runtime import load_runtime
from control.tests import test_chat, test_workflow, phase2_worker


class RuntimeTests(unittest.TestCase):
    setUp = test_chat.ChatTests.setUp
    cli = test_chat.ChatTests.cli

    def profile(self, name):
        policies = self.root / name
        shutil.copytree(CONTROL / "policies", policies)
        command = [sys.executable, "-m", "control.tests.phase2_worker"]
        profiles = {"simple": {"worker": [sys.executable, "-m", "control.adapters.fixture"]},
                    "recorded": dict(worker=command, recorder=command, kit=command)}
        (policies / "runtime.json").write_text(json.dumps(dict(active=name, profiles=profiles)))
        return policies

    def test_two_cli_profiles_same_input_and_profile_pin(self):
        first = self.profile("simple")
        second = self.profile("recorded")
        results = []
        for policy in [first, second]:
            args = ["--workspace", str(policy / "workspace"), "--policies", str(policy)]
            self.cli(*args, "add", str(test_workflow.OPPORTUNITY))
            self.cli(*args, "run", "--max-steps", "4")
            self.cli(*args, "--policies", str(second if policy == first else first), "tick", expected=2)
            self.cli(*args, "run")
            job = self.cli(*args, "chat", "/context example-bounty")
            self.assertEqual(job["runtime"], policy.name)
            self.assertEqual(job["status"], "AWAITING_RESULT")
            results.append(job["execution_sha256"])
        self.assertEqual(results[0], results[1])

    def test_recording_subprocess_restart(self):
        args = ["--policies", str(self.profile("recorded"))]
        item = json.loads(test_workflow.OPPORTUNITY.read_text())
        source = self.root / "sample.json"
        source.write_text(json.dumps(dict(item, requires_bundle=True, kit_version="1")))
        self.cli(*args, "add", str(source))
        self.cli(*args, "run", "--max-steps", "6")
        initial = self.cli(*args, "chat", "/context example-bounty")
        self.assertTrue(initial["session_id"])
        self.cli(*args, "run")
        job = self.cli(*args, "chat", "/context example-bounty")
        self.assertEqual(job["session_id"], initial["session_id"])
        self.assertEqual(job["receipt"]["package_sha256"], job["package"]["package_sha256"])
        self.assertEqual(job["attempt"], 2)

    def test_stale_executor_never_publishes_and_cost_survives(self):
        script = self.root / "slow.py"
        script.write_text(
            "import sys,json,time,pathlib\n"
            "from control.adapters import fixture\n"
            "request=json.load(sys.stdin)\n"
            "room=request['context']['room']\n"
            "path=pathlib.Path(request['room_path'])\n"
            "if request['action']=='probe':\n"
            " result=dict(available=True,capabilities=['development'],tool_version='1',bounty_id=room['bounty_id'])\n"
            " cost=0\n"
            "else:\n"
            " result=fixture.executor(room,path)\n"
            " cost=1\n"
            " time.sleep(2)\n"
            "print(json.dumps(dict(payload=result,cost_usd=cost)))\n")
        # Python -c keeps the repository on sys.path without changing sys.path in the worker.
        import shlex
        args = ["--worker", shlex.join([sys.executable, "-c", script.read_text()])]
        self.cli("add", str(test_workflow.OPPORTUNITY))
        self.cli("run", "--max-steps", "2")
        self.cli(*args, "run", "--max-steps", "2")
        folder = self.root / "rooms" / "example-bounty"
        with subprocess.Popen([sys.executable, "-m", "control.cli", "--workspace", str(self.root),
                               *args, "tick"], stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            for _ in range(60):
                if list(folder.glob(".work-*/deliverables/index.html")):
                    break
                time.sleep(.05)
            self.assertTrue(list(folder.glob(".work-*/deliverables/index.html")))
            self.cli("chat", "/pause example-bounty")
            _, err = proc.communicate(timeout=6)
            self.assertEqual(proc.returncode, 0, err)
        self.assertFalse((folder / "deliverables/index.html").exists())
        self.assertFalse((folder / "versions").exists())
        self.assertEqual(self.cli("status", "example-bounty")["cost_usd"], 1)

    def test_missing_recorder_fails_before_build(self):
        profile = self.profile("simple")
        with self.assertRaisesRegex(ValueError, "recorder"):
            load_runtime(profile).check(True, False)


class DeliveryTests(unittest.TestCase):
    setUp = test_workflow.WorkflowTests.setUp
    restart = test_workflow.WorkflowTests.restart
    advance = test_workflow.WorkflowTests.advance

    def live_mock(self):
        self.policies[2].update(mode="live", account_id="synthetic", live_approval="policy")
        self.engine.add(self.opportunity, dict(gates={}, mandate_id="synthetic-order",
                                               instruction="garap a sampai submit", allow_submit=True))

    def test_session_resume_and_versions(self):
        self.engine.add(dict(self.opportunity, requires_bundle=True))
        self.advance("EXECUTING")
        session = self.engine.tick()["session"]
        self.assertNotIn(("session", "execute"), self.worker.calls)
        self.restart()
        room = self.advance("AWAITING_RESULT")
        self.assertEqual(session, room["session"])
        self.assertEqual(self.worker.calls.count(("session", "start")), 1)
        self.assertEqual(self.worker.calls.count(("session", "resume")), 1)
        first, second = [self.folder / p["directory"] for p in room["packages"]]
        self.assertNotEqual((first/"deliverables/index.html").read_bytes(),
                            (second/"deliverables/index.html").read_bytes())
        self.assertIn("attempt 1", (first/"evidence/synthetic.txt").read_text())

    def test_changed_session_blocks_before_revision(self):
        self.engine.add(dict(self.opportunity, requires_bundle=True))
        self.advance("REVISION_REQUIRED")
        self.advance("EXECUTING")
        actual = phase2_worker.report

        def renamed(*args):
            return dict(actual(*args), session_id="different")

        with patch.object(phase2_worker, "report", side_effect=renamed):
            self.assertEqual(self.engine.tick()["status"], "BLOCKED")
        self.assertEqual(self.worker.calls.count(("session", "execute")), 1)

    def test_bundle_retry_reuses_draft(self):
        self.engine.add(dict(self.opportunity, requires_bundle=True))
        self.advance("EXECUTING")
        self.engine.tick()
        draft = self.engine.tick()["draft"]
        with patch.object(phase2_worker, "report", return_value={"valid": False}):
            blocked = self.engine.tick()
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(draft, blocked["draft"])
        self.restart()
        self.engine.resume(self.store.get(self.key))
        self.assertEqual(self.engine.tick()["status"], "REVIEWING")
        self.assertEqual(self.worker.calls.count(("session", "execute")), 1)

    def test_kit_version_mismatch(self):
        self.engine.add(dict(self.opportunity, requires_bundle=True, kit_version="2"))
        self.advance("BLOCKED")
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_preflight_wrong_account(self):
        self.live_mock()
        self.advance("SUBMITTING")
        original = phase2_worker.report

        def wrong(*args):
            return dict(original(*args), account_id="wrong")

        with patch.object(phase2_worker, "report", side_effect=wrong):
            self.assertEqual(self.engine.tick()["status"], "BLOCKED")
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_modified_archive_after_preflight(self):
        self.live_mock()
        self.advance("SUBMITTING")
        job = self.engine.tick()
        self.assertIsNotNone(job["preflight_at"])
        (self.folder / job["package"]["directory"] / "package.bin").write_bytes(b"tampered")
        self.assertEqual(self.engine.tick()["status"], "REVISION_REQUIRED")
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_wrong_receipt_account_then_lookup(self):
        self.live_mock()
        self.advance("SUBMITTING")
        self.engine.tick()
        call = self.worker.call

        def wrong(*args):
            payload, cost = call(*args)
            payload["receipt"]["account_id"] = "different"
            return payload, cost

        with patch.object(self.worker, "call", side_effect=wrong):
            self.assertEqual(self.engine.tick()["status"], "RECONCILING")
        self.restart()
        self.now += timedelta(seconds=61)
        self.assertEqual(self.engine.tick()["status"], "SUBMITTED")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)

    def test_incomplete_proof_without_transcript_is_blocked(self):
        self.engine.add(dict(self.opportunity, requires_bundle=True))
        self.advance("EXECUTING")
        self.engine.tick()
        self.engine.tick()
        original = phase2_worker.report

        def missing(*args):
            return dict(original(*args), evidence=[])

        with patch.object(phase2_worker, "report", side_effect=missing):
            self.assertEqual(self.engine.tick()["status"], "BLOCKED")
        self.assertNotIn(("reviewer", "run"), self.worker.calls)

    def test_expired_preflight_must_be_refreshed(self):
        self.live_mock()
        self.advance("SUBMITTING")
        self.engine.tick()
        self.now += timedelta(seconds=61)
        self.assertEqual(self.engine.tick()["status"], "SUBMITTING")
        self.assertEqual(self.worker.calls.count(("kit", "preflight")), 2)
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_recording_cannot_reconstruct_prior_history(self):
        self.engine.add(dict(self.opportunity, requires_bundle=True))
        original = phase2_worker.research

        def full(room):
            return dict(original(room), recording={"scope": "full"})

        with patch.object(phase2_worker, "research", side_effect=full):
            self.advance("BLOCKED")
        self.assertNotIn(("session", "start"), self.worker.calls)
