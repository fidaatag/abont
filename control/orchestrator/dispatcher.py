"""Send one structured instruction to a trusted worker process."""

import fcntl
import json
import math
import os
import shlex
import signal
import subprocess
from contextlib import contextmanager
from pathlib import Path

from .contracts import CONTROL


@contextmanager
def workspace_lock(workspace):
    path = workspace / ".control.lock"
    workspace.mkdir(parents=True, exist_ok=True)
    with path.open("a") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("workspace busy: another worker or Control process holds the lock") from exc
        yield file.fileno()


class Dispatcher:
    def __init__(self, command, timeout, lock_fd):
        self.command = shlex.split(command)
        if not self.command:
            raise ValueError("a worker command is required")
        self.timeout = timeout
        self.lock_fd = lock_fd

    def call(self, role, action, room_dir, context, timeout=None):
        envelope = {
            "role": role, "action": action, "room_path": str(room_dir),
            "control_path": str(CONTROL),
            "role_path": str(CONTROL / "agents" / f"{role}.md"),
            "context": context,
        }
        with subprocess.Popen(
            [*self.command, role, action], cwd=Path.cwd(), encoding="utf-8",
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            start_new_session=True, pass_fds=(self.lock_fd,),
        ) as process:
            try:
                output, _ = process.communicate(json.dumps(envelope, allow_nan=False), timeout=timeout or self.timeout)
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
        if not isinstance(result, dict) or set(result) != {"payload", "cost_usd"}:
            raise ValueError("invalid worker response envelope")
        cost = result["cost_usd"]
        if type(cost) not in (int, float) or not math.isfinite(cost) or cost < 0:
            raise ValueError("invalid worker cost")
        return result["payload"], cost
