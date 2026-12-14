"""Offline worker for the example Interactive Landing Page bounty."""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from control.orchestrator.contracts import canonical_sha, manifest


def scout(room):
    source = room["opportunity"]
    keys = ("bounty_id", "title", "source_url", "deadline_at", "reward_usd", "competition_count")
    item = {key: source[key] for key in keys}
    item.update(estimated_effort_minutes=45, estimated_cost_usd=0, feasibility_score=90,
                required_capabilities=["development"], decision="PROCEED",
                reason="Sourced synthetic opportunity with zero execution cost")
    return {"opportunities": [item]}


def research(room):
    source = room["opportunity"]["source_url"]
    return {
        "bounty_id": room["bounty_id"], "decision": "PROCEED",
        "reason": "Local HTML with one accessible interaction is feasible",
        "strategy": "Use a native disclosure enhanced with a concrete story and a small-screen layout.",
        "requirements": [
            {"id": "AC-01", "description": "Interactive, mobile-friendly page", "source": source,
             "method": "Inspect the viewport and native details control", "kind": "artifact"},
            {"id": "AC-02", "description": "Provide test evidence", "source": source,
             "method": "Check the evidence file identifies the markup checks", "kind": "evidence"},
        ],
        "acceptance_criteria": ["Page contains a viewport declaration and keyboard-friendly disclosure.",
                                "Document the markup checks for the exact candidate."],
        "brief": (
            "# Execution brief · Observatorium malam\n\n"
            "## Tujuan\n\n"
            "Buat landing page fiktif yang mengajak pengunjung membuka catatan sebuah observasi malam. "
            "Pakai satu interaksi yang bisa dipakai langsung dari halaman.\n\n"
            "## Hasil dan batas\n\n"
            "- Simpan HTML mandiri di `deliverables/index.html`.\n"
            "- Gunakan kontrol disclosure bawaan dan layout yang beradaptasi pada layar kecil.\n"
            "- Biaya tambahan nol. Kompetitor dan leaderboard dalam latihan tidak tersedia.\n\n"
            "## Kriteria dan bukti\n\n"
            "| ID | Hasil | Cek |\n| --- | --- | --- |\n"
            "| AC-01 | Halaman memuat viewport dan kontrol disclosure. | Periksa markup kandidat. |\n"
            "| AC-02 | Bukti cek tersedia. | Cocokkan `evidence/markup.txt` dengan kandidat. |\n\n"
            "Jalankan cek markup statis. Catat keterbatasan bila tidak ada cek browser. "
            "Kirim hasil hanya ke fixture lokal.\n"
        ),
        "limitations": ["Synthetic catalog. No competitor entries or leaderboard are accessible."],
        "submission_channel": "fixture:interactive-landing-page",
    }


def executor(room, folder):
    first = room["attempt"] == 1
    summary = "Explore the observatory" if first else "Open the 03:12 observation log"
    story = "See the stars." if first else "A cold blue flash crossed the ridge. Compare the sketch before dawn."
    page = (
        '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>Night Observatory</title>\n'
        '<style>main{max-width:42rem;margin:auto;padding:1rem}summary{padding:.75rem}</style>\n'
        '<main>\n<h1>Night Observatory</h1>\n'
        f'<details><summary>{summary}</summary><p>{story}</p></details>\n'
        '</main>\n</html>\n'
    )
    (folder / "deliverables/index.html").write_text(page, encoding="utf-8")
    checks = {'name="viewport"': "viewport declaration", "<details><summary>": "native disclosure"}
    observed = [description for fragment, description in checks.items() if fragment in page]
    (folder / "evidence/markup.txt").write_text(
        "Static markup checks: " + ", ".join(observed) + "\n", encoding="utf-8")
    return {
        "bounty_id": room["bounty_id"], "attempt": room["attempt"],
        "artifacts": [{"path": path, "sha256": sha} for path, sha in manifest(folder, "deliverables").items()],
        "evidence": [{"path": path, "sha256": sha, "kind": "test"}
                     for path, sha in manifest(folder, "evidence").items()],
        "checks": [
            {"criterion": "AC-01", "status": "PASS" if len(observed) == len(checks) else "FAIL",
             "observed": ", ".join(observed)},
            {"criterion": "AC-02", "status": "PASS", "observed": "Static checks recorded in markup.txt"},
        ],
        "summary": "Initial landing page" if first else "Specific story hook replacing generic interaction copy",
    }


