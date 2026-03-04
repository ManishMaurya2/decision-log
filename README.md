# Decision Log

A small web app for recording **Architecture Decision Records (ADRs)** — structured notes on technical decisions, their context, and consequences.
 
## PLEASE RELOAD THE PAGE IT REQUIRE SOMETIME to see the changes


## Running Locally

### Backend

```bash
cd backend
python run.py
# → http://localhost:5000
```

### Frontend

cd frontend
npm run dev -->> starts frontend

### Tests

```bash
cd backend
python -m unittest discover tests/ -v
```

---

## Architecture

```
decision-log/
├── backend/
│   ├── app/
│   │   ├── __init__.py    # Application factory (create_app)
│   │   ├── db.py          # Storage layer — all SQL lives here
│   │   ├── models.py      # Domain rules — status machine, transition logic
│   │   ├── schemas.py     # Input validation — request parsing
│   │   ├── routes.py      # HTTP handlers — thin orchestration only
│   │   └── errors.py      # Centralised error handlers + logging
│   ├── tests/
│   │   └── test_decisions.py
│   └── run.py
├── frontend/
│   └── index.html         # React app (single file, CDN imports)
├── claude.md              # AI agent constraints and guidance
└── README.md
```

### Layer responsibilities (strictly enforced)

| Layer | File | Does | Does NOT |
|---|---|---|---|
| Storage | `db.py` | SQL queries, schema | Domain rules, HTTP |
| Domain | `models.py` | Transition logic, state rules | DB, HTTP |
| Validation | `schemas.py` | Parse and validate input | DB, domain |
| HTTP | `routes.py` | Parse → validate → model → persist → serialize | SQL, domain logic |

---

## Key Technical Decisions

### 1. Domain rules in `models.py`, not in routes

**Decision:** `validate_transition()` and `ALLOWED_TRANSITIONS` live in `models.py` (pure Python, no Flask, no DB).

**Why:** Domain rules need to be testable without a server and reachable from anywhere (routes, CLI, workers). If they live in routes, a second route can bypass them.

**Trade-off:** A bit more indirection. Worth it for correctness.

---

### 2. All SQL in `db.py`, never in routes

**Decision:** Route handlers call named functions (`insert_decision`, `get_all_decisions`, etc.) — they never write SQL strings.

**Why:** Makes the storage layer swappable (SQLite → PostgreSQL = edit one file). Makes routes readable. Prevents SQL scattered across files.

**Trade-off:** More files to navigate for simple tasks.

---

### 3. No ORM

**Decision:** `sqlite3` stdlib only, no SQLAlchemy.

**Why:** Zero additional dependencies. The data model is simple (one table). The SQL is short and readable. SQLAlchemy's benefits (lazy loading, relationships, migrations) would be overhead at this scale.

**Trade-off:** Manual SQL means we manage the connection lifecycle. Solved via the `DB_CONNECTION` config override for test isolation.

---

### 4. Application factory (`create_app`)

**Decision:** Flask app is created inside `create_app()`, not at module import time.

**Why:** Tests can call `create_app({"DB_CONNECTION": conn})` with an isolated in-memory DB. Multiple test cases can run without sharing state.

**Trade-off:** Slightly more boilerplate than `app = Flask(__name__)` at top level.

---

### 5. In-memory SQLite for tests via `DB_CONNECTION`

**Decision:** Tests inject a single `sqlite3.Connection` via `app.config["DB_CONNECTION"]`. The `get_db()` function checks for this override before creating a per-request connection.

**Why:** SQLite's `:memory:` DB is per-connection. Flask's `g`-based connection management creates a new connection per request, so a `:memory:` DB would be empty on every request unless we inject a fixed one.

**Trade-off:** A test-specific config key adds a small production-code cost. It's explicit and documented, so the trade-off is acceptable.

---

### 6. `allowed_transitions` included in every response

**Decision:** Every decision response includes `"allowed_transitions": ["accepted", "rejected"]` (or empty for terminal states).

**Why:** The frontend never needs to replicate the state machine logic. It just renders whatever buttons the server says are valid. Adding a new transition requires zero frontend logic changes.

**Trade-off:** Slightly larger payloads.

---

### 7. Frontend: single HTML file

**Decision:** The React app is one `index.html` with CDN imports and Babel transform.

**Why:** No build step, no `node_modules`, no bundler config. Open the file and it works. Appropriate for a tool at this scale.

**Trade-off:** No TypeScript, no tree-shaking, CDN dependency. Upgrade path is: add Vite when the file outgrows ~500 lines.

---

## Status State Machine

```
proposed ──► accepted ──► deprecated (terminal)
    │
    └──────► rejected  (terminal)
```

- Only `proposed` decisions can be deleted (they haven't been acted on yet).
- `accepted` and `rejected` decisions are permanent records.
- The machine is defined as data (`ALLOWED_TRANSITIONS` dict) so it's easy to audit and extend.

---

## Risks and Weaknesses

| Risk | Severity | Note |
|---|---|---|
| No authentication | High (if exposed) | Intentional for local/team use; add before any public deployment |
| SQLite concurrent writes | Low at current scale | Switch to PostgreSQL when multiple writers are needed |
| No DB migrations | Medium | Schema changes require manual `ALTER TABLE` or re-creation |
| CDN frontend deps | Low | Bundle if going offline or production |
| No pagination | Low | `get_all_decisions` fetches all rows; fine for hundreds, not thousands |

---

## Extension Approach

**Adding a new field** (e.g. `author`):
1. Add column to `_SCHEMA` in `db.py`
2. Add to `validate_create()` in `schemas.py`
3. Update `insert_decision()` in `db.py`
4. Add a test

**Adding a new status** (e.g. `superseded`):
1. Add to `VALID_STATUSES` and `ALLOWED_TRANSITIONS` in `models.py`
2. Update `CHECK` constraint in `_SCHEMA` in `db.py`
3. Add transition tests

**Switching to PostgreSQL**:
1. Replace `sqlite3` with `psycopg2` in `db.py`
2. Update connection/cursor usage
3. No other files change

---

## AI Usage

This project used Claude to:
- Draft the initial file structure and layer separation
- Write the test suite (reviewed and corrected the in-memory SQLite injection pattern)
- Generate the React frontend

**What was critically reviewed:**
- The `DB_CONNECTION` injection pattern was an AI suggestion that required understanding and verification — it's a non-obvious but correct solution to SQLite's per-connection memory model
- The domain/db layer separation was specified in the prompt, then verified that generated code actually respected it (AI initially put SQL in routes)
- Error handler coverage was manually checked against all route failure paths

**`claude.md`** documents the constraints given to the AI to prevent it from introducing cross-layer dependencies or bypassing domain rules.
