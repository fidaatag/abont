"""Legal changes to durable room state."""

TRANSITIONS = {
    "DISCOVERED": {"RESEARCHING", "REJECTED"},
    "RESEARCHING": {"PLANNED", "REJECTED"},
    "PLANNED": {"EXECUTING"},
    "EXECUTING": {"REVIEWING"},
    "REVIEWING": {"REVISION_REQUIRED", "APPROVED"},
    "REVISION_REQUIRED": {"EXECUTING"},
    "APPROVED": {"SUBMITTING", "REVISION_REQUIRED", "WAITING_HUMAN"},
    "SUBMITTING": {"APPROVED", "RECONCILING", "WAITING_HUMAN", "REVISION_REQUIRED"},
    "RECONCILING": {"SUBMITTED", "WAITING_HUMAN", "FAILED"},
    "SUBMITTED": {"AWAITING_RESULT"},
    "AWAITING_RESULT": {"COMPLETED"},
    "BLOCKED": set(),
    "WAITING_HUMAN": set(),
    "REJECTED": set(),
    "FAILED": set(),
    "EXPIRED": set(),
    "COMPLETED": set(),
}

AUTOMATIC = frozenset({
    "DISCOVERED", "RESEARCHING", "PLANNED", "EXECUTING", "REVIEWING",
    "REVISION_REQUIRED", "APPROVED", "SUBMITTING", "RECONCILING", "SUBMITTED",
})
BEFORE_SEND = AUTOMATIC - {"RECONCILING", "SUBMITTED"}


def check_transition(current, target, resume_to=None):
    if current == target or target in TRANSITIONS[current]:
        return
    if current in BEFORE_SEND and target in {"BLOCKED", "EXPIRED", "FAILED"}:
        return
    if current in {"BLOCKED", "WAITING_HUMAN"} and target == resume_to and target in AUTOMATIC:
        return
    raise ValueError(f"illegal state transition: {current} -> {target}")
