"""Select one eligible job without running concurrent workers."""

from datetime import datetime, timedelta

from .state_machine import AUTOMATIC, BEFORE_SEND


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def select(rooms, now, budget):
    eligible = [
        room for room in rooms if room["status"] in AUTOMATIC and (
            room.get("not_before") is None or parse_time(room["not_before"]) <= now
            or (room["status"] in BEFORE_SEND and not within_deadline(room, now, budget))
        )
    ]
    return min(eligible, key=lambda room: (
        room["status"] not in {"RECONCILING", "SUBMITTED"},
        parse_time(room["opportunity"]["deadline_at"]), room["bounty_id"],
    ), default=None)


def within_deadline(room, now, budget):
    cutoff = parse_time(room["opportunity"]["deadline_at"]) - timedelta(
        minutes=budget["deadline_buffer_minutes"])
    return now < cutoff
