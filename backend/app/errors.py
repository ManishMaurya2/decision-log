"""
Centralised error handlers.

Every unhandled exception is caught here, logged with a full traceback,
and returned as JSON. Clients always receive parseable responses.

Observability principle: loud in logs, informative (not leaky) over the wire.
"""
import logging
from flask import Flask, jsonify

logger = logging.getLogger(__name__)


def register_error_handlers(app: Flask) -> None:

    @app.errorhandler(400)
    def bad_request(exc):
        return jsonify({"error": str(exc.description)}), 400

    @app.errorhandler(404)
    def not_found(exc):
        return jsonify({"error": str(exc.description)}), 404

    @app.errorhandler(405)
    def method_not_allowed(exc):
        return jsonify({"error": "Method not allowed."}), 405

    @app.errorhandler(409)
    def conflict(exc):
        return jsonify({"error": str(exc.description)}), 409

    @app.errorhandler(500)
    def internal_error(exc):
        logger.exception("Unhandled server error: %s", exc)
        return jsonify({"error": "An internal server error occurred."}), 500

    @app.errorhandler(Exception)
    def unhandled_exception(exc):
        logger.exception("Unhandled exception: %s", exc)
        return jsonify({"error": "An unexpected error occurred."}), 500
