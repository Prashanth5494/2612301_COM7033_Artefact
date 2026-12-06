# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""The case status workflow, written down in one place.

The scenario describes "inconsistent case management". Keeping every allowed
status change in one table means all staff follow the same process, and the
server refuses any change that is not in the table, whatever the browser sends
(threat T-06, parameter tampering).
"""

CATEGORIES = ("Academic", "Financial", "Wellbeing", "Disability", "Accommodation", "Other")
STATUSES = ("New", "In Progress", "Awaiting Student", "Closed")

TRANSITIONS: dict[str, tuple[str, ...]] = {
    "New": ("In Progress", "Closed"),
    "In Progress": ("Awaiting Student", "Closed"),
    "Awaiting Student": ("In Progress", "Closed"),
    "Closed": ("In Progress",),  # reopen; the service blocks this once archived
}


class InvalidTransition(Exception):
    """The requested status change is not allowed by the workflow."""


def allowed_next(status: str) -> tuple[str, ...]:
    return TRANSITIONS.get(status, ())


def can_transition(current: str, new: str) -> bool:
    return new in TRANSITIONS.get(current, ())


def check_transition(current: str, new: str) -> None:
    if not can_transition(current, new):
        raise InvalidTransition(f"A case cannot move from {current} to {new}.")
