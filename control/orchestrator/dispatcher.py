"""Send one structured instruction to a trusted worker process."""

import fcntl
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import json
import math
import os
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

from .contracts import CONTROL, canonical_sha
from .runtime import identifier


class RejectedResult(ValueError):
    """Do not accept output, but preserve a valid reported cost."""
    def __init__(self, reason, cost):
        super().__init__(reason)
        self.cost = cost


class ModelError(RejectedResult):
    def __init__(self, cost):
        super().__init__("Invalid or mismatched model report", cost)


def record_model(trace, result):
    trace["cost_usd"] = result["cost_usd"]
    if "inference" not in result:
        return
    report = result["inference"]
    if (not isinstance(report, dict) or set(report) != {"provider", "model"}
            or not all(identifier(v) for v in report.values())):
        trace["identity"] = "invalid"
        return
    trace["reported"] = report
    trace["identity"] = "reported" if all(trace[k] == v for k, v in report.items()) else "mismatch"



@contextmanager
def workspace_lock(workspace):
    path = workspace / ".control.lock"
    workspace.mkdir(parents=True, exist_ok=True)
    with path.open("a") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        yield file.fileno()


class StaleResult(RuntimeError):
    pass


class Dispatcher:
    def __init__(self, runtime, timeout, lock_fd):
        self.runtime = runtime
        self.command = runtime.worker
        if not self.command:
            raise ValueError("a worker command is required")
        self.timeout = timeout
        self.lock_fd = lock_fd

    def attach(self, store, workspace):
        self.store = store
        self.workspace = workspace
        # Only the process holding the worker slot can declare the former owner gone.
        with (workspace / ".worker.lock").open("a") as slot:
            try:
                fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return
            with store.db:
                store.db.execute("UPDATE assignments SET state='abandoned',detail='owner exited' "
                                 "WHERE state='active'")

    def call(self, role, action, room_dir, context, timeout=None):
        timeout = timeout or self.timeout
        room = context.get("room", {})
        key = room.get("bounty_id")
        version = room.get("checkpoint_version")
        db = self.store.db
        start = datetime.now(timezone.utc)
        expires = start + timedelta(seconds=timeout)
        assignment = uuid4().hex
        route = self.runtime.selection(role)
        trace = None
        if route:
            trace = dict(profile=route["profile"], provider=route["provider"], model=route["model"],
                         source=route["source"], identity="unverified", reported=None, cost_usd=None,
                         attempt=room.get("attempt"), runtime_sha=self.runtime.fingerprint)
        owner = f"{os.getpid()}-{uuid4().hex}"
        with (self.workspace / ".worker.lock").open("a") as slot:
            try:
                fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("Worker sibuk. Gunakan /workers") from None
            with db:
                db.execute("INSERT INTO assignments VALUES(?,?,?,?,?,?,?,?,?,'active',NULL)",
                           (assignment, owner, key, version, role, action, start.isoformat(),
                            start.isoformat(), expires.isoformat()))
                claim = dict(assignment=assignment, bounty=key, role=role, action=action)
                if trace:
                    claim["selection"] = trace
                self.store.audit(start.isoformat(), "claim", claim)
            self.lease = (assignment, owner)
            self.slot_fd = slot.fileno()
            result = None
            state, detail = "failed", "worker failed"
            fcntl.flock(self.lock_fd, fcntl.LOCK_UN)
            try:
                result = self._invoke(role, action, room_dir, context, timeout, trace)
                if trace and trace["identity"] in {"invalid", "mismatch"}:
                    raise ModelError(result[1])
                state, detail = "returned", "envelope received"
            except (ValueError, OSError) as error:
                if isinstance(error, RejectedResult) and result is None:
                    result = (None, error.cost)
                detail = type(error).__name__
                if str(error).startswith(f"{role} {action} "):
                    detail = str(error)
                raise
            finally:
                fcntl.flock(self.lock_fd, fcntl.LOCK_EX)
                now = datetime.now(timezone.utc)
                changed = key and self.store.get(key)["checkpoint_version"] != version
                stale = changed or (now > expires and result is not None)
                if stale and result is not None:
                    state = "stale"
                    detail = json.dumps({"sha256": canonical_sha(result[0]), "cost_usd": result[1]})
                if trace:
                    detail = json.dumps(dict(selection=trace, outcome=detail))
                with db:
                    updated = db.execute("UPDATE assignments SET state=?,detail=? WHERE id=? "
                                         "AND owner=? AND state='active'", (state, detail, assignment, owner))
                    self.store.audit(now.isoformat(), state, {"assignment": assignment})
                if updated.rowcount and stale and not changed and result is not None:
                    # The checkpoint still belongs to us. Apply the normal failure budget.
                    raise RejectedResult("Worker response arrived after the assignment deadline", result[1])
                if stale and result and key and result[1]:
                    current = self.store.get(key)
                    self.store.update(current, current["status"], now.isoformat(),
                                      "Late worker cost retained without accepting artifacts",
                                      cost_usd=current["cost_usd"] + result[1])
                if not updated.rowcount or stale:
                    raise StaleResult("Hasil terlambat. Periksa /diagnose sebelum melanjutkan")
            return result

    def _invoke(self, role, action, room_dir, context, timeout, trace):
        envelope = {
            "assignment_id": self.lease[0], "role": role, "action": action, "room_path": str(room_dir),
            "control_path": str(CONTROL),
            "role_path": str(CONTROL / "agents" / f"{role}.md"),
            "context": context,
        }
        mode = context["submission"]["mode"]
        command = self.runtime.command(role, action, mode)
        if not command:
            raise ValueError(f"Missing command for {role}")
        env = dict(os.environ)
        env.pop("ABONT_TELEGRAM_TOKEN", None)
        for field in ("profile", "provider", "model"):
            key = "ABONT_" + field.upper()
            env.pop(key, None)
            if trace:
                env[key] = trace[field]
        if trace:
            envelope["selection"] = {k: trace[k] for k in ("profile", "provider", "model")}
        if role not in {"submitter", "kit", "results"}:
            for key in list(env):
                if key.startswith(("MAKEFUN_", "ABONT_MAKEFUN_")):
                    env.pop(key)
        with subprocess.Popen(
            [*command, role, action], env=env, cwd=Path.cwd(), encoding="utf-8",
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            start_new_session=True, pass_fds=(self.slot_fd,),
        ) as process:
            try:
                request = json.dumps(envelope, allow_nan=False)
                deadline = time.monotonic() + timeout
                while True:
                    try:
                        output, _ = process.communicate(request, timeout=min(1, max(0, deadline-time.monotonic())))
                        break
                    except subprocess.TimeoutExpired:
                        if time.monotonic() >= deadline:
                            raise
                        request = None
                        with self.store.db:
                            self.store.db.execute("UPDATE assignments SET heartbeat=? WHERE id=? "
                                                  "AND owner=? AND state='active'",
                                                  (datetime.now(timezone.utc).isoformat(), *self.lease))
            except subprocess.TimeoutExpired as exc:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.communicate()
                raise ValueError(f"{role} {action} exceeded the worker timeout") from exc
            if process.returncode != 0:
                raise ValueError(f"{role} {action} failed with exit code {process.returncode}")
        result = json.loads(output)
        expected = {"payload", "cost_usd"}
        if trace and isinstance(result, dict) and "inference" in result:
            expected.add("inference")
        if not isinstance(result, dict) or "cost_usd" not in result:
            raise ValueError("invalid worker response envelope")
        cost = result["cost_usd"]
        if type(cost) not in (int, float) or cost < 0 or cost > sys.float_info.max or not math.isfinite(cost):
            raise ValueError("invalid worker cost")
        if trace:
            record_model(trace, result)
        if set(result) != expected:
            raise RejectedResult("invalid worker response envelope", cost)
        return result["payload"], cost
