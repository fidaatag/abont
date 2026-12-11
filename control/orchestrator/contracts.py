"""Validate stage contracts, calculate scores, and pin candidate files."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

CONTROL = Path(__file__).resolve().parents[1]


def canonical_sha(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def validate(name, value):
    json.dumps(value, allow_nan=False)
    schema = json.loads((CONTROL / "contracts" / f"{name}.schema.json").read_text())
    errors = Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value)
    error = next(errors, None)
    if error:
        raise ValueError(f"{name} at {error.json_path}: {error.validator} constraint failed")
    return value


def manifest(folder, location):
    directory = folder / location
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError(f"missing or unsafe {location}/ directory")
    files = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"symlinks are unsupported in {location}/")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"expected a regular candidate file in {location}/")
        with path.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        files[path.relative_to(folder).as_posix()] = digest
    return files


def check_candidate(folder, execution):
    for field, location in (("artifacts", "deliverables"), ("evidence", "evidence")):
        reported = {item["path"]: item["sha256"] for item in execution[field]}
        if len(reported) != len(execution[field]) or reported != manifest(folder, location):
            raise ValueError(f"{location}/ does not match the candidate manifest")


def check_review(candidate, research, review, policy):
    if review["execution_sha256"] != canonical_sha(candidate) or review["iteration"] != candidate["attempt"]:
        raise ValueError("review targets a different execution")
    required = {criterion["id"]: criterion for criterion in research["requirements"]}
    actual = {item["id"]: item["status"] for item in review["hard_requirements"]}
    if len(actual) != len(review["hard_requirements"]) or actual.keys() != required.keys():
        raise ValueError("review must evaluate every hard requirement exactly once")
    has_transcript = any(item["kind"] == "transcript" for item in candidate["evidence"])
    evaluated = []
    for entry in review["hard_requirements"]:
        criterion = required[entry["id"]]
        if criterion["kind"] == "transcript" and not has_transcript:
            entry = entry | {"status": "FAIL", "basis": "Candidate contains no transcript evidence"}
        evaluated.append(entry)
    statuses = {entry["status"] for entry in evaluated}
    weights = policy["weights"]
    score = sum(Decimal(str(review["scores"][key])) * Decimal(str(weight))
                for key, weight in weights.items()) / Decimal(100)
    if "BLOCKED" in statuses:
        decision = "BLOCKED"
    elif "FAIL" in statuses or score < Decimal(str(policy["minimum_quality_score"])):
        decision = "REVISE"
    else:
        decision = "PASS"
    if decision != review["decision"]:
        raise ValueError(f"review decision disagrees with the quality gate: expected {decision}")
    if decision == "REVISE" and not review["issues"]:
        raise ValueError("revision requires actionable issues")
    return review | {"hard_requirements": evaluated, "score": float(score),
                     "passing_score": policy["minimum_quality_score"]}
