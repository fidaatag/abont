"""Offline model registry, dispatch and restart tests."""
import json
import shutil
import sys
import unittest
from unittest.mock import patch

from control.orchestrator.contracts import CONTROL, canonical_sha
from control.orchestrator.runtime import ROLES, Runtime, load_runtime
from control.tests import test_chat, test_workflow


class ModelTests(unittest.TestCase):
    cli = test_chat.ChatTests.cli

    def setUp(self):
        test_chat.ChatTests.setUp(self)
        self.policy = self.root / "policy"
        shutil.copytree(CONTROL / "policies", self.policy)
        self.args = ["--policies", str(self.policy)]
        self.worker = [sys.executable, "-m", "control.tests.test_phase3"]
        self.data = dict(active="base", profiles={"base": dict(
            worker=self.worker, provider="local", model="small", kit=self.worker)})

    def write(self):
        (self.policy / "runtime.json").write_text(json.dumps(self.data))

    def context(self):
        return self.cli(*self.args, "chat", "/context example-bounty")

    def test_four_profiles_resume_and_transport(self):
        self.data["roles"] = {}
        for role in ROLES:
            self.data["roles"][role] = role
            self.data["profiles"][role] = dict(worker=self.worker + [role], allowed_roles=[role],
                                               provider="offline", model=role + "-v1")
        self.data["profiles"]["executor"]["recorder"] = self.worker + ["executor"]
        self.write()
        runtime = load_runtime(self.policy)
        self.assertEqual(runtime.command("submitter", "send", "live"), tuple(self.worker))
        self.assertIsNone(runtime.selection("submitter"))
        self.assertTrue(all(p["executable"] for p in self.cli(*self.args, "chat", "/doctor")["profiles"].values()))
        item = json.loads(test_workflow.OPPORTUNITY.read_text())
        source = self.root / "record.json"
        source.write_text(json.dumps(dict(item, requires_bundle=True, kit_version="1")))
        self.cli(*self.args, "add", str(source))
        with patch.dict("os.environ", {"ABONT_MODEL": "wrong"}):
            self.cli(*self.args, "run", "--max-steps", "6")
            first = self.context()
            self.assertTrue(first["session_id"])
            self.cli(*self.args, "run")
        job = self.context()
        self.assertEqual(job["session_id"], first["session_id"])
        self.assertEqual(job["runtime"], "executor")
        self.assertEqual(job["attempt"], 2)
        self.assertEqual(job["status"], "AWAITING_RESULT")
        self.assertEqual(job["receipt"]["package_sha256"], job["package"]["package_sha256"])
        self.assertEqual(set(job["models"]), set(ROLES))
        for role, model in job["models"].items():
            self.assertEqual(model["profile"], role)
            self.assertEqual(model["reported"]["model"], role + "-v1")
            self.assertEqual(model["identity"], "reported")
        assignments = self.cli(*self.args, "chat", "/diagnose example-bounty")["assignments"]
        self.assertEqual([a["action"] for a in assignments if a["role"] == "session"],
                         ["execute", "resume", "execute", "start"])

    def test_single_profile_unknown_identity(self):
        self.data["profiles"]["base"]["worker"] = [sys.executable, "-m", "control.adapters.fixture"]
        self.write()
        self.cli(*self.args, "discover")
        self.cli(*self.args, "run")
        job = self.context()
        self.assertEqual(job["status"], "AWAITING_RESULT")
        self.assertEqual(set(job["models"]), set(ROLES))
        for model in job["models"].values():
            self.assertEqual(model["requested"], "small")
            self.assertIsNone(model["reported"])
            self.assertEqual(model["identity"], "unverified")

    def test_invalid_registry(self):
        for roles in ({"submitter": "base"}, {"review": "base"}, {"research": "missing"},
                      {"executor": []}, None):
            with self.subTest(roles=roles), self.assertRaises(ValueError):
                self.data["roles"] = roles
                self.write()
                load_runtime(self.policy)
        self.data["roles"] = {}
        for field, value in (("allowed_roles", ["executor"]), ("provider", None), ("model", ""),
                             ("worker", "cmd"), ("model", "unsafe\nvalue")):
            with self.subTest(field=field), self.assertRaises(ValueError), patch.dict(
                    self.data["profiles"]["base"], {field: value}):
                self.write()
                load_runtime(self.policy)

    def test_drift_and_override_before_scout(self):
        self.write()
        self.cli(*self.args, "add", str(test_workflow.OPPORTUNITY))
        self.cli(*self.args, "--worker", "unused", "tick", expected=2)
        self.data["profiles"]["base"]["model"] = "different"
        self.write()
        self.assertIn("original runtime", self.cli(*self.args, "tick", expected=2))
        self.cli("tick", expected=2)
        self.assertEqual(self.context()["status"], "DISCOVERED")
        self.assertEqual(Runtime("old", ("cmd",)).fingerprint, canonical_sha(
            dict(name="old", worker=["cmd"], recorder=[], kit=[])))

    def test_invalid_identity_blocks_legacy_room_without_retry(self):
        self.cli("add", str(test_workflow.OPPORTUNITY))
        self.data["profiles"]["base"]["worker"] += ["invalid"]
        self.write()
        self.cli(*self.args, "run")
        job = self.context()
        self.assertEqual(job["status"], "BLOCKED")
        self.assertEqual(job["models"]["scout"]["identity"], "invalid")
        logs = self.cli(*self.args, "chat", "/diagnose example-bounty")
        self.assertEqual(len(logs["assignments"]), 1)
        self.assertNotIn("private-text", json.dumps(logs))

    def test_partial_mapping_keeps_active_and_requires_executor_recorder(self):
        self.data["profiles"]["base"]["recorder"] = self.worker
        self.data["profiles"]["build"] = dict(worker=self.worker, provider="local", model="big")
        self.data["roles"] = {"executor": "build"}
        self.write()
        runtime = load_runtime(self.policy)
        self.assertEqual(runtime.selection("scout")["profile"], "base")
        self.assertEqual(runtime.selection("session")["profile"], "build")
        with self.assertRaisesRegex(ValueError, "recorder"):
            runtime.check(True, False)

    def test_mismatch_retains_cost_and_rejects_result(self):
        self.data["profiles"]["base"]["worker"] += ["wrong"]
        self.write()
        self.cli(*self.args, "add", str(test_workflow.OPPORTUNITY))
        self.cli(*self.args, "tick")
        job = self.context()
        self.assertEqual(job["status"], "FAILED")
        self.assertEqual(job["cost_usd"], 1)
        self.assertEqual(job["models"]["scout"]["identity"], "mismatch")
        self.assertEqual(job["models"]["scout"]["state"], "failed")
        self.assertNotIn("receipt", job)


