"""
Authentication & authorization module.

Handles user registration, login, JWT token generation, and role-based access control.
"""
import logging
from datetime import datetime, timezone, timedelta
import jwt
from functools import wraps
from flask import Blueprint, jsonify, request, current_app
from werkzeug.security import generate_password_hash, check_password_hash

from .db import get_db

logger = logging.getLogger(__name__)
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

# ── User CRUD helpers ─────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_user(email: str, name: str, password: str, role: str = "user") -> dict:
    """Create a new user with hashed password."""
    db = get_db()
    hashed = generate_password_hash(password)
    now = _now()
    cursor = db.execute(
        "INSERT INTO users (email, name, password, role, created_at) VALUES (?, ?, ?, ?, ?)",
        (email, name, hashed, role, now),
    )
    db.commit()
    return get_user_by_id(cursor.lastrowid)


def get_user_by_email(email: str) -> dict | None:
    """Fetch user by email."""
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    """Fetch user by ID."""
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def verify_password(password: str, hashed: str) -> bool:
    """Check password against hash."""
    return check_password_hash(hashed, password)


def generate_token(user_id: int, email: str, role: str) -> str:
    """Generate JWT token with 7-day expiry."""
    payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(days=7),
    }
    return jwt.encode(
        payload,
        current_app.config.get("JWT_SECRET", "dev-secret-change-in-prod"),
        algorithm="HS256",
    )


def verify_token(token: str) -> dict | None:
    """Decode and verify JWT token."""
    try:
        return jwt.decode(
            token,
            current_app.config.get("JWT_SECRET", "dev-secret-change-in-prod"),
            algorithms=["HS256"],
        )
    except (jwt.InvalidTokenError, jwt.ExpiredSignatureError):
        return None


# ── Routes ────────────────────────────────────────────────────────────────────

@auth_bp.route("/register", methods=["POST"])
def register():
    """Register a new user."""
    body = request.get_json(silent=True) or {}
    
    # Validate input
    email = body.get("email", "").strip()
    name = body.get("name", "").strip()
    password = body.get("password", "").strip()
    role = body.get("role", "").strip()
    
    if not all([email, name, password, role]):
        return jsonify({"error": "email, name, password, and role are required"}), 422
    
    if role not in ("admin", "engineer", "trainee"):
        return jsonify({"error": "role must be one of: admin, engineer, trainee"}), 422
    
    if len(password) < 6:
        return jsonify({"error": "password must be at least 6 characters"}), 422
    
    # Check if user exists
    if get_user_by_email(email):
        return jsonify({"error": "Email already registered"}), 409
    
    try:
        user = create_user(email, name, password, role=role)
        token = generate_token(user["id"], user["email"], user["role"])
        logger.info("User registered: id=%d email=%s", user["id"], user["email"])
        return jsonify({
            "message": "User registered successfully",
            "token": token,
            "user": {"id": user["id"], "email": user["email"], "name": user["name"], "role": user["role"]}
        }), 201
    except Exception as e:
        logger.exception("Registration error: %s", e)
        return jsonify({"error": "Registration failed"}), 500


@auth_bp.route("/login", methods=["POST"])
def login():
    """Login user and return JWT token."""
    body = request.get_json(silent=True) or {}
    
    email = body.get("email", "").strip()
    password = body.get("password", "").strip()
    role = body.get("role", "").strip()
    
    if not email or not password:
        return jsonify({"error": "email and password are required"}), 422
    
    if not role or role not in ("admin", "engineer", "trainee"):
        return jsonify({"error": "role must be one of: admin, engineer, trainee"}), 422
    
    user = get_user_by_email(email)
    if not user or not verify_password(password, user["password"]):
        return jsonify({"error": "Invalid email or password"}), 401
    
    # Validate that the role matches the registered role
    if user["role"] != role:
        return jsonify({"error": "Invalid role for this account"}), 401
    
    token = generate_token(user["id"], user["email"], user["role"])
    logger.info("User login: id=%d email=%s role=%s", user["id"], user["email"], user["role"])
    return jsonify({
        "message": "Login successful",
        "token": token,
        "user": {"id": user["id"], "email": user["email"], "name": user["name"], "role": user["role"]}
    }), 200


# ── Middleware & decorators ───────────────────────────────────────────────────

def require_auth(f):
    """Decorator to require a valid JWT token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header"}), 401
        
        token = auth_header[7:]  # Strip "Bearer "
        payload = verify_token(token)
        if not payload:
            return jsonify({"error": "Invalid or expired token"}), 401
        
        # Attach user info to request
        request.user = {
            "id": payload.get("user_id"),
            "email": payload.get("email"),
            "role": payload.get("role"),
        }
        return f(*args, **kwargs)
    return decorated


def require_role(*allowed_roles):
    """Decorator to require a specific role."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not hasattr(request, "user") or request.user["role"] not in allowed_roles:
                return jsonify({"error": f"Forbidden. Requires role: {', '.join(allowed_roles)}"}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def log_audit(action: str, resource: str, resource_id=None, details=None):
    """Log an audit trail entry."""
    if not hasattr(request, "user"):
        return
    
    db = get_db()
    db.execute(
        "INSERT INTO audit_log (user_id, action, resource, resource_id, details, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (request.user["id"], action, resource, resource_id, details, _now()),
    )
    db.commit()
