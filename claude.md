# claude.md — AI Agent Guidance for Decision Log

## Project Purpose
Decision Log is a small web app for recording Architecture Decision Records (ADRs).
It uses Flask + SQLite (backend) and React (frontend, single HTML file).

## Absolute Constraints

### Never bypass domain rules
- Status transitions are validated in `app/models.py::validate_transition`.
- Do NOT add transition logic in routes, helpers, or any other layer.
- If you need to add or change valid transitions, edit `ALLOWED_TRANSITIONS` in `models.py` — the single source of truth.

### Never put SQL in route handlers
- All SQL lives in `app/db.py`. Routes call functions from that module.
- If a route needs a new query, add a function to `db.py` and call it.

### Never put business rules in `db.py`
- `db.py` handles storage only (CRUD operations, schema).
- Domain rules (what transitions are valid, what states are terminal, etc.) live in `models.py`.

### Always validate before touching the DB
- Call `validate_create()` or `validate_status_update()` from `schemas.py` before any DB write.
- Return 422 with `{"error": "Validation failed.", "details": {...}}` on invalid input.

## Layer Boundaries (strict)

```
HTTP Request
    │
    ▼
routes.py        ← thin: parse, validate, call, serialize
    │
    ├──► schemas.py   ← input validation only (no DB, no domain logic)
    │
    ├──► models.py    ← domain rules only (no DB, no HTTP)
    │
    └──► db.py        ← storage only (no domain logic, no HTTP)
```

Crossing these boundaries (e.g. putting SQL in routes, or HTTP errors in models) will be rejected in code review.

## Adding Features

### New field on Decision
1. Add column to `_SCHEMA` in `db.py` (with migration note if needed)
2. Add validation in `schemas.py::validate_create`
3. Update `insert_decision` in `db.py`
4. Add a test in `tests/test_decisions.py`

### New status
1. Add to `VALID_STATUSES` in `models.py`
2. Add to `ALLOWED_TRANSITIONS` in `models.py`
3. Update `CHECK` constraint in `_SCHEMA` in `db.py`
4. Add tests for the new valid/invalid transitions

### New endpoint
1. Add route to `routes.py`
2. Add schema function to `schemas.py` if new input shape
3. Add DB function to `db.py` if new query
4. Add tests before marking done

## Testing Rules
- Every domain rule has a unit test in `TestModelTransitions`.
- Every HTTP endpoint has at least a happy-path and an error test.
- Tests use isolated in-memory SQLite (via `DB_CONNECTION` config override).
- Run: `python -m unittest discover tests/ -v`
- All tests must pass before any PR is considered complete.

## Code Style
- Functions are short (< 30 lines ideally).
- No `try/except` swallowing exceptions silently — either re-raise or log + return an error response.
- Log meaningful events at INFO level (create, update, delete), errors at ERROR.
- Prefer explicit over clever. Comments explain *why*, not *what*.

## What AI Should NOT Do
- Do not add Flask-Login, Flask-Admin, or other large framework extensions without explicit approval.
- Do not change the error response shape `{"error": "..."}` — clients depend on it.
- Do not remove the `DB_CONNECTION` config override — tests depend on it.
- Do not add `print()` statements; use `app.logger` or `logging`.
- Do not add endpoints that skip validation.
- Do not write migrations that drop existing columns without approval.

## Known Weaknesses (acknowledged, not to be "fixed" without discussion)
- No authentication — this is intentional for a local/team tool.
- SQLite has no concurrent-write support — acceptable for current scale.
- Frontend is a single HTML file with CDN deps — intentional for simplicity; switch to a build step when needed.
