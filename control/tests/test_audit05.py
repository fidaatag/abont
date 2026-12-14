"""Cross-phase regressions. Local workers and synthetic clocks only."""
from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import patch

from control.chat import Session
from control.orchestrator.dispatcher import Dispatcher, workspace_lock
from control.orchestrator.engine import Engine
from control.orchestrator.runtime import Runtime
from control.tests import test_chat, test_phase2, test_phase5, test_workflow


class AuditTests(unittest.TestCase):
    setUp = test_workflow.WorkflowTests.setUp
    restart = test_workflow.WorkflowTests.restart
    advance = test_workflow.WorkflowTests.advance
    live_mock = test_phase2.DeliveryTests.live_mock
    item = test_phase5.OperationsTests.item

    def assert_no_fallback(self, order):
        session = Session(self.engine)
        session.handle("/mode auto")
        with patch.object(self.engine, "catalog", return_value=[self.item(self.key)]) as scout:
            with self.assertRaises(ValueError):
                session.handle(order, enqueue=True)
            scout.assert_not_called()
        self.assertEqual(self.store.all(), [])
        self.assertIsNone(Session(self.engine).handle("/policy")["schedule"])

    def test_unknown_slug_never_selects_another_bounty(self):
        self.assert_no_fallback("Garap missing-bounty sampai submit")

    def test_schedule_must_not_substitute_a_specific_job(self):
        self.assert_no_fallback("Setiap 2 jam selama 24 jam garap missing-bounty sampai submit")

    def test_stale_scheduled_order_is_not_authority(self):
        session = Session(self.engine)
        session.handle("/mode auto")
        with patch.object(self.engine, "catalog", return_value=[self.item(self.key)]):
            session.handle("Setiap 2 jam selama 24 jam garap bounty gratis sampai submit", enqueue=True)
        room = self.store.get(self.key)
        controls = dict(room["controls"], instruction="setiap 2 jam selama 24 jam garap missing-bounty sampai submit")
        self.engine.save(room, "DISCOVERED", "Old order", controls=controls)
        self.restart()
        for _ in range(20):
            if not self.engine.tick():
                break
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_submit_keyword_is_not_a_second_target(self):
        session = Session(self.engine)
        session.snapshot({"a": self.item(self.key), "b": self.item("submit")}, {})
        job = session.handle("Garap A sampai submit", enqueue=True)
        self.assertEqual(job["bounty_id"], self.key)

    def test_restart_does_not_exceed_lookup_reservation_limit(self):
        self.policies[0]["max_reconciliation_checks"] = 1
        self.worker.send_pending = True
        self.engine.add(self.opportunity)
        room = self.advance("RECONCILING")
        self.engine.save(room, "RECONCILING", "Stopped just after reserving final lookup",
                         reconcile_checks=1, not_before=None)
        self.restart()
        self.assertEqual(self.engine.tick()["status"], "WAITING_HUMAN")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)
        self.assertNotIn(("submitter", "reconcile"), self.worker.calls)
        self.engine.resume(self.store.get(self.key))
        self.assertEqual(self.engine.tick()["status"], "SUBMITTED")

    def test_preflight_age_includes_time_away_from_core(self):
        self.live_mock()
        self.advance("SUBMITTING")
        original = self.worker.call
        def slow(*args):
            result = original(*args)
            self.now += timedelta(seconds=65)
            return result
        with patch.object(self.worker, "call", side_effect=slow):
            self.engine.tick()
        self.assertIsNone(self.store.get(self.key).get("preflight_at"))
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_late_unchanged_assignment_consumes_retry_and_cost_once(self):
        self.policies[0]["max_cost_usd"] = 3
        self.engine.add(self.opportunity)
        start = datetime.now(timezone.utc)
        with workspace_lock(self.root) as fd:
            runner = Dispatcher(Runtime("test", ("offline",)), 120, fd)
            runner.attach(self.store, self.root)
            engine = Engine(self.root, self.store, runner, self.policies, lambda: self.now)
            with patch("control.orchestrator.dispatcher.datetime") as clock, \
                    patch.object(runner, "_invoke", return_value=({}, 1)):
                clock.now.side_effect = [start, start + timedelta(seconds=121)]
                engine.tick()
        job = self.store.get(self.key)
        self.assertEqual(job["cost_usd"], 1)
        self.assertEqual(job["failures"], 1)
        self.assertTrue(job["not_before"])
        self.assertIsNone(self.engine.tick())

    def test_changed_budget_cannot_run_scheduled_scout(self):
        session = Session(self.engine)
        session.handle("/mode auto")
        with patch.object(self.engine, "catalog", return_value=[self.item(self.key)]):
            session.handle("Setiap 2 jam selama 24 jam garap bounty gratis sampai submit", enqueue=True)
        self.now += timedelta(hours=3)
        self.policies[0]["max_cost_usd"] = 1
        with patch.object(self.engine, "catalog") as catalog:
            self.assertEqual(Session(self.engine).cycle()["status"], "BLOCKED")
            catalog.assert_not_called()


