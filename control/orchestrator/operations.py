"""Single-workspace schedule and quota decisions from durable room checkpoints."""
import json
from datetime import datetime, timedelta, timezone

from .contracts import canonical_sha
from .scheduler import parse_time
from .state_machine import BEFORE_SEND

WIB = timezone(timedelta(hours=7))


def active(store):
    row = store.db.execute("SELECT data FROM chat WHERE id=1").fetchone()
    return json.loads(row[0]).get("schedule") if row else None


def config(engine):
    runtime = getattr(engine.worker, "runtime", None)
    return canonical_sha([engine.budget, engine.quality, engine.submission,
                          runtime.fingerprint if runtime else None])


def valid(engine, schedule):
    return (schedule and schedule.get("id") and schedule.get("config") == config(engine)
            and parse_time(schedule["start"]) <= engine.clock() < parse_time(schedule["end"]))


def scheduled(room):
    controls = room.get("controls", {})
    # Old scheduled work lacks a provable end time.
    text = controls.get("instruction") or ""
    return bool(controls.get("schedule_id") or
                (isinstance(text, str) and {"setiap", "tiap"}.intersection(text.split())))


def allowed(engine, room):
    if not scheduled(room):
        return True
    schedule = active(engine.store)
    return bool(valid(engine, schedule) and schedule["id"] == room["controls"].get("schedule_id"))


def usage(engine, schedule=None, queued=False):
    from .engine import permitted
    day = engine.clock().astimezone(WIB).date()
    daily = period = pending = reserved = 0
    receipts = set()
    for room in engine.store.all():
        if room["mode"] != engine.submission["mode"]:
            continue
        state = room["status"]
        controls = room.get("controls", {})
        member = schedule and schedule.get("id") and controls.get("schedule_id") == schedule["id"]
        uncertain = state == "RECONCILING" or (state == "WAITING_HUMAN" and room.get("resume_to") == "RECONCILING")
        stamp = room.get("send_reserved_at")
        if not stamp and room.get("intent"):
            stamp = next((e["at"] for e in engine.store.events(room["bounty_id"])
                          if e["status"] == "RECONCILING"), None)
        if uncertain or (stamp and parse_time(stamp).astimezone(WIB).date() == day):
            daily += 1
        elif (queued and state in BEFORE_SEND and permitted(room) and not controls.get("cancelled")
              and not controls.get("paused") and (not scheduled(room) or member)):
            daily += 1
            if member:
                reserved += 1
        if member:
            if stamp or uncertain:
                period += 1
            if uncertain:
                pending += 1
            if room.get("receipt"):
                receipts.add(room["receipt"]["receipt_id"])
    return dict(daily_used=daily, period_used=period, pending=pending, verified=len(receipts),
                queued=reserved, reset=datetime.combine(day + timedelta(days=1), datetime.min.time(), WIB).isoformat())


def full(schedule, counts):
    limit = schedule.get("period_limit")
    target = schedule.get("target")
    return ((limit is not None and counts["period_used"] + counts["queued"] >= limit)
            or (target is not None and counts["verified"] + counts["pending"] + counts["queued"] >= target))


def finish_reason(engine, schedule):
    if not schedule.get("id"):
        return "legacy"
    if engine.clock() >= parse_time(schedule["end"]):
        return "expired"
    if valid(engine, schedule) and schedule["action"] == "work":
        counts = usage(engine, schedule)
        if schedule.get("target") is not None and counts["verified"] >= schedule["target"]:
            return "target"
        if schedule.get("period_limit") is not None and counts["period_used"] >= schedule["period_limit"]:
            return "period_limit"
    return None


def check_send(engine, room):
    if not allowed(engine, room):
        return engine.save(room, "BLOCKED", "Schedule expired, stopped or changed", resume_to="SUBMITTING")
    schedule = active(engine.store)
    limits = [room.get("controls", {}).get("daily_limit")]
    if schedule and schedule["action"] == "work" and engine.clock() < parse_time(schedule["end"]):
        limits.append(schedule.get("daily_limit"))
    counts = usage(engine, schedule)
    if scheduled(room) and full(schedule, counts):
        return engine.save(room, "BLOCKED", "Schedule period allowance exhausted", resume_to="SUBMITTING")
    if any(n is not None and counts["daily_used"] >= n for n in limits):
        return engine.save(room, "SUBMITTING", "Daily submission quota reached", not_before=counts["reset"])
