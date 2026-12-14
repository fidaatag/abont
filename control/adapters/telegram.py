"""A one-poll Telegram interface for explicit human checkpoint commands."""

import argparse
import fcntl
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

from control.adapters.notifications import flush, queue_reply, render
from control.orchestrator.recovery_manager import atomic_file

COMMANDS = {"status": {0, 1}, "authorize": {2, 3}, "resume": {1}}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
HASH = re.compile(r"[a-f0-9]{64}\Z")


def requested_command(message, owner, chat_enabled=False):
    if not isinstance(message, dict) or type(owner) is not int or owner <= 0:
        return None
    chat = message.get("chat", {})
    sender = message.get("from", {})
    if (not isinstance(chat, dict) or not isinstance(sender, dict) or sender.get("is_bot")
            or type(sender.get("id")) is not int or type(chat.get("id")) is not int
            or "forward_origin" in message or "forward_date" in message or "via_bot" in message):
        return None
    if chat.get("type") != "private" or chat.get("id") != owner or sender.get("id") != owner:
        return None
    text = message.get("text")
    if chat_enabled and isinstance(text, str) and text.strip() and not text.startswith("/authorize "):
        return ["chat", "--enqueue", "--", text]
    if not isinstance(text, str) or not text.startswith("/"):
        return None
    parts = text[1:].split()
    if not parts:
        return []
    command, *args = parts
    command = command.split("@", 1)[0]
    if command not in COMMANDS or len(args) not in COMMANDS[command]:
        return []
    if args and (len(args[0]) > 80 or not SLUG.fullmatch(args[0])):
        return []
    if command == "authorize" and not HASH.fullmatch(args[1]):
        return []
    if command == "authorize" and len(args) == 3 and not re.fullmatch(r"ap-[a-f0-9]{32}", args[2]):
        return []
    return [command, *args]


def call_api(token, method, payload):
    request = Request(f"https://api.telegram.org/bot{token}/{method}",
                      data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=25) as response:
            body = json.load(response)
        if not body.get("ok"):
            raise ValueError("Telegram API rejected the request")
        return body["result"]
    except (OSError, ValueError, KeyError):
        raise ValueError("Telegram API request failed") from None


def poll(token, owner, workspace, policies, cursor_file, chat_enabled=False, worker=None):
    offset = int(cursor_file.read_text()) if cursor_file.exists() else 0
    updates = call_api(token, "getUpdates", {"offset": offset, "timeout": 15, "allowed_updates": ["message"]})
    cli = [sys.executable, "-m", "control.cli", "--workspace", str(workspace), "--policies", str(policies)]
    if worker:
        cli.extend(["--worker", worker])
    for update in sorted(updates, key=lambda item: item["update_id"]):
        if update["update_id"] < offset:
            continue
        preview = None
        command = requested_command(update.get("message"), owner, chat_enabled)
        if command:
            if command[0] == "status" and len(command) == 2:
                command = ["chat", "--enqueue", "--", "/progress " + command[1]]
            identity = ["--source-id", f"telegram-{owner}", "--request-id", str(update["update_id"])]
            result = subprocess.run([*cli, *identity, *command], text=True, capture_output=True, check=False, timeout=300 if chat_enabled else 20)
            if result.returncode and "workspace busy" in result.stderr:
                return
            if result.returncode:
                reply = "Perintah ditolak atau belum selesai. Cek /status dan /progress ID untuk versi serta ap-ID terbaru."
            else:
                data = json.loads(result.stdout)
                reply = render(data)
                if isinstance(data, dict) and data.get("approval"):
                    preview = data
        elif command == []:
            reply = "/status [BOUNTY_ID]\n/resume BOUNTY_ID\n/authorize BOUNTY_ID SHA256 ap-ID"
        else:
            reply = None
        if reply:
            queue_reply(workspace, owner, update["update_id"], reply, preview)
        offset = update["update_id"] + 1
        atomic_file(cursor_file, str(offset))
    flush(call_api, token, owner, workspace, policies)


def main():
    parser = argparse.ArgumentParser(description="Poll the configured private Telegram bot once")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--policies", type=Path, default=Path(__file__).resolve().parents[1] / "policies")
    parser.add_argument("--chat", action="store_true", help="Enable owner-only ABONT chat and queue")
    parser.add_argument("--worker", help="Trusted worker command used for discovery")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--flush", action="store_true", help="Deliver pending replies without running jobs")
    mode.add_argument("--cycle", action="store_true", help="Advance one queued step and notify owner")
    args = parser.parse_args()
    try:
        token = os.environ["ABONT_TELEGRAM_TOKEN"]
        owner = int(os.environ["ABONT_TELEGRAM_CHAT_ID"])
        if owner <= 0 or not re.fullmatch(r"[0-9]+:[a-zA-Z0-9_-]+", token):
            raise ValueError("invalid private chat ID or bot token")
        state = args.workspace.resolve() / "control/database"
        state.mkdir(parents=True, exist_ok=True)
        if args.flush:
            flush(call_api, token, owner, args.workspace.resolve(), args.policies.resolve())
            return 0
        if args.cycle:
            cli = [sys.executable, "-m", "control.cli", "--workspace", str(args.workspace),
                   "--policies", str(args.policies)]
            if args.worker:
                cli.extend(["--worker", args.worker])
            result = subprocess.run([*cli, "--source-id", f"telegram-{owner}", "cycle"], capture_output=True, text=True)
            if result.returncode:
                if "workspace busy" in result.stderr:
                    return 0
                raise ValueError("cycle failed")
            report = json.loads(result.stdout)
            if "choices" in report:
                queue_reply(args.workspace.resolve(), owner, report["snapshot_id"], render(report))
            flush(call_api, token, owner, args.workspace.resolve(), args.policies.resolve())
            return 0
        with (state / "telegram.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            poll(token, owner, args.workspace.resolve(), args.policies.resolve(), state / "telegram.offset", args.chat, args.worker)
    except (OSError, ValueError, KeyError, sqlite3.Error, subprocess.TimeoutExpired):
        print("telegram adapter: check connection, setup or active poller", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
