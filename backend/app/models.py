"""
Decision domain model.

Pure Python — no DB, no Flask. Encapsulates:
  • The valid status values (single source of truth)
  • The allowed transition graph
  • The transition-validation logic

Keeping domain logic here (not in routes or db.py) means:
  - Rules are tested without spinning up a server
  - Routes can't accidentally bypass them
  - Adding a CLI / worker / background job uses the same rules automatically

Status lifecycle:
  proposed ──► accepted ──► deprecated
      │
      └──────► rejected  (terminal)
                          deprecated (terminal)
"""
from __future__ import annotations

VALID_STATUSES = {"proposed", "accepted", "rejected", "deprecated"}

# Explicit transition graph. Read: "from X you may go to Y".
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "proposed":   {"accepted", "rejected"},
    "accepted":   {"deprecated"},
    "rejected":   set(),   # terminal
    "deprecated": set(),   # terminal
}


def validate_transition(current_status: str, new_status: str) -> None:
    """
    Raise ValueError if the transition is illegal.

    By raising ValueError (not an HTTP exception) this stays framework-
    agnostic and is easy to test without a Flask context.
    """
    if new_status not in VALID_STATUSES:
        raise ValueError(f"'{new_status}' is not a valid status.")

    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        terminal_msg = " (terminal state)" if not allowed else ""
        raise ValueError(
            f"Cannot transition from '{current_status}' to '{new_status}'{terminal_msg}. "
            f"Allowed: {sorted(allowed) or 'none'}."
        )


def allowed_next(current_status: str) -> list[str]:
    """Return the list of valid next statuses for display in the UI."""
    return sorted(ALLOWED_TRANSITIONS.get(current_status, set()))


def enrich(record: dict) -> dict:
    """Add computed fields to a raw DB row dict before sending to the client."""
    return {**record, "allowed_transitions": allowed_next(record["status"])}
