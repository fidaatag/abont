"""Retry bounded local work and schedule receipt lookup separately."""

from datetime import timedelta


def retry_at(now, failures, budget):
    if failures >= budget["max_attempts_per_stage"]:
        return None
    return (now + timedelta(seconds=budget["retry_initial_seconds"] * 2 ** (failures - 1))).isoformat()


def reconciliation_at(now, budget):
    return (now + timedelta(seconds=budget["reconciliation_interval_seconds"])).isoformat()