if __name__ == "__main__":
    import os
    from pathlib import Path
    from control.adapters import fixture
    from control.tests import phase2_worker

    req = json.load(sys.stdin)
    assert req["context"]["submission"]["mode"] == "simulation"
    role, action = req["role"], req["action"]
    room = req["context"]["room"]
    result = {"cost_usd": 0}
    if role == "kit":
        assert "selection" not in req and "ABONT_MODEL" not in os.environ
    else:
        route = req["selection"]
        assert all(os.environ["ABONT_" + k.upper()] == v for k, v in route.items())
        if sys.argv[1] == "invalid":
            result.update(inference=dict(provider="offline", model="private-text invalid"))
        elif sys.argv[1] == "wrong":
            result.update(cost_usd=1, inference=dict(provider="local", model="other"))
        else:
            assert sys.argv[1] == route["profile"] == ("executor" if role == "session" else role)
            result["inference"] = dict(provider="offline", model=sys.argv[1] + "-v1")
    if role == "scout":
        payload = fixture.scout(room)
    elif role == "research":
        payload = phase2_worker.research(room)
    elif role == "reviewer":
        payload = fixture.reviewer(room)
    elif action == "probe":
        payload = dict(available=True, capabilities=["development"], tool_version="test-3",
                       bounty_id=room["bounty_id"])
    else:
        payload = phase2_worker.report(role, action, Path(req["room_path"]), room)
    print(json.dumps(dict(result, payload=payload)))
