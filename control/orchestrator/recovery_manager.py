"""Project durable checkpoints to human-readable room files."""

import json
import os
import tempfile


def atomic_file(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as handle:
        temp = handle.name
        try:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
            os.replace(temp, path)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)


def write_json(path, value):
    atomic_file(path, json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def room_path(workspace, bounty_id):
    root = workspace / "rooms"
    path = root / bounty_id
    if root.is_symlink() or path.is_symlink():
        raise ValueError("rooms and room roots must be regular directories")
    return path


def project(workspace, room, events):
    path = room_path(workspace, room["bounty_id"])
    for directory in ("deliverables", "evidence", "reviews", "executions", "logs"):
        if (path / directory).is_symlink():
            raise ValueError(f"unsafe room directory: {directory}")
        (path / directory).mkdir(parents=True, exist_ok=True)
    write_json(path / "opportunity.json", room["opportunity"])
    write_json(path / "status.json", {
        "bounty_id": room["bounty_id"], "status": room["status"], "attempt": room["attempt"],
        "mode": room["mode"],
        "recorded_cost_usd": room["cost_usd"], "not_before": room.get("not_before"),
        "resume_to": room.get("resume_to"), "latest_event": events[-1],
    })
    outputs = {"package": "package.json", "session": "session.json", "scout": "scout.json", "research": "research.json", "execution": "execution.json",
               "intent": "submission.json", "receipt": "receipt.json", "result": "result.json",
               "claim": "claim.json", "payment": "payment.json"}
    for key, name in outputs.items():
        if room.get(key) is not None:
            write_json(path / name, room[key])
        else:
            (path / name).unlink(missing_ok=True)
    if room.get("research"):
        atomic_file(path / "brief.md", room["research"]["brief"].rstrip() + "\n")
    for execution in room["execution_history"]:
        write_json(path / "executions" / f"execution-{execution['attempt']:03}.json", execution)
    for review in room["reviews"]:
        write_json(path / "reviews" / f"review-{review['iteration']:03}.json", review)
    events_text = "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events)
    atomic_file(path / "logs/events.jsonl", events_text)
