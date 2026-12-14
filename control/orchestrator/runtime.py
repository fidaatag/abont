"""Resolve static role profiles from trusted local policy only."""
import json
import re
import shlex
import shutil
import sys
from dataclasses import dataclass, field

from .contracts import canonical_sha

ROLES = ("scout", "research", "executor", "reviewer")
COMMANDS = {"worker", "recorder", "kit"}


def identifier(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,127}", value))


def commands(profile):
    if "worker" not in profile:
        raise ValueError("Missing worker")
    result = {}
    for key in COMMANDS.intersection(profile):
        argv = profile[key]
        if not isinstance(argv, list) or not argv or not all(
                isinstance(v, str) and v.strip() and "\x00" not in v for v in argv):
            raise ValueError("Runtime commands must be non-empty argv arrays")
        result[key] = tuple(argv)
    return result


@dataclass(frozen=True)
class Runtime:
    name: str
    worker: tuple
    recorder: tuple = ()
    kit: tuple = ()
    routes: dict = field(default_factory=dict)

    @property
    def fingerprint(self):
        # Keep pre-phase-3 hashes stable for rooms already in progress.
        data = vars(self).copy()
        if not self.routes:
            data.pop("routes")
        return canonical_sha(data)

    def selection(self, role):
        return self.routes.get("executor" if role == "session" else role)

    @property
    def executor_name(self):
        return self.routes["executor"]["profile"] if self.routes else self.name

    def command(self, role, action, mode):
        if role == "results":
            return self.kit if mode == "live" else (sys.executable, "-m", "control.adapters.fixture")
        if role == "kit" or (role == "submitter" and mode == "live"):
            return self.kit
        if role == "submitter":
            return (sys.executable, "-m", "control.adapters.fixture")
        if role == "session":
            return self.recorder
        if self.routes:
            return self.routes[role]["worker"]
        return self.worker

    def check(self, recorded, live):
        for label, argv in (("worker", self.command("executor", "probe", None)),
                            ("recorder", self.recorder if recorded else None),
                            ("kit", self.kit if recorded or live else None)):
            if argv is not None and (not argv or not shutil.which(argv[0])):
                raise ValueError(f"Missing executable for {label}")


def load_runtime(directory, override=None):
    path = directory / "runtime.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    if not isinstance(data, dict) or not isinstance(data.get("profiles", {}), dict):
        raise ValueError("Invalid runtime registry")
    profiles = data.get("profiles", {})
    managed = "roles" in data or any(isinstance(p, dict) and set(p) - COMMANDS for p in profiles.values())
    if override:
        if managed:
            raise ValueError("Cannot override configured role profiles with --worker")
        argv = shlex.split(override)
        if not argv:
            raise ValueError("Empty worker")
        return Runtime("override", tuple(argv))
    if not path.exists():
        return Runtime("fixture", (sys.executable, "-m", "control.adapters.fixture"))
    name = data.get("active")
    if not isinstance(name, str) or not name.strip() or name == "fixture":
        raise ValueError("Set active runtime profile")
    profile = profiles.get(name)
    if not isinstance(profile, dict) or set(data) - {"active", "profiles", "roles"}:
        raise ValueError("Invalid runtime profile")
    if not managed:
        return Runtime(name, **commands(profile))

    roles = data.get("roles", {})
    if not isinstance(roles, dict) or set(roles) - set(ROLES):
        raise ValueError("Unknown runtime role")
    registry = {}
    for key, entry in profiles.items():
        if (not identifier(key) or key == "fixture" or not isinstance(entry, dict)
                or set(entry) - COMMANDS - {"model", "provider", "allowed_roles"}
                or not all(identifier(entry.get(k)) for k in ("provider", "model"))):
            raise ValueError("Invalid model profile")
        allowed = entry.get("allowed_roles", list(ROLES))
        if not isinstance(allowed, list) or any(role not in ROLES for role in allowed):
            raise ValueError("Invalid allowed_roles")
        registry[key] = commands(entry)
    routes = {}
    for role in ROLES:
        key = roles.get(role, name)
        if not identifier(key) or key not in registry or role not in profiles[key].get("allowed_roles", ROLES):
            raise ValueError(f"Missing or disallowed profile for {role}")
        routes[role] = dict(profile=key, provider=profiles[key]["provider"], model=profiles[key]["model"],
                            source="roles" if role in roles else "active", worker=registry[key]["worker"])
    executor = registry[routes["executor"]["profile"]]
    return Runtime(name, registry[name]["worker"], executor.get("recorder", ()),
                   registry[name].get("kit", ()), routes)
