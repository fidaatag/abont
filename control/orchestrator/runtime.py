"""Select one trusted local profile. Never interpret a command from bounty data."""
import json
import shlex
import shutil
import sys
from dataclasses import dataclass

from .contracts import canonical_sha


@dataclass(frozen=True)
class Runtime:
    name: str
    worker: tuple
    recorder: tuple = ()
    kit: tuple = ()

    @property
    def fingerprint(self):
        return canonical_sha(vars(self))

    def command(self, role, action, mode):
        if role == "session":
            return self.recorder
        if role == "kit" or (role == "submitter" and mode == "live"):
            return self.kit
        if role == "submitter":
            return (sys.executable, "-m", "control.adapters.fixture")
        return self.worker

    def check(self, recorded, live):
        for label, argv in (("worker", self.worker), ("recorder", self.recorder if recorded else None),
                            ("kit", self.kit if recorded or live else None)):
            if argv is not None and (not argv or not shutil.which(argv[0])):
                raise ValueError(f"Missing executable for {label}")


def load_runtime(directory, override=None):
    if override:
        argv = shlex.split(override)
        if not argv:
            raise ValueError("Empty worker")
        return Runtime("override", tuple(argv))
    path = directory / "runtime.json"
    if not path.exists():
        return Runtime("fixture", (sys.executable, "-m", "control.adapters.fixture"))
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or not isinstance(data.get("profiles"), dict):
        raise ValueError("Invalid runtime registry")
    name = data.get("active")
    if not isinstance(name, str) or not name.strip() or name == "fixture":
        raise ValueError("Set active runtime profile")
    profile = data["profiles"].get(name)
    if not isinstance(profile, dict) or "worker" not in profile or set(profile) - {"worker","recorder","kit"}:
        raise ValueError("Invalid runtime profile")
    for argv in profile.values():
        if not isinstance(argv, list) or not argv or not all(isinstance(v, str) and v.strip() for v in argv):
            raise ValueError("Runtime commands must be non-empty argv arrays")
    return Runtime(name, **{k: tuple(v) for k, v in profile.items()})
