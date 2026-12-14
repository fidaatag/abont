"""Offline scheduling, fault isolation and outcome accounting."""
import json
import os
import shutil
import sys
import unittest
from datetime import timedelta
from unittest.mock import patch

from control.chat import Session
from control.intent import parse
from control.orchestrator import operations
from control.orchestrator.contracts import CONTROL
from control.tests import test_chat, test_workflow


ORDER = "Setiap 1 jam selama 24 jam garap bounty gratis sampai submit"


class OperationsTests(unittest.TestCase):
    setUp = test_workflow.WorkflowTests.setUp
    restart = test_workflow.WorkflowTests.restart
    advance = test_workflow.WorkflowTests.advance

    def item(self, key):
        return dict(self.opportunity, bounty_id=key, requires_manual_post=False,
                    entry_fee_usd=0, registration_open=True)

    def schedule(self, order=ORDER):
        session = Session(self.engine)
        session.handle("/mode auto")
        with patch.object(self.engine, "catalog", return_value=[self.item(self.key)]):
            session.handle(order, enqueue=True)
        return operations.active(self.store)

    def cycle(self):
        return Session(self.engine).cycle()

    def test_period_target_and_daily_grammar(self):
        intent = parse((ORDER + ", maksimal 3 submit per hari WIB, maksimal 4 submit selama periode, "
                        "target 2 receipt").lower(), "work")
        self.assertEqual((intent.daily_limit, intent.period_limit, intent.target), (3, 4, 2))
        self.assertTrue(intent.allow_submit)
        self.assertFalse(parse(ORDER.lower() + ", target 3 receipt jika cocok", "work").allow_submit)
        with self.assertRaises(ValueError):
            parse("garap a sampai submit, target 2 receipt", "work")

    def test_sleep_restart_and_expiry_before_send(self):
        schedule = self.schedule()
        self.now += timedelta(hours=6, minutes=10)
        self.restart()
        with patch.object(self.engine, "catalog", return_value=[self.item(self.key)]) as catalog:
            self.cycle()
            self.cycle()
            catalog.assert_called_once()
        self.advance("SUBMITTING")
        self.now += timedelta(hours=18)
        self.restart()
        self.assertEqual(self.cycle()["period_id"], schedule["id"])
        self.assertEqual(self.cycle()["status"], "BLOCKED")
        self.assertNotIn(("submitter", "send"), self.worker.calls)
        self.assertIsNone(operations.active(self.store))

    def test_stopped_schedule_does_not_revive(self):
        self.schedule()
        Session(self.engine).handle("/stop")
        self.restart()
        Session(self.engine).handle("/resume")
        self.assertEqual(self.cycle()["status"], "BLOCKED")
        self.assertEqual(self.worker.calls, [])

    def test_period_across_midnight_and_pending_reservation(self):
        self.now = self.now.replace(hour=16, minute=59)
        schedule = self.schedule(ORDER + ", maksimal 2 submit per hari WIB, maksimal 1 submit selama periode")
        self.worker.send_pending = True
        self.advance("RECONCILING")
        self.now += timedelta(minutes=2)
        self.restart()
        counts = operations.usage(self.engine, schedule)
        self.assertEqual((counts["daily_used"], counts["period_used"], counts["pending"]), (1, 1, 1))
        self.advance("AWAITING_RESULT")
        counts = operations.usage(self.engine, schedule)
        self.assertEqual((counts["daily_used"], counts["period_used"], counts["verified"]), (0, 1, 1))
        self.now += timedelta(hours=1)
        self.assertEqual(self.cycle()["summary"]["reason"], "period_limit")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)

    def test_expiry_does_not_cancel_lookup(self):
        self.schedule()
        self.worker.send_pending = True
        self.advance("RECONCILING")
        self.now += timedelta(hours=25)
        self.restart()
        self.assertEqual(self.cycle()["status"], "SUBMITTED")
        self.assertEqual(self.cycle()["status"], "AWAITING_RESULT")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)

    def test_rejected_candidate_releases_target(self):
        self.schedule(ORDER + ", target 1 receipt")
        self.now += timedelta(hours=1)
        self.assertEqual(self.cycle()["status"], "QUOTA")
        self.engine.save(self.store.get(self.key), "REJECTED", "not eligible")
        self.now += timedelta(hours=1)
        with patch.object(self.engine, "catalog", return_value=[self.item("next")]):
            self.assertEqual(self.cycle()["bounty_id"], "next")
        self.key = "next"
        self.advance("AWAITING_RESULT")
        self.now += timedelta(hours=1)
        self.assertEqual(self.cycle()["summary"]["reason"], "target")

    def test_bad_configuration_does_not_starve_other_room(self):
        self.engine.add(self.item("a"), {"max_cost_usd": 0, "gates": {}})
        self.engine.add(self.item("b"))
        self.policies[0]["max_cost_usd"] = 1
        self.assertEqual(self.cycle()["bounty_id"], "b")
        self.assertEqual(self.store.get("a")["status"], "DISCOVERED")
        self.assertTrue(self.store.db.execute("SELECT 1 FROM control_events WHERE kind='deferred'").fetchone())

    def test_wrong_result_bounded_and_manual_recovery(self):
        self.policies[0].update(result_check_minutes=1, max_attempts_per_stage=2)
        self.engine.add(self.opportunity)
        room = self.advance("AWAITING_RESULT")
        data = {k: room["receipt"][k] for k in ("receipt_id", "intent_id", "bounty_id", "mode", "account_id")}
        data.update(outcome="WON", source="offline")
        with patch.object(self.worker, "call", return_value=(dict(data, receipt_id="unrelated"), 0)):
            self.cycle()
            self.now += timedelta(minutes=2)
            self.assertTrue(self.cycle()["monitor_blocked"])
        self.assertEqual(self.cycle()["status"], "IDLE")
        self.engine.resume(self.store.get(self.key))
        with patch.object(self.worker, "call", return_value=(data, 0)):
            self.assertEqual(self.cycle()["result"]["outcome"], "WON")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)

    def test_result_cannot_switch_bounty_or_charge_for_lookup(self):
        self.policies[0].update(result_check_minutes=1)
        self.engine.add(self.opportunity)
        room = self.advance("AWAITING_RESULT")
        data = {k: room["receipt"][k] for k in ("receipt_id", "intent_id", "bounty_id", "mode", "account_id")}
        data.update(outcome="WON", source="test")
        with patch.object(self.worker, "call", return_value=(dict(data, bounty_id="other"), 0)):
            self.assertNotIn("result", self.cycle())
        self.now += timedelta(minutes=2)
        with patch.object(self.worker, "call", return_value=(data, 1)):
            job = self.cycle()
            self.assertEqual(job["cost_usd"], 1)
            self.assertTrue(job["monitor_blocked"])
            self.assertNotIn("result", job)

    def test_pending_result_survives_restart(self):
        self.policies[0].update(result_check_minutes=30)
        self.engine.add(self.opportunity)
        room = self.advance("AWAITING_RESULT")
        data = {k: room["receipt"][k] for k in ("receipt_id", "intent_id", "bounty_id", "mode", "account_id")}
        with patch.object(self.worker, "call", return_value=(dict(data, outcome="PENDING"), 0)):
            self.assertEqual(self.cycle()["status"], "AWAITING_RESULT")
        self.restart()
        self.now += timedelta(minutes=29)
        self.assertEqual(self.cycle()["status"], "IDLE")
        self.now += timedelta(minutes=1)
        with patch.object(self.worker, "call", return_value=(dict(data, outcome="LOST", source="test"), 0)):
            self.assertEqual(self.cycle()["result"]["outcome"], "LOST")
        with self.assertRaises(ValueError):
            from control.orchestrator.outcomes import followup
            followup(self.engine, self.store.get(self.key), "payment", "test", "1", "USDC")

    def test_policy_change_cannot_expand_schedule(self):
        self.schedule()
        self.policies[0]["max_cost_usd"] = 5
        self.assertFalse(Session(self.engine).handle("/policy")["schedule_active"])
        self.assertEqual(self.cycle()["status"], "BLOCKED")
        self.assertEqual(self.worker.calls, [])

    def test_report_does_not_recount_yesterday(self):
        self.engine.add(self.opportunity)
        room = self.advance("AWAITING_RESULT")
        self.now += timedelta(days=1)
        self.engine.record_result(room, "WON", "test", "2.5", "USD")
        report = Session(self.engine).handle("/report today")["report"]["modes"]["simulation"]
        self.assertEqual((report["receipts"], report["won"], report["payments"]), (0, 1, 0))
        self.assertEqual(report["awarded"], {"USD": "2.5"})
        self.assertEqual(report["received"], {})


