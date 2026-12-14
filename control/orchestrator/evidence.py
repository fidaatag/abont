"""Cross-check trusted adapter reports against the durable room."""
from .artifacts import digest
from .contracts import canonical_sha, check_candidate, validate


def recorded(room):
    return bool(room["opportunity"].get("requires_bundle") or room["research"].get("recording")) or any(
        r["kind"] == "transcript" for r in room["research"]["requirements"])


def require(result, **expected):
    if not isinstance(result, dict) or any(
            type(result.get(k)) is not type(v) or result[k] != v for k, v in expected.items()):
        raise ValueError("Adapter binding mismatch: " + ", ".join(expected))


def label(result, key):
    value = result.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > 256:
        raise ValueError("Invalid adapter field " + key)
    return value


def capabilities(room, report):
    require(report, available=True, bounty_id=room["bounty_id"])
    required = next(r["required_capabilities"] for r in room["scout"]["opportunities"]
                    if r["bounty_id"] == room["bounty_id"])
    caps = report.get("capabilities")
    if not isinstance(caps, list) or not all(isinstance(c, str) for c in caps) or not set(required) <= set(caps):
        raise ValueError("Runtime lacks required capabilities")
    return {"tool_version": label(report, "tool_version"), "capabilities": caps}


def session(room, report, now):
    require(report, recording=True, bounty_id=room["bounty_id"], session_key=room["session_key"])
    rules = room["research"].get("recording", {})
    parent = rules.get("parent_id")
    previous = room.get("session")
    if report.get("parent_id") is not None:
        label(report, "parent_id")
    if parent:
        require(report, parent_id=parent)
    info = dict(session_id=label(report, "session_id"), parent_id=report.get("parent_id"),
                tool_version=label(report, "tool_version"), runtime=room["runtime"],
                started_at=previous["started_at"] if previous else now, scope=["execute", "test", "revise"])
    if previous and info != previous:
        raise ValueError("Original session or runner changed")
    return info


def bundle(room, report, path):
    current = room.get("session") or {}
    require(report, valid=True, compatible=True, bounty_id=room["bounty_id"], attempt=room["attempt"],
            session_id=current.get("session_id"), parent_id=current.get("parent_id"),
            execution_sha256=canonical_sha(room["draft"]["execution"]))
    version = label(report, "kit_version")
    if room["kit_version"] != version:
        raise ValueError("Wrong kit version")
    execution = dict(room["draft"]["execution"])
    extra = report.get("evidence")
    if not isinstance(extra, list) or any(not isinstance(e, dict) or e.get("kind") != "transcript" for e in extra):
        raise ValueError("Invalid kit evidence")
    if recorded(room):
        if not current:
            raise ValueError("Missing original recording")
        require(report, complete=True, scope=current["scope"])
        if not extra:
            raise ValueError("Missing transcript export")
    execution["evidence"] = execution["evidence"] + extra
    validate("execution", execution)
    check_candidate(path, execution)
    for item in extra:
        if digest(path / item["path"]) != item["sha256"]:
            raise ValueError("Invalid transcript export")
    proof = {k: report.get(k) for k in ("kit_version", "session_id", "parent_id", "scope", "complete",
                                      "manifest_sha256", "package_sha256", "execution_sha256")}
    proof["valid"] = True
    return execution, proof


FIELDS = ("account_id", "submission_channel", "package_sha256", "manifest_sha256", "attempt")


def identity(room, policy):
    controls = room.get("controls", {})
    return dict(account_id=policy.get("account_id") if room["mode"] == "live" else "offline",
                submission_channel=room["research"]["submission_channel"],
                package_sha256=room["package"]["package_sha256"],
                manifest_sha256=room["package"]["manifest_sha256"], attempt=room["attempt"],
                platform="makefun", request_id=room["request_id"],
                authority=controls.get("decision_id") or controls.get("mandate_id") or room["request_id"],
                post_url=controls.get("post_url"), policy_sha256=canonical_sha(policy))


def preflight(room, report):
    intent = room["intent"]
    require(report, eligible=True, compatible=True, rules_valid=True, account_verified=True,
            bounty_id=room["bounty_id"], intent_id=intent["intent_id"],
            kit_version=room["package"]["proof"]["kit_version"],
            **{k: intent[k] for k in FIELDS})
    if room["opportunity"].get("requires_manual_post"):
        require(report, post_verified=True, post_url=intent["post_url"])
