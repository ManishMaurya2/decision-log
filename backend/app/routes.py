"""
Route handlers — intentionally thin.

Each handler:
  1. Parses input
  2. Validates (schema)
  3. Loads existing record if needed
  4. Applies domain logic (model)
  5. Persists (db)
  6. Returns JSON

Business rules live in models.py and schemas.py, never here.
"""
import logging
from flask import Blueprint, jsonify, request, current_app

from .db import (
    insert_decision, get_all_decisions, get_decision_by_id,
    update_decision_status, delete_decision,
)
from .models import validate_transition, enrich, VALID_STATUSES
from .schemas import validate_create, validate_status_update
from .auth import require_auth, require_role, log_audit

decisions_bp = Blueprint("decisions", __name__, url_prefix="/api/decisions")
logger = logging.getLogger(__name__)


def _get_or_404(decision_id: int):
    record = get_decision_by_id(decision_id)
    if record is None:
        from flask import abort
        abort(404, description=f"Decision {decision_id} not found.")
    return record


@decisions_bp.route("", methods=["GET"])
@require_auth
def list_decisions():
    # All authenticated users can view all decisions
    status_filter = request.args.get("status")
    if status_filter and status_filter not in VALID_STATUSES:
        return jsonify({"error": f"Unknown status filter: '{status_filter}'."}), 400
    records = get_all_decisions(status_filter)
    
    enriched = [enrich(r) for r in records]
    current_app.logger.info("list_decisions count=%d user=%s role=%s", len(enriched), request.user["email"], request.user["role"])
    return jsonify(enriched)


@decisions_bp.route("", methods=["POST"])
@require_auth
@require_role("admin", "engineer")
def create_decision():
    # Admins and engineers can create
    body = request.get_json(silent=True) or {}
    errors = validate_create(body)
    if errors:
        return jsonify({"error": "Validation failed.", "details": errors}), 422

    record = insert_decision(
        title=body["title"].strip(),
        context=body["context"].strip(),
        decision=body["decision"].strip(),
        consequences=body["consequences"].strip(),
        created_by=request.user["id"],
    )
    log_audit("CREATE", "decision", record["id"], f"Title: {record['title']}")
    current_app.logger.info("create_decision id=%d title=%r user=%s", record["id"], record["title"], request.user["email"])
    return jsonify(enrich(record)), 201


@decisions_bp.route("/<int:decision_id>", methods=["GET"])
@require_auth
def get_decision(decision_id: int):
    decision = _get_or_404(decision_id)
    # All authenticated users can view all decisions
    return jsonify(enrich(decision))


@decisions_bp.route("/<int:decision_id>", methods=["DELETE"])
@require_auth
@require_role("admin")
def delete_decision_route(decision_id: int):
    # Only admins can delete
    record = _get_or_404(decision_id)
    if record["status"] != "proposed":
        return jsonify({
            "error": "Only proposed decisions can be deleted. "
                     "Accepted or rejected decisions are permanent records."
        }), 409

    delete_decision(decision_id)
    log_audit("DELETE", "decision", decision_id, f"Title: {record['title']}")
    current_app.logger.info("delete_decision id=%d user=%s", decision_id, request.user["email"])
    return "", 204


@decisions_bp.route("/<int:decision_id>/status", methods=["PATCH"])
@require_auth
@require_role("admin")
def update_status(decision_id: int):
    # Only admins can change status
    body = request.get_json(silent=True) or {}
    errors = validate_status_update(body)
    if errors:
        return jsonify({"error": "Validation failed.", "details": errors}), 422

    record = _get_or_404(decision_id)
    new_status = body["status"]

    try:
        validate_transition(record["status"], new_status)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 409

    updated = update_decision_status(decision_id, new_status)
    log_audit("UPDATE_STATUS", "decision", decision_id, f"{record['status']} -> {new_status}")
    current_app.logger.info("update_status id=%d -> %s user=%s", decision_id, new_status, request.user["email"])
    return jsonify(enrich(updated))
