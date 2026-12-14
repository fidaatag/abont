"""Phase 0–2 audit. No network, signing or platform credentials."""
import warnings
import zipfile
from unittest import TestCase
from unittest.mock import patch

from control.chat import Session
from control.intent import parse
from control.orchestrator.artifacts import digest
from control.orchestrator.engine import hold
from control.tests import phase2_worker, test_workflow


class MandateTests(TestCase):
    setUp = test_workflow.WorkflowTests.setUp
    restart = test_workflow.WorkflowTests.restart
    advance = test_workflow.WorkflowTests.advance

    def test_conditional_order_stops_at_preview_until_explicit_decision(self):
        chat = Session(self.engine)
        chat.snapshot({"a": self.opportunity}, {})
        job = chat.handle("Garap A dan submit hanya setelah gue approve")
        self.assertFalse(job["mandate"]["allow_submit"])
        self.assertEqual(job["waiting"], "preview")
        self.assertNotIn(("submitter", "send"), self.worker.calls)
        self.restart()
        self.assertIsNone(self.engine.tick())
        result = Session(self.engine).handle("/submit A v2 " + job["approval"]["id"])
        self.assertEqual(result["status"], "AWAITING_RESULT")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)

    def test_unknown_clauses_never_grant_delivery(self):
        for phrase in ["garap a dan submit bila gue bilang ok",
                       "garap a setelah persetujuan gue sampai submit",
                       "garap a dan submit only after approval",
                       "garap a sampai submit kecuali ada biaya",
                       "setiap 2 jam selama 24 jam garap bounty gratis sampai submit setelah konfirmasi",
                       "garap a sampai submit, maksimal dua revisi, tunggu saya"]:
            with self.subTest(phrase=phrase):
                self.assertFalse(parse(phrase, "work").allow_submit)

    def test_documented_orders_still_allow_delivery(self):
        for phrase in ["garap a sampai submit, maksimal dua revisi",
                       "garap satu yang gratis $1–2 sampai submit. biaya $0.",
                       "setiap 2 jam selama 24 jam garap bounty gratis sampai submit, maksimal 5 submit per hari"]:
            with self.subTest(phrase=phrase):
                self.assertTrue(parse(phrase, "work").allow_submit)

    def test_old_intent_before_reservation_returns_to_preview(self):
        self.engine.add(self.opportunity)
        prior = self.advance("SUBMITTING")
        unsafe = dict(gates={}, instruction="garap a dan submit setelah konfirmasi", allow_submit=True)
        self.engine.save(prior, "SUBMITTING", "Legacy input", controls=unsafe)
        self.restart()
        job = self.engine.tick()
        self.assertEqual(hold(job), "preview")
        self.assertIsNone(job["intent"])
        self.assertEqual(job["prior_intent"], prior["intent"])
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_reserved_old_intent_is_lookup_only(self):
        self.engine.add(self.opportunity)
        prior = self.advance("SUBMITTING")
        unsafe = dict(gates={}, instruction="garap a dan submit setelah konfirmasi", allow_submit=True)
        self.engine.save(prior, "RECONCILING", "Already reserved", controls=unsafe)
        self.restart()
        self.assertEqual(self.engine.tick()["status"], "SUBMITTED")
        self.assertEqual([a for role, a in self.worker.calls if role == "submitter"], ["reconcile"])

    def test_live_policy_is_not_an_order(self):
        self.policies[2].update(mode="live", account_id="synthetic", live_approval="policy")
        self.engine.add(self.opportunity)
        self.assertEqual(hold(self.advance("APPROVED")), "preview")
        self.assertIsNone(self.engine.tick())
        self.assertNotIn(("submitter", "send"), self.worker.calls)

    def test_pending_slot_crosses_midnight_but_lookup_is_not_a_send(self):
        from datetime import timedelta
        self.now = self.now.replace(hour=16, minute=59)
        self.worker.send_pending = True
        self.policies[0]["max_reconciliation_checks"] = 1
        self.engine.add(self.opportunity)
        self.advance("RECONCILING")
        self.assertEqual(self.engine.daily_usage(), 1)
        self.now += timedelta(minutes=2)
        self.assertEqual(self.engine.daily_usage(), 1)
        self.worker.bad_receipt = True
        held = self.engine.tick()
        self.assertEqual(held["status"], "WAITING_HUMAN")
        self.assertEqual(self.engine.daily_usage(), 1)
        self.restart()
        self.engine.resume(self.store.get(self.key))
        self.worker.bad_receipt = False
        self.assertEqual(self.engine.tick()["status"], "SUBMITTED")
        self.assertEqual(self.engine.daily_usage(), 0)
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)

    def test_slug_cannot_supply_its_own_version(self):
        chat = Session(self.engine)
        chat.snapshot({"a": dict(self.opportunity, bounty_id="v2")}, {})
        chat.handle("Garap A sampai preview")
        with self.assertRaises(ValueError):
            chat.handle("/submit v2")
        self.assertNotIn(("submitter", "send"), self.worker.calls)


