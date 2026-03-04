"""
Request validation — pure Python stdlib, zero external dependencies.

Each function returns a dict of field -> [errors].
Empty dict = valid input.
"""
from __future__ import annotations
from app.models import VALID_STATUSES


def _err(field: str, msg: str, acc: dict) -> dict:
    acc.setdefault(field, []).append(msg)
    return acc


def validate_create(data: dict) -> dict[str, list[str]]:
    errors: dict[str, list[str]] = {}
    for field in ("title", "context", "decision", "consequences"):
        value = data.get(field)
        if not value or not str(value).strip():
            _err(field, "Required and may not be blank.", errors)
        elif field == "title" and len(str(value)) > 200:
            _err(field, "Must be 200 characters or fewer.", errors)
    return errors


def validate_status_update(data: dict) -> dict[str, list[str]]:
    errors: dict[str, list[str]] = {}
    status = data.get("status")
    if not status:
        _err("status", "Required.", errors)
    elif status not in VALID_STATUSES:
        _err("status", f"Must be one of: {', '.join(sorted(VALID_STATUSES))}.", errors)
    return errors
