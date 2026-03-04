"""
Database access layer (sqlite3 stdlib only).

All SQL lives here. Routes never write SQL strings — they call functions.
This boundary means the storage backend can be swapped (e.g. to PostgreSQL
via psycopg2) by touching only this file.

Note on in-memory SQLite for tests:
  SQLite's :memory: DB is per-connection. If we create a new connection each
  request (the normal Flask-g pattern), each request gets an empty DB.
  We solve this by allowing a "fixed" connection to be injected via
  app.config["DB_CONNECTION"], which tests set to a single shared connection.
  Production leaves this unset and gets the normal per-request behaviour.
"""
import sqlite3
from datetime import datetime, timezone
from typing import Optional

from flask import g, current_app


# ── Connection management ─────────────────────────────────────────────────────

def get_db() -> sqlite3.Connection:
    """
    Return the DB connection for this request.

    - In tests: returns the fixed connection from app config (so the in-memory
      DB persists across requests within a test).
    - In production: creates a per-request connection stored on Flask `g`,
      closed automatically at teardown.
    """
    # Allow tests to inject a fixed connection.
    fixed = current_app.config.get("DB_CONNECTION")
    if fixed is not None:
        return fixed

    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def close_db(exc=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


_SCHEMA = """
    CREATE TABLE IF NOT EXISTS users (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        email    TEXT    UNIQUE NOT NULL,
        name     TEXT    NOT NULL,
        password TEXT    NOT NULL,
        role     TEXT    NOT NULL DEFAULT 'engineer'
                 CHECK(role IN ('admin', 'engineer', 'trainee')),
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS decisions (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        title        TEXT    NOT NULL,
        context      TEXT    NOT NULL,
        decision     TEXT    NOT NULL,
        consequences TEXT    NOT NULL,
        status       TEXT    NOT NULL DEFAULT 'proposed'
                     CHECK(status IN ('proposed','accepted','rejected','deprecated')),
        created_by   INTEGER NOT NULL,
        created_at   TEXT    NOT NULL,
        updated_at   TEXT    NOT NULL,
        FOREIGN KEY (created_by) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS audit_log (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL,
        action      TEXT    NOT NULL,
        resource    TEXT    NOT NULL,
        resource_id INTEGER,
        details     TEXT,
        created_at  TEXT    NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
"""


def init_db(app) -> None:
    """Create tables (idempotent). Called once at startup."""
    with app.app_context():
        db = get_db()
        db.executescript(_SCHEMA)
        db.commit()


def init_db_connection(conn: sqlite3.Connection) -> None:
    """Initialise schema on an existing connection (used by tests)."""
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    conn.commit()


# ── CRUD helpers ──────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def insert_decision(title: str, context: str, decision: str, consequences: str, created_by: int) -> dict:
    db = get_db()
    now = _now()
    cursor = db.execute(
        """
        INSERT INTO decisions (title, context, decision, consequences, status, created_by, created_at, updated_at)
        VALUES (?, ?, ?, ?, 'proposed', ?, ?, ?)
        """,
        (title, context, decision, consequences, created_by, now, now),
    )
    db.commit()
    return get_decision_by_id(cursor.lastrowid)


def get_all_decisions(status_filter: Optional[str] = None) -> list[dict]:
    db = get_db()
    if status_filter:
        rows = db.execute(
            "SELECT * FROM decisions WHERE status = ? ORDER BY created_at DESC",
            (status_filter,),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM decisions ORDER BY created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_decision_by_id(decision_id: int) -> Optional[dict]:
    db = get_db()
    row = db.execute(
        "SELECT * FROM decisions WHERE id = ?", (decision_id,)
    ).fetchone()
    return dict(row) if row else None


def update_decision_status(decision_id: int, new_status: str) -> Optional[dict]:
    db = get_db()
    now = _now()
    db.execute(
        "UPDATE decisions SET status = ?, updated_at = ? WHERE id = ?",
        (new_status, now, decision_id),
    )
    db.commit()
    return get_decision_by_id(decision_id)


def delete_decision(decision_id: int) -> bool:
    db = get_db()
    cursor = db.execute("DELETE FROM decisions WHERE id = ?", (decision_id,))
    db.commit()
    return cursor.rowcount > 0
