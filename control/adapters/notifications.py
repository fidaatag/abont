"""Bounded Telegram summaries and durable delivery on the owner's host."""
import fcntl
import json
from contextlib import closing

from control.core import Core
from control.database.store import Store
from control.orchestrator.dispatcher import workspace_lock
from control.orchestrator.engine import Engine, read_policies


def label(value):
    return " ".join(str(value).split())[:100]


def describe(job):
    key = job["bounty_id"]
    lines = [f"{key} · v{job['attempt']} · {job['status']} · {job['mode']}"]
    for name, field in (("Judul", "title"), ("Review", "review"), ("Menunggu", "waiting"),
                        ("Preview lokal", "preview")):
        if job.get(field):
            lines.append(name + " " + label(job[field]))
    if job.get("monitor_blocked"):
        lines.append("Pemantauan tertahan. Periksa sumber hasil dan /resume ID.")
    if job.get("result"):
        lines.append("Hasil " + job["result"]["outcome"])
    if job.get("receipt"):
        lines.append("Receipt " + label(job["receipt"]["receipt_id"]))
    if job.get("approval"):
        approval = job["approval"]
        lines.append("Berlaku hingga " + approval["expires"])
        if job.get("account_id"):
            lines.append("Akun " + label(job["account_id"]))
        if job.get("channel"):
            lines.append("Tujuan " + label(job["channel"]))
        if job.get("package"):
            lines.append("Paket " + job["package"]["package_sha256"])
        command = {"preview": f"/submit {key} v{job['attempt']}",
                   "authorize": f"/authorize {key} {job.get('execution_sha256')}"}
        lines.append(command.get(job["waiting"], "/approve " + key) + " " + approval["id"])
    elif job.get("waiting") == "post":
        lines.append("/post " + key + " URL")
    for role, model in job.get("models", {}).items():
        reported = (model["reported"] or {}).get("model") or "?"
        lines.append(f"{role} · {model['requested']} → {reported} · {model['identity']}")
    return "\n".join(lines)


def render(data):
    """Expose operator fields only. No raw stderr, prompts or evidence."""
    if isinstance(data, list):
        if not data:
            return "Belum ada data."
        if isinstance(data[0], str):
            return " ".join(data)
        if "bounty_id" in data[0]:
            return "\n\n".join(describe(job) for job in data)
        return "\n".join(f"{row['at']} · {row['status']}" for row in data[-20:])
    if "bounty_id" in data:
        return describe(data)
    if "choices" in data:
        lines = [data["snapshot_id"]]
        for alias, item in data["choices"].items():
            lines.append(f"{alias.upper()} · {item['bounty_id']} · {label(item['title'])} · USD {item['reward_usd']}")
        return "\n".join(lines) if data["choices"] else "Tidak ada kandidat yang sesuai."
    if "jobs" in data:
        flags = data["control"]
        lines = [f"Worker aktif {len(data['workers'])} · pause {flags['paused']} · "
                 f"stop {flags['stopped']} · pause submit {flags['submit_paused']}"]
        if "mode" in data:
            lines.append(f"Mode {data['mode']} · {data['submission']['mode']} · "
                         f"maks USD {data['budget']['max_cost_usd']} · revisi {data['budget']['max_revisions']}")
        if data.get("schedule"):
            schedule = data["schedule"]
            lines.append(f"Jadwal {schedule['action']} · aktif {data.get('schedule_active')} · akhir {schedule['end']}")
            lines.append(f"Berikut {schedule['next']} · batas harian WIB {schedule.get('daily_limit')}")
        if data.get("usage"):
            usage = data["usage"]
            lines.append(f"Slot hari ini {usage['daily_used']} · reset {usage['reset']} · "
                         f"periode {usage['period_used']} · receipt periode {usage['verified']}")
        if data.get("report"):
            lines.append(json.dumps(data["report"], ensure_ascii=False))
        for w in data["workers"]:
            lines.append(f"{w['bounty'] or '-'} · {w['role']} · {w['action']} · {w['heartbeat']}")
        for j in data["jobs"]:
            lines.append(f"{j['bounty_id']} · v{j['attempt']} · {j['status']} · {j.get('waiting') or '-'}")
        lines.append("/progress ID untuk detail")
        return "\n".join(lines)
    if "assignments" in data:
        return "\n".join(f"{a['bounty'] or '-'} · {a['role']} · {a['action']} · {a['state']}"
                         for a in data["assignments"]) or "Belum ada penugasan."
    if "profiles" in data:
        return json.dumps({k: data[k] for k in ("profiles", "sqlite", "provider_verified", "disk_free_bytes")})
    return json.dumps({k: data[k] for k in ("mode", "selected", "status", "sqlite", "worker_executable",
                                           "provider_verified", "disk_free_bytes") if k in data})


def database(workspace):
    return Store(workspace / "control/database/control.sqlite")


def queue_reply(workspace, owner, update_id, text, room=None):
    with workspace_lock(workspace), closing(database(workspace)) as store, store.db:
        store.enqueue(f"telegram-{owner}", f"reply-{update_id}", room=room, reply=text)


def flush(api, token, owner, workspace, policies):
    """A send failure leaves the row intact. Never advance the workflow here."""
    recipient = f"telegram-{owner}"
    workspace.mkdir(parents=True, exist_ok=True)
    with (workspace / ".notification.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        with workspace_lock(workspace):
            store = database(workspace)
        with closing(store):
            rows = store.db.execute("SELECT * FROM notifications WHERE recipient=? ORDER BY rowid LIMIT 20",
                                    (recipient,)).fetchall()
            for row in rows:
                text = row["reply"]
                if row["bounty"]:
                    text = None
                    with workspace_lock(workspace):
                        room = store.get(row["bounty"])
                        if (room["checkpoint_version"] == row["version"] or
                                (room["status"] == "AWAITING_RESULT" and row["token_id"].startswith("job-"))):
                            core = Core(Engine(workspace, store, None, read_policies(policies)))
                            text = describe(core.context(room))
                if text:
                    if len(text) > 3500:
                        text = text[:3400] + "\nRingkasan dipotong. Gunakan /progress ID atau CLI."
                    api(token, "sendMessage", {"chat_id": owner, "text": text,
                                               "link_preview_options": {"is_disabled": True}})
                with store.db:
                    store.db.execute("DELETE FROM notifications WHERE recipient=? AND token_id=?",
                                     (recipient, row["token_id"]))
