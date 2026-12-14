"""Command-line entry point for MakeFun Control."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from control.core import Core
from control.orchestrator import outcomes
from control.database.store import Store
from control.orchestrator.runtime import load_runtime
from control.orchestrator.contracts import CONTROL, canonical_sha
from control.orchestrator.dispatcher import Dispatcher, workspace_lock, StaleResult
from control.orchestrator.engine import Engine, read_policies


def parser():
    options = argparse.ArgumentParser(description="Sequential MakeFun Control workflow engine")
    options.add_argument("--workspace", type=Path, default=Path.cwd())
    options.add_argument("--policies", type=Path, default=CONTROL / "policies")
    options.add_argument("--worker", help="Trusted worker command. Defaults to the simulated fixture.")
    options.add_argument("--request-id")
    options.add_argument("--source-id", default="cli")
    commands = options.add_subparsers(dest="action", required=True)
    chat = commands.add_parser("chat", help="ABONT prompt or slash command")
    chat.add_argument("message")
    chat.add_argument("--enqueue", action="store_true", help="Leave processing to cycle")
    commands.add_parser("cycle", help="Process scheduled discovery and one eligible transition")
    add = commands.add_parser("add", help="Register a sourced opportunity")
    add.add_argument("opportunity", type=Path)
    commands.add_parser("discover", help="Import sourced entries from the Scout adapter")
    tick = commands.add_parser("tick", help="Advance one eligible state or worker")
    tick.add_argument("bounty_id", nargs="?")
    run = commands.add_parser("run", help="Advance until idle or the step limit")
    run.add_argument("--max-steps", type=int, default=50)
    status = commands.add_parser("status", help="Show durable state")
    status.add_argument("bounty_id", nargs="?")
    for action in ("repair-files", "resume"):
        command = commands.add_parser(action)
        command.add_argument("bounty_id")
    approve = commands.add_parser("authorize")
    approve.add_argument("bounty_id")
    approve.add_argument("sha256")
    approve.add_argument("approval_id", nargs="?", default=argparse.SUPPRESS)
    final = commands.add_parser("result")
    final.add_argument("bounty_id")
    final.add_argument("outcome", choices=["WON", "LOST", "CANCELLED"])
    for name in ("claim", "payment", "result"):
        cmd = final if name == "result" else commands.add_parser(name, help="Record existing evidence only")
        if name != "result":
            cmd.add_argument("bounty_id")
        cmd.add_argument("--source", required=True)
        if name != "claim":
            cmd.add_argument("--amount", required=name == "payment")
            cmd.add_argument("--currency", required=name == "payment")
    return options


def summary(room):
    keys = ("bounty_id", "status", "attempt", "cost_usd", "mode")
    result = {key: room[key] for key in keys}
    result["not_before"] = room.get("not_before")
    result["checkpoint_version"] = room["checkpoint_version"]
    if room.get("execution"):
        result["execution_sha256"] = canonical_sha(room["execution"])
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    workspace = args.workspace.resolve()
    try:
        policies = read_policies(args.policies.resolve())
        if args.action == "run" and args.max_steps < 1:
            raise ValueError("--max-steps must be at least one")
        runtime = load_runtime(args.policies, args.worker)
        read_or_control = args.action == "chat" and args.message.strip().lower().split(" ")[0] in {
            "/status", "/workers", "/jobs", "/queue", "/progress", "/history", "/policy",
            "/logs", "/doctor", "/diagnose", "/pause", "/stop", "/context"}
        if (not read_or_control and args.action in {"discover", "tick", "run", "chat", "cycle"}
                and policies[2]["mode"] == "live" and runtime.name == "fixture"):
            raise ValueError("live mode requires an explicitly configured worker command")
        with workspace_lock(workspace) as lock_fd:
            store = Store(workspace / "control/database/control.sqlite")
            try:
                engine = Engine(workspace, store, Dispatcher(runtime, policies[0]["worker_timeout_seconds"],
                                                            lock_fd), policies)
                engine.worker.attach(store, workspace)
                data = {k: str(v) for k, v in vars(args).items() if k not in
                        {"worker", "workspace", "source_id", "request_id"}}
                if args.action == "chat" or args.request_id:
                    output = Core(engine).request(args.source_id, args.request_id, data, lambda: perform(engine, args))
                else:
                    output = perform(engine, args)
            finally:
                store.close()
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error, StaleResult) as exc:
        print(f"control: {exc}", file=sys.stderr)
        return 2


def perform(engine, args):
    if args.action in {"chat", "cycle"}:
        from control.chat import Session
        session = Session(engine)
        if args.action == "cycle":
            if args.source_id.startswith("telegram-"):
                session.core.watch_cycle(args.source_id)
            return session.cycle()
        return session.handle(args.message, args.enqueue)

    if args.action == "add":
        return summary(engine.add(json.loads(args.opportunity.read_text()), engine.import_controls()))
    if args.action == "status":
        return (summary(engine.store.get(args.bounty_id)) if args.bounty_id else
                [summary(room) for room in engine.store.all()])
    if args.action == "discover":
        return [summary(room) for room in engine.discover()]
    if args.action == "tick":
        room = engine.tick(args.bounty_id)
        return summary(room) if room else {"status": "IDLE"}
    if args.action == "run":
        transitions = []
        for _ in range(args.max_steps):
            room = engine.tick()
            if room is None:
                break
            transitions.append(summary(room))
        return transitions
    room = engine.store.get(args.bounty_id)
    if args.action == "repair-files":
        return summary(engine.sync(room))
    if args.action == "authorize":
        approval = getattr(args, "approval_id", None)
        if args.source_id.startswith("telegram-") and not approval:
            raise ValueError("Lampirkan ap-ID dari /progress untuk keputusan ini")
        return summary(engine.authorize(room, args.sha256, approval))
    if args.action == "result":
        return summary(engine.record_result(room, args.outcome, args.source, args.amount, args.currency))
    if args.action in {"claim", "payment"}:
        return summary(outcomes.followup(engine, room, args.action, args.source,
                                         getattr(args, "amount", None), getattr(args, "currency", None)))
    return summary(engine.resume(room))


if __name__ == "__main__":
    raise SystemExit(main())