class PackageTests(TestCase):
    setUp = test_workflow.WorkflowTests.setUp
    advance = test_workflow.WorkflowTests.advance

    def test_untrusted_adapter_hash_never_overrides_contents(self):
        self.policies[2].update(mode="live", account_id="synthetic", live_approval="policy")
        self.engine.add(self.opportunity, dict(gates={}, mandate_id="synthetic-order",
                                               instruction="garap a sampai submit", allow_submit=True))
        self.advance("EXECUTING")
        draft = self.engine.tick()["draft"]
        original = phase2_worker.report
        for attack in ("junk", "duplicate", "wrong", "missing", "extra", "traversal"):
            def corrupt(role, action, path, room):
                result = original(role, action, path, room)
                archive = path / "package.bin"
                if attack == "junk":
                    archive.write_bytes(b"not-the-deliverable")
                else:
                    with warnings.catch_warnings(), zipfile.ZipFile(archive, "w") as z:
                        warnings.simplefilter("ignore", UserWarning)
                        if attack != "missing":
                            html = (path / "deliverables/index.html").read_bytes()
                            z.writestr("deliverables/index.html", b"x"*len(html) if attack == "wrong" else html)
                        if attack != "duplicate":
                            z.write(path / "evidence/markup.txt", "evidence/markup.txt")
                        if attack == "duplicate":
                            z.write(path / "deliverables/index.html", "deliverables/index.html")
                        if attack in {"extra", "traversal"}:
                            z.writestr("unexpected" if attack == "extra" else "../escape", b"x")
                result["package_sha256"] = digest(archive)
                return result

            with self.subTest(attack=attack), patch.object(phase2_worker, "report", side_effect=corrupt):
                job = self.engine.tick()
                self.assertEqual(job["status"], "BLOCKED")
                self.assertEqual(job["draft"], draft)
                self.assertNotIn(("submitter", "send"), self.worker.calls)
                self.engine.resume(job)
        self.advance("AWAITING_RESULT")
        self.assertEqual(self.worker.calls.count(("submitter", "send")), 1)
        self.assertEqual(self.worker.calls.count(("executor", "run")), 2)


class LocalKitTests(TestCase):
    def test_kit_uses_exact_competition_and_files(self):
        import json
        import tempfile
        from pathlib import Path
        from control.adapters.audit_makefun import inspect_kit

        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp)
            (kit / "cli").mkdir()
            files = []
            for name in ("RULES.txt", "cli/makefun.mjs"):
                (kit / name).write_bytes(b"offline")
                files.append(dict(path=name, size=7, sha256=digest(kit / name)))
            (kit / "kit.json").write_text(json.dumps(dict(format="agent-fun/kit/v1",
                                                           competition="demo", files=files)))
            self.assertEqual(len(inspect_kit(kit, "demo")), 2)
            with self.assertRaises(ValueError):
                inspect_kit(kit, "other")
            (kit / "cli/makefun.mjs").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                inspect_kit(kit, "demo")

    def test_git_object_not_working_copy(self):
        import subprocess
        import tempfile
        from pathlib import Path
        from control.adapters.audit_makefun import check_commit

        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=test", "-c",
                                                "user.email=test@example.invalid", *args], cwd=tmp)
            git("init", "-q")
            file = Path(tmp) / "index.html"
            file.write_bytes(b"reviewed")
            manifest = {"artifacts": [dict(path="deliverables/index.html", sha256=digest(file))]}
            git("add", "index.html")
            git("commit", "-qm", "reviewed")
            first = git("rev-parse", "HEAD").decode().strip()
            file.write_bytes(b"wrong")
            git("commit", "-qam", "wrong")
            second = git("rev-parse", "HEAD").decode().strip()
            file.write_bytes(b"reviewed")
            self.assertEqual(check_commit(Path(tmp), first, manifest), first)
            with self.assertRaisesRegex(ValueError, "differs"):
                check_commit(Path(tmp), second, manifest)
