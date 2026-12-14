"""Business-critical regression checks for the deterministic engine."""

import json
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
from pathlib import Path

from control.adapters import fixture
from control.tests import phase2_worker
from control.database.store import Store
from control.orchestrator.contracts import CONTROL, canonical_sha, check_review, validate
from control.orchestrator.engine import Engine, read_policies
from control.orchestrator.state_machine import check_transition

OPPORTUNITY = Path(__file__).resolve().parents[2] / "rooms/example-bounty/opportunity.json"


class Worker:
    def __init__(self):
        self.calls = []
        self.send_pending = False
        self.bad_receipt = False
        self.execution_cost = 0

    def call(self, role, action, room_dir, context, timeout):
        self.calls.append((role, action))
        room = context["room"]
        if role == "scout":
            return fixture.scout(room), 0
        if role == "research":
            return phase2_worker.research(room), 0
        if role in {"session", "kit"}:
            return phase2_worker.report(role, action, room_dir, room), 0
        if role == "executor":
            return fixture.executor(room, room_dir), self.execution_cost
        if role == "reviewer":
            return fixture.reviewer(room), 0
        simulated = {**room, "intent": {**room["intent"], "mode": "simulation"}}
        result = fixture.submission(simulated, "reconcile")
        result["mode"] = room["intent"]["mode"]
        result["receipt"]["mode"] = room["intent"]["mode"]
        if self.send_pending and action == "send":
            result.update(outcome="PENDING", message="No receipt yet")
            del result["receipt"]
        if self.bad_receipt and "receipt" in result:
            result["receipt"]["execution_sha256"] = "0" * 64
        return result, 0


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.db = self.root / "control/database/control.sqlite"
        self.store = Store(self.db)
        self.addCleanup(lambda: self.store.close())
        self.worker = Worker()
        self.policies = read_policies(CONTROL / "policies")
        self.now = datetime(2040, 1, 1, tzinfo=timezone.utc)
        self.engine = Engine(self.root, self.store, self.worker, self.policies, lambda: self.now)
        self.opportunity = json.loads(OPPORTUNITY.read_text())
        self.key = self.opportunity["bounty_id"]
        self.folder = self.root / "rooms" / self.key

    def advance(self, status):
        for _ in range(25):
            room = self.store.get(self.key)
            if room["status"] == status:
                return room
            self.assertIsNotNone(self.engine.tick())
        self.fail(f"did not reach {status}")

    def restart(self):
        self.store.close()
        self.store = Store(self.db)
        self.engine = Engine(self.root, self.store, self.worker, self.policies, lambda: self.now)

    def test_full_feedback_and_result(self):
        self.engine.add(self.opportunity)
        room = self.advance("AWAITING_RESULT")
        self.assertEqual([review["score"] for review in room["reviews"]], [81.5, 91.75])
        self.assertEqual(room["receipt"]["mode"], "simulation")
        self.assertEqual([call for call in self.worker.calls if call[0] == "submitter"],
                         [("submitter", "send")])
        result = self.engine.record_result(room, "LOST", "Fictional outcome")
        self.assertEqual(result["status"], "COMPLETED")

    def test_intent_and_delayed_receipt_survive_restart(self):
        self.worker.send_pending = True
        self.engine.add(self.opportunity)
        intent = self.advance("SUBMITTING")["intent"]
        self.restart()
        self.assertEqual(self.engine.tick()["status"], "RECONCILING")
        self.restart()
        self.assertIsNone(self.engine.tick())
        self.now += timedelta(seconds=61)
        self.assertEqual(self.engine.tick()["receipt"]["intent_id"], intent["intent_id"])
        self.assertEqual([call for call in self.worker.calls if call[0] == "submitter"],
                         [("submitter", "send"), ("submitter", "reconcile")])

    def test_recovery_of_reserved_send_does_not_send(self):
        self.engine.add(self.opportunity)
        room = self.advance("SUBMITTING")
        # Model a process death after the durable send reservation and before any result.
        self.store.update(room, "RECONCILING", self.now.isoformat(), "Reserved")
        self.restart()
        self.assertEqual(self.engine.tick()["status"], "SUBMITTED")
        self.assertNotIn(("submitter", "send"), self.worker.calls)
        self.assertIn(("submitter", "reconcile"), self.worker.calls)

    def test_hash_change_after_approval_routes_to_revision(self):
        self.engine.add(self.opportunity)
        self.advance("SUBMITTING")
        (self.folder / "deliverables/index.html").write_text("changed")
        self.assertEqual(self.engine.tick()["status"], "REVISION_REQUIRED")
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_missing_transcript_fails_hard_gate_even_at_100(self):
        self.engine.add(self.opportunity)
        room = self.advance("REVIEWING")
        room["research"]["requirements"][0]["kind"] = "transcript"
        review = fixture.reviewer(room)
        review["scores"] = dict.fromkeys(review["scores"], 100)
        review["decision"] = "PASS"
        with self.assertRaisesRegex(ValueError, "expected REVISE"):
            check_review(room["execution"], room["research"], review, self.policies[1])

    def test_refuses_mismatched_receipt_and_stops_after_bounded_checks(self):
        self.policies[0]["max_reconciliation_checks"] = 1
        self.worker.bad_receipt = True
        self.engine.add(self.opportunity)
        self.advance("RECONCILING")
        self.assertFalse((self.folder / "receipt.json").exists())
        self.now += timedelta(seconds=61)
        room = self.engine.tick()
        self.assertEqual(room["status"], "WAITING_HUMAN")
        self.assertEqual(room["resume_to"], "RECONCILING")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)

    def test_review_limit_prevents_submission(self):
        self.policies[0]["max_revisions"] = 0
        self.engine.add(self.opportunity)
        room = self.advance("FAILED")
        self.assertEqual(room["attempt"], 1)
        self.assertFalse(any(role == "submitter" for role, _ in self.worker.calls))

    def test_cost_breach_stops_before_review(self):
        self.worker.execution_cost = 1
        self.engine.add(self.opportunity)
        room = self.advance("FAILED")
        self.assertEqual(room["cost_usd"], 1)
        self.assertNotIn(("reviewer", "run"), self.worker.calls)

    def test_deadline_buffer_blocks_start(self):
        self.opportunity["deadline_at"] = (self.now + timedelta(minutes=1)).isoformat()
        self.engine.add(self.opportunity)
        self.assertEqual(self.engine.tick()["status"], "EXPIRED")
        self.assertEqual(self.worker.calls, [])

    def test_live_approval_is_bound_to_exact_candidate(self):
        self.policies[2].update(mode="live", account_id="synthetic")
        self.engine.add(self.opportunity, dict(gates={}, mandate_id="synthetic-order",
                                               instruction="garap a sampai submit", allow_submit=True))
        room = self.advance("WAITING_HUMAN")
        with self.assertRaisesRegex(ValueError, "pending live approval"):
            self.engine.authorize(room, "0" * 64)
        result = self.engine.authorize(room, canonical_sha(room["execution"]))
        self.assertEqual(result["status"], "APPROVED")
        self.assertEqual(self.advance("AWAITING_RESULT")["receipt"]["mode"], "live")

    def test_room_mode_cannot_be_promoted_silently(self):
        self.engine.add(self.opportunity)
        self.advance("APPROVED")
        self.policies[2]["mode"] = "live"
        with self.assertRaisesRegex(ValueError, "restore the room submission mode"):
            self.engine.tick()
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_repair_checkpoint_files_and_validate_path(self):
        validate("opportunity", self.opportunity)
        with self.assertRaises(ValueError):
            self.engine.add(self.opportunity | {"bounty_id": "../outside"})
        self.engine.add(self.opportunity)
        room = self.advance("APPROVED")
        (self.folder / "execution.json").unlink()
        self.engine.sync(room)
        disk = json.loads((self.folder / "execution.json").read_text())
        self.assertEqual(disk, room["execution"])
        with self.assertRaises(ValueError):
            check_transition("DISCOVERED", "SUBMITTED")

    def test_three_failed_reviews_stop_before_fourth_build(self):
        from control.chat import Session
        session = Session(self.engine)
        session.snapshot({"a": self.opportunity}, {})
        original = fixture.reviewer

        def failing(room):
            result = original(room)
            failed = original(dict(room, attempt=1))
            return dict(result, scores=failed["scores"], issues=failed["issues"], decision="REVISE")

        with patch.object(fixture, "reviewer", side_effect=failing):
            result = session.handle("Garap A sampai preview. Maksimal dua revisi.")
        self.assertEqual(result["attempt"], 3)
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(self.worker.calls.count(("executor", "run")), 3)
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_quota_resets_at_wib_midnight(self):
        self.now = self.now.replace(hour=16, minute=59)
        controls = {"allow_submit": True, "daily_limit": 1, "gates": {}}
        self.engine.add(self.opportunity, controls)
        self.advance("AWAITING_RESULT")
        self.key = "second"
        self.engine.add(dict(self.opportunity, bounty_id=self.key), controls)
        self.advance("SUBMITTING")
        wait = self.engine.tick()
        self.assertEqual(wait["not_before"], "2040-01-02T00:00:00+07:00")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)
        self.now += timedelta(minutes=2)
        self.advance("AWAITING_RESULT")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 2)


if __name__ == "__main__":
    unittest.main()
