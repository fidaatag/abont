"""Read-only result monitoring and sourced operator records. Never initiate a payment."""
import re
from datetime import timedelta
from decimal import Decimal

from . import evidence
from .dispatcher import StaleResult
from .operations import WIB
from .scheduler import parse_time


def money(amount, currency):
    if amount is None and currency is None:
        return {}
    if (not isinstance(amount, str) or not re.fullmatch(r"\d{1,12}(?:\.\d{1,12})?", amount)
            or Decimal(amount) <= 0 or not isinstance(currency, str)
            or not re.fullmatch(r"[A-Z][A-Z0-9]{1,11}", currency)):
        raise ValueError("Provide a positive decimal amount and uppercase currency code")
    return {"amount": amount, "currency": currency}


def followup(engine, room, kind, source, amount=None, currency=None):
    if (room["status"] != "COMPLETED" or room["result"]["outcome"] != "WON"
            or not source.strip() or kind not in {"claim", "payment"} or room.get(kind)):
        raise ValueError("A sourced, new record requires a confirmed win")
    value = money(amount, currency)
    if kind == "payment" and not value:
        raise ValueError("Payment evidence requires amount and currency")
    data = dict(value, source=source, recorded_at=engine.clock().isoformat())
    return engine.save(room, "COMPLETED", f"Operator recorded {kind} evidence", **{kind: data})


def monitor(engine):
    minutes = engine.budget.get("result_check_minutes", 0)
    flags = engine.store.flags()
    if not minutes or engine.store.workers() or flags["stopped"] or flags["paused"]:
        return None
    now = engine.clock()
    due = [r for r in engine.store.all() if r["status"] == "AWAITING_RESULT"
           and r["mode"] == engine.submission["mode"] and not r.get("monitor_blocked")
           and (not r.get("result_due") or parse_time(r["result_due"]) <= now)]
    if not due:
        return None
    room = min(due, key=lambda r: (r.get("result_due", ""), r["bounty_id"]))
    key = room["bounty_id"]
    # Reserve the next check before releasing the workspace lock, even across a crash.
    room = engine.save(room, "AWAITING_RESULT", "Result lookup reserved",
                       result_due=(now + timedelta(minutes=minutes)).isoformat())
    try:
        if room["cost_usd"] > engine.budget["max_cost_usd"]:
            raise ValueError("Budget exceeded")
        receipt = room["receipt"]
        account = engine.submission.get("account_id") if room["mode"] == "live" else "offline"
        evidence.require(receipt, bounty_id=key, mode=room["mode"], account_id=account,
                         intent_id=room["intent"]["intent_id"])
        runtime = getattr(engine.worker, "runtime", None)
        if runtime and runtime.fingerprint != room.get("runtime_sha"):
            raise ValueError("Restore runtime for result lookup")
        data = engine.call(room, "results", "lookup", "outcome")
        evidence.require(data, receipt_id=receipt["receipt_id"], account_id=account,
                         mode=room["mode"], intent_id=receipt["intent_id"])
        if data["outcome"] != "PENDING":
            return engine.record_result(room, data["outcome"], data["source"],
                                        data.get("amount"), data.get("currency"))
        return engine.save(room, "AWAITING_RESULT", "Announcement pending", result_errors=0)
    except StaleResult:
        return None
    except (ValueError, OSError):
        failures = room.get("result_errors", 0) + 1
        return engine.save(room, "AWAITING_RESULT", "Result lookup failed, check provider and receipt",
                           result_errors=failures, monitor_blocked=(
                               failures >= engine.budget["max_attempts_per_stage"]
                               or room["cost_usd"] > engine.budget["max_cost_usd"]))


def report(rooms, now, today):
    day = now.astimezone(WIB).date()
    groups = {}
    for room in rooms:
        row = groups.setdefault(room["mode"], dict(receipts=0, awaiting=0, won=0, lost=0, cancelled=0,
                                                   claims=0, payments=0, awarded={}, received={}))
        if room["status"] == "AWAITING_RESULT":
            row["awaiting"] += 1
        for key in ("receipt", "result", "claim", "payment"):
            item = room.get(key)
            if not item:
                continue
            stamp = room.get("receipt_at", item.get("verified_at")) if key == "receipt" else item["recorded_at"]
            if today and parse_time(stamp).astimezone(WIB).date() != day:
                continue
            row[item["outcome"].lower() if key == "result" else key + "s"] += 1
            if key in {"payment", "result"} and item.get("currency"):
                totals = row["received" if key == "payment" else "awarded"]
                code = item["currency"]
                totals[code] = str(Decimal(totals.get(code, "0")) + Decimal(item["amount"]))
    return dict(timezone="Asia/Jakarta", day=str(day) if today else None, modes=groups)
