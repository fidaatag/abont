"""Offline only. Never use this synthetic evidence as a real submission."""
import json
import sys
import zipfile
from pathlib import Path

from control.adapters import fixture
from control.orchestrator.artifacts import digest, manifest_rows
from control.orchestrator.contracts import canonical_sha
from control.orchestrator.evidence import FIELDS


def report(role, action, path, room):
    base = {"bounty_id": room["bounty_id"]}
    attempt = room["attempt"]
    session = room.get("session") or {}
    if action == "inspect":
        return dict(base, compatible=True, eligible=True, scope="execution", human_required=False,
                    account_id="synthetic", kit_version="1", channel=room["research"]["submission_channel"],
                    requires_recording=bool(room["opportunity"].get("requires_bundle")))
    if role == "session":
        if action in {"start", "resume"}:
            return dict(base, recording=True, session_key=room["session_key"],
                        session_id="synthetic-" + room["session_key"], parent_id="parent", tool_version="1")
        assert session["session_id"] and room["session_ready"]
        return dict(recording=True, session_id=session["session_id"], attempt=attempt,
                    execution=fixture.executor(room, path))
    if action == "preflight":
        intent = room["intent"]
        return dict(base, eligible=True, account_verified=True, rules_valid=True, compatible=True,
                    intent_id=intent["intent_id"], kit_version="1", **{k: intent[k] for k in FIELDS})
    assert action == "bundle"
    execution = room["draft"]["execution"]
    extra = []
    if session:
        transcript = path / "evidence" / "synthetic.txt"
        transcript.write_text(f"Offline fixture only, attempt {attempt}")
        extra.append(dict(path="evidence/synthetic.txt", kind="transcript", sha256=digest(transcript)))
    rows = manifest_rows(path, dict(execution, evidence=execution["evidence"] + extra))
    with zipfile.ZipFile(path / "package.bin", "w") as archive:
        for row in rows:
            archive.write(path / row["path"], row["path"])
    return dict(base, valid=True, complete=True, compatible=True, session_id=session.get("session_id"),
                parent_id=session.get("parent_id"), scope=session.get("scope"), attempt=attempt,
                evidence=extra, kit_version="1", execution_sha256=canonical_sha(execution),
                manifest_sha256=canonical_sha(rows), package_sha256=digest(path / "package.bin"))


def research(room):
    data = fixture.research(room)
    if room["opportunity"].get("requires_bundle"):
        data["requirements"].append(dict(data["requirements"][1], id="AC-03", kind="transcript"))
        data["recording"] = dict(scope="execution", parent_id="parent")
    return data


if __name__ == "__main__":
    request = json.load(sys.stdin)
    assert request["context"]["submission"]["mode"] == "simulation"
    role, action = request["role"], request["action"]
    room = request["context"]["room"]
    if role == "scout":
        payload = fixture.scout(room)
    elif role == "research":
        payload = research(room)
    elif role == "reviewer":
        payload = fixture.reviewer(room)
    elif action == "probe":
        payload = dict(available=True, capabilities=["development"], tool_version="test-2",
                       bounty_id=room["bounty_id"])
    elif role == "executor":
        payload = fixture.executor(room, Path(request["room_path"]))
    else:
        payload = report(role, action, Path(request["room_path"]), room)
    print(json.dumps(dict(payload=payload, cost_usd=0)))