class CombinedTests(unittest.TestCase):
    setUp = test_chat.ChatTests.setUp
    cli = test_chat.ChatTests.cli

    def test_malformed_envelope_retains_reported_cost(self):
        import shlex
        import sys
        self.cli("add", str(test_workflow.OPPORTUNITY))
        cmd = shlex.join([sys.executable, "-c", 'print(\'{"payload":{},"cost_usd":1,"unexpected":true}\')'])
        self.cli("--worker", cmd, "tick")
        job = self.cli("status")[0]
        self.assertEqual(job["cost_usd"], 1)
        self.assertEqual(job["status"], "FAILED")

    def test_private_schedule_profiles_restart_and_report(self):
        import json
        import os
        import shutil
        import sys
        from control.adapters import telegram
        from control.orchestrator.contracts import CONTROL

        policy = self.root / "policy"
        shutil.copytree(CONTROL / "policies", policy)
        budget = policy / "budget.json"
        budget.write_text(json.dumps(dict(json.loads(budget.read_text()), result_check_minutes=5,
                                          reconciliation_interval_seconds=0)))
        cmd = [sys.executable, "-m", "control.adapters.fixture"]
        (policy / "runtime.json").write_text(json.dumps(dict(active="general", roles={"executor": "builder"},
            profiles={k: dict(worker=cmd, model=k, provider="offline") for k in ("general", "builder")})))
        args = ["--policies", str(policy)]
        self.cli(*args, "chat", "/mode auto")
        message = dict(chat=dict(type="private", id=123), text="Setiap 1 jam selama 24 jam garap bounty gratis "
                       "sampai submit, maksimal 1 submit per hari WIB", **{"from": {"id": 123}})
        cursor = self.root / "cursor"

        def poll():
            with patch.object(telegram, "call_api", side_effect=[[dict(update_id=19, message=message)], {}]):
                telegram.poll("fake", 123, self.root, policy, cursor, True)

        poll()
        with patch.dict(os.environ, ABONT_FIXTURE_RECEIPT="pending"):
            for _ in range(22):
                job = self.cli(*args, "cycle")
                if job["status"] == "RECONCILING":
                    break
        self.assertEqual(job["status"], "RECONCILING")
        self.assertEqual(job["models"]["executor"]["profile"], "builder")
        self.assertEqual(job["models"]["reviewer"]["profile"], "general")
        cursor.unlink()
        poll()
        self.assertEqual(self.cli(*args, "cycle")["status"], "SUBMITTED")
        self.assertEqual(self.cli(*args, "cycle")["status"], "AWAITING_RESULT")
        with patch.dict(os.environ, ABONT_FIXTURE_OUTCOME="LOST"):
            self.assertEqual(self.cli(*args, "cycle")["status"], "COMPLETED")
        report = self.cli(*args, "chat", "/report")
        self.assertEqual(len(report["jobs"]), 1)
        self.assertEqual(report["usage"]["daily_used"], 1)
        self.assertEqual(report["report"]["modes"]["simulation"]["lost"], 1)
        self.assertEqual(report["report"]["modes"]["simulation"]["payments"], 0)
        log = self.cli(*args, "chat", "/diagnose example-bounty")
        self.assertEqual([a["action"] for a in log["assignments"] if a["role"] == "submitter"],
                         ["reconcile", "send"])