class CliTests(unittest.TestCase):
    setUp = test_chat.ChatTests.setUp
    cli = test_chat.ChatTests.cli

    def policy(self, **options):
        directory = self.root / "policy"
        shutil.copytree(CONTROL / "policies", directory)
        path = directory / "budget.json"
        path.write_text(json.dumps(dict(json.loads(path.read_text()), **options)))
        return ["--policies", str(directory)]

    def test_process_timeout_leaves_next_room_ready(self):
        args = self.policy(worker_timeout_seconds=0.5)
        self.cli(*args, "add", str(test_workflow.OPPORTUNITY))
        item = self.root / "second.json"
        item.write_text(json.dumps(dict(json.loads(test_workflow.OPPORTUNITY.read_text()), bounty_id="second")))
        self.cli(*args, "add", str(item))
        job = self.cli(*args, "--worker", f'{sys.executable} -c "import time;time.sleep(5)"', "cycle")
        self.assertIn("timeout", job["last"]["detail"])
        self.assertTrue(job["not_before"])
        self.assertEqual(self.cli(*args, "cycle")["bounty_id"], "second")

    def test_fixture_lookup_and_payment_evidence(self):
        args = self.policy(result_check_minutes=60)
        self.cli(*args, "discover")
        self.cli(*args, "run")
        with patch.dict(os.environ, ABONT_FIXTURE_OUTCOME="WON"):
            job = self.cli(*args, "cycle")
        self.assertEqual(job["status"], "COMPLETED")
        key = job["bounty_id"]
        self.cli(*args, "claim", key, "--source", "synthetic claim")
        paid = [*args, "payment", key, "--source", "synthetic receipt", "--amount", "1.23", "--currency", "USDC"]
        self.cli(*paid)
        self.cli(*paid, expected=2)
        report = self.cli(*args, "chat", "/report")["report"]["modes"]["simulation"]
        self.assertEqual(report["received"], {"USDC": "1.23"})
        self.assertEqual(report["claims"], 1)
        self.assertEqual(report["awarded"], {})
