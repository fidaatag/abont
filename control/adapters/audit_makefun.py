"""Read-only audit of a local MakeFun kit and the Git tree proposed for delivery.

Run from a trusted checkout. Never runs the kit, signs, pushes or uploads.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from control.orchestrator.artifacts import digest
from control.orchestrator.contracts import validate


def inspect_kit(kit, competition):
    meta = json.loads((kit / "kit.json").read_text())
    if meta.get("format") != "agent-fun/kit/v1" or meta.get("competition") != competition:
        raise ValueError("Unknown kit format or wrong competition")
    checked = {}
    for name in ("RULES.txt", "cli/makefun.mjs"):
        rows = [r for r in meta["files"] if r["path"] == name]
        path = kit / name
        if len(rows) != 1 or path.resolve() != kit.resolve() / name:
            raise ValueError("Invalid kit entry " + name)
        checksum = digest(path)
        if rows[0]["sha256"] != checksum or rows[0]["size"] != path.stat().st_size:
            raise ValueError("Kit content differs from kit.json for " + name)
        checked[name] = checksum
    return checked


def check_commit(repo, commit, execution):
    """For submissions where deliverables/ maps exactly to the repository root."""
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Use a full Git commit SHA")
    expected = {a["path"]: a["sha256"] for a in execution["artifacts"]}
    if not expected or len(expected) != len(execution["artifacts"]):
        raise ValueError("Ambiguous artifact manifest")

    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args],
                                       stderr=subprocess.DEVNULL, timeout=30)

    if git("cat-file", "-t", commit).strip() != b"commit":
        raise ValueError("Expected a commit object")
    entries = git("ls-tree", "-rz", commit).split(b"\0")
    for entry in entries:
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.split()
        key = "deliverables/" + name.decode("utf-8")
        if mode not in {b"100644", b"100755"} or kind != b"blob" or key not in expected:
            raise ValueError("Unexpected file or unsupported Git entry")
        if hashlib.sha256(git("cat-file", "blob", oid.decode("ascii"))).hexdigest() != expected.pop(key):
            raise ValueError("Commit differs from reviewed artifact")
    if expected:
        raise ValueError("Commit missing reviewed artifacts")
    return commit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("kit", "repo", "execution"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    try:
        execution = validate("execution", json.loads(args.execution.read_text()))
        files = inspect_kit(args.kit, execution["bounty_id"])
        commit = check_commit(args.repo, args.commit, execution)
        print(json.dumps(dict(kit_files=files, commit=commit, provider_verified=False)))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"Local MakeFun audit failed: {exc}\n")


if __name__ == "__main__":
    main()