def reviewer(room):
    first = room["attempt"] == 1
    scores = {
        "requirement_compliance": 100, "functional_quality": 85 if first else 90,
        "creativity_originality": 65 if first else 90, "visual_presentation": 70 if first else 85,
        "competitive_advantage": 60 if first else 80, "submission_readiness": 100,
    }
    return {
        "bounty_id": room["bounty_id"], "iteration": room["attempt"],
        "execution_sha256": canonical_sha(room["execution"]), "scores": scores,
        "hard_requirements": [
            {"id": item["id"], "status": "PASS", "basis": "Synthetic fixture criterion passed"}
            for item in room["research"]["requirements"]
        ],
        "issues": ([{"severity": "HIGH", "category": "creativity",
                     "problem": "The initial disclosure uses generic text",
                     "required_change": "Add a specific observation and narrative hook"}] if first else []),
        "preserve": ["Viewport declaration and native disclosure"],
        "limitations": ["Fixture scores simulate judging. No browser test or competitor evidence is claimed."],
        "decision": "REVISE" if first else "PASS",
    }


def submission(room, action):
    intent = room["intent"]
    bindings = {key: intent[key] for key in ("bounty_id", "intent_id", "execution_sha256", "mode")}
    if "package_sha256" in intent:
        from control.orchestrator.evidence import FIELDS
        bindings.update({k: intent[k] for k in FIELDS})
    if intent["mode"] != "simulation":
        raise ValueError("fixture refuses live submission")
    if action == "send" and os.environ.get("ABONT_FIXTURE_RECEIPT") == "pending":
        return bindings | {"outcome": "PENDING", "message": "Synthetic delayed receipt"}
    receipt = bindings | {"receipt_id": f"sim-{intent['intent_id'][:12]}",
                          "receipt_url": f"https://example.invalid/receipts/{intent['intent_id']}",
                          "verified_at": datetime.now(timezone.utc).isoformat()}
    return bindings | {"outcome": "VERIFIED", "message": "Offline simulation receipt", "receipt": receipt}


def main():
    request = json.load(sys.stdin)
    role = request["role"]
    if role == "scout" and request["action"] == "discover":
        sample = Path(__file__).resolve().parents[2] / "rooms/example-bounty/opportunity.json"
        entry = json.loads(sample.read_text())
        if request["context"].get("chat"):
            entry.update(entry_fee_usd=0, registration_open=True, reward_usd=2,
                         requires_bundle=False, requires_manual_post=False)
        print(json.dumps({"payload": [entry], "cost_usd": 0}))
        return
    room = request["context"]["room"]
    if role == "results":
        if room["mode"] != "simulation" or request["action"] != "lookup":
            raise ValueError("Offline result lookup only")
        payload = {k: room["receipt"][k] for k in ("bounty_id", "receipt_id", "intent_id", "mode", "account_id")}
        payload["outcome"] = os.environ.get("ABONT_FIXTURE_OUTCOME", "PENDING")
        if payload["outcome"] != "PENDING":
            payload["source"] = "Synthetic announcement"
    elif role == "scout":
        payload = scout(room)
    elif role == "research":
        payload = research(room)
    elif role == "executor" and request["action"] == "probe":
        payload = dict(available=True, capabilities=["development"], tool_version="fixture-1",
                       bounty_id=room["bounty_id"])
    elif role == "executor":
        payload = executor(room, Path(request["room_path"]))
    elif role == "reviewer":
        payload = reviewer(room)
    else:
        payload = submission(room, request["action"])
    print(json.dumps({"payload": payload, "cost_usd": 0}))


if __name__ == "__main__":
    main()
