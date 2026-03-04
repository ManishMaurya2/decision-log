# System Architecture & Flow Diagram

## Authentication Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         DECISION LOG APP                             │
└─────────────────────────────────────────────────────────────────────┘

┌─── FRONTEND (React + Vite) ────────────────────────────────────────┐
│                                                                      │
│  App.jsx                                                            │
│  ├── AuthProvider (wraps entire app)                               │
│  │   ├── AuthContext (manages auth state)                          │
│  │   │   ├── user: { id, email, name, role }                     │
│  │   │   ├── token: JWT string (7-day expiry)                    │
│  │   │   └── methods: login(), register(), logout()              │
│  │   │                                                              │
│  │   └── AppContent()                                              │
│  │       ├── IF not authenticated:                                 │
│  │       │   ├── Login.jsx (email + password form)               │
│  │       │   └── Register.jsx (name + email + password form)    │
│  │       │                                                          │
│  │       └── IF authenticated:                                     │
│  │           ├── Header (user info, role badge, logout button)   │
│  │           ├── Sidebar (filters)                                │
│  │           ├── Main content (decision list)                     │
│  │           ├── DetailPanel (conditional buttons by role)        │
│  │           └── NewDecisionModal (admin/user only)              │
│  │                                                                  │
│  └── Token Management                                              │
│      ├── Stored in localStorage (persistent)                      │
│      ├── Included in Authorization header on every API call       │
│      └── Cleared on logout                                        │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
          ↓ HTTP (with Authorization header: Bearer {token})
          ↑ JSON responses
┌─── BACKEND (Flask + SQLite) ───────────────────────────────────────┐
│                                                                      │
│  app/__init__.py (App Factory)                                      │
│  ├── CORS configured (allow all origins in dev)                    │
│  ├── JWT_SECRET configured                                         │
│  └── Blueprints registered:                                        │
│                                                                      │
│      ┌─ auth_bp (POST /auth/register, /auth/login)               │
│      │  ├── auth.py: generate_token(), verify_token()            │
│      │  ├── Password hashing: werkzeug.security                  │
│      │  └── JWT signing: HS256                                    │
│      │                                                              │
│      └─ decisions_bp (GET/POST/PATCH/DELETE /api/decisions)      │
│         ├── @require_auth decorator (checks Authorization header) │
│         ├── @require_role('admin', 'user', 'guest')              │
│         └── db.py (SQLite queries)                               │
│                                                                      │
│  DATABASE (decisions.db - SQLite)                                  │
│  ├── users                                                         │
│  │   ├── id (PRIMARY KEY)                                         │
│  │   ├── email (UNIQUE)                                          │
│  │   ├── name                                                     │
│  │   ├── password (hashed)                                       │
│  │   ├── role ('admin', 'user', 'guest')                        │
│  │   └── created_at                                             │
│  │                                                                 │
│  ├── decisions                                                    │
│  │   ├── id (PRIMARY KEY)                                        │
│  │   ├── title                                                   │
│  │   ├── context                                                 │
│  │   ├── decision                                                │
│  │   ├── consequences                                            │
│  │   ├── status ('proposed', 'accepted', 'rejected', 'deprecated')
│  │   ├── created_by (FOREIGN KEY users.id)                      │
│  │   ├── created_at                                              │
│  │   └── updated_at                                              │
│  │                                                                 │
│  └── audit_log                                                    │
│      ├── id (PRIMARY KEY)                                        │
│      ├── timestamp                                               │
│      ├── user_id (FOREIGN KEY users.id)                         │
│      ├── action                                                  │
│      └── details (JSON)                                          │
│                                                                    │
└─────────────────────────────────────────────────────────────────────┘
```

## Request/Response Flow Examples

### 1. User Registration

```
CLIENT (Frontend)                          SERVER (Backend)
   │                                           │
   ├─ POST /auth/register ─────────────────────→
   │  Content-Type: application/json           │
   │  {                                        │
   │    "email": "user@example.com",          │
   │    "name": "John",                       │
   │    "password": "secret123"               │
   │  }                                       │
   │                                         auth.py:
   │                                         ├─ Validate input
   │                                         ├─ Hash password (bcrypt)
   │                                         ├─ Create user in DB
   │                                         ├─ Generate JWT token
   │                                         └─ Log audit entry
   │  ←────────────── 201 Created ────────────┤
   │  {                                       │
   │    "message": "User registered",        │
   │    "token": "eyJ...",                  │
   │    "user": {                            │
   │      "id": 1,                          │
   │      "email": "user@example.com",     │
   │      "name": "John",                  │
   │      "role": "user"                   │
   │    }                                   │
   │  }                                    │
   │                                       │
   Save token to localStorage                │
```

### 2. User Login

```
CLIENT (Frontend)                          SERVER (Backend)
   │                                           │
   ├─ POST /auth/login ────────────────────────→
   │  Content-Type: application/json           │
   │  {                                        │
   │    "email": "user@example.com",          │
   │    "password": "secret123"               │
   │  }                                       │
   │                                         auth.py:
   │                                         ├─ Find user by email
   │                                         ├─ Verify password (bcrypt)
   │                                         ├─ Generate new JWT token
   │                                         └─ Log audit entry
   │  ←────────────── 200 OK ──────────────────┤
   │  {                                       │
   │    "message": "Login successful",       │
   │    "token": "eyJ...",                  │
   │    "user": { ... }                      │
   │  }                                      │
   │                                        │
   Save token to localStorage                │
```

### 3. Authenticated API Request (Get Decisions)

```
CLIENT (Frontend)                          SERVER (Backend)
   │                                           │
   ├─ GET /api/decisions ──────────────────────→
   │  Authorization: Bearer eyJ...             │
   │                                         routes.py:
   │                                         @require_auth
   │                                         ├─ Extract token from header
   │                                         ├─ Verify JWT signature
   │                                         ├─ Check token expiry
   │                                         ├─ Get user_id, role from token
   │                                         db.py:
   │                                         ├─ If role='guest': return accepted only
   │                                         ├─ Else: return all decisions
   │                                         └─ Log audit entry
   │  ←────────────── 200 OK ──────────────────┤
   │  [                                       │
   │    {                                     │
   │      "id": 1,                           │
   │      "title": "...",                   │
   │      "status": "proposed",              │
   │      "created_by": 1,                   │
   │      ...                                 │
   │    },                                   │
   │    ...                                  │
   │  ]                                      │
   │                                        │
   Update React state with decisions        │
```

### 4. Unauthenticated Request (Should Fail)

```
CLIENT (Frontend)                          SERVER (Backend)
   │                                           │
   ├─ GET /api/decisions ──────────────────────→
   │  (no Authorization header)                │
   │                                         routes.py:
   │                                         @require_auth
   │                                         ├─ Check for Authorization header
   │                                         └─ NOT FOUND
   │  ←────────────── 401 Unauthorized ───────┤
   │  {                                       │
   │    "error": "Missing or invalid         │
   │             Authorization header"      │
   │  }                                      │
   │                                        │
   Redirect to login page                   │
```

### 5. Role-Based Action (Approve Decision)

```
CLIENT (Frontend)                          SERVER (Backend)
   │                                           │
   ├─ PATCH /api/decisions/1/status ──────────→
   │  Authorization: Bearer eyJ...             │
   │  {                                        │
   │    "status": "accepted"                  │
   │  }                                       │
   │                                         routes.py:
   │                                         @require_auth
   │                                         @require_role('admin')
   │                                         ├─ Check token (passed)
   │                                         ├─ Check role is 'admin'
   │                                         ├─ If not admin: return 403
   │                                         └─ If admin:
   │                                             ├─ Update decision in DB
   │                                             └─ Log audit entry
   │  ←────────────── 200 OK ──────────────────┤
   │  {                                       │
   │    "id": 1,                             │
   │    "title": "...",                      │
   │    "status": "accepted",               │
   │    ...                                  │
   │  }                                      │
   │                                        │
   Update UI with new status                │
```

## Component Lifecycle

### App Initialization
```
1. App renders with AuthProvider wrapper
2. AuthContext initializes:
   - Checks localStorage for stored token
   - Restores user and token state
3. App renders AppContent
4. AppContent checks authentication:
   - If user && token: render Dashboard
   - Else: render Login/Register
```

### User Registration Flow
```
1. User clicks "Register here" on login page
2. Register form collects: name, email, password, confirm_password
3. User clicks "Create Account"
4. AuthContext.register() called
5. POST /auth/register sent with credentials
6. Backend validates and creates user
7. Token returned and stored in localStorage
8. User automatically logged in, sees dashboard
```

### Protected Route Access
```
1. Component needs to access protected endpoint
2. useAuth() hook gets token from context
3. API call includes: Authorization: Bearer {token}
4. Backend @require_auth decorator:
   - Extracts token from header
   - Verifies JWT signature and expiry
   - Decodes to get user_id, role
   - If valid: continue to route handler
   - If invalid/expired: return 401
5. Route handler may also check role with @require_role
6. If role doesn't match: return 403
```

## State Management

### Frontend Auth State (React Context)
```javascript
{
  user: {
    id: 1,
    email: "user@example.com",
    name: "John Doe",
    role: "user"
  },
  token: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  loading: false,
  error: null
}
```

### localStorage Contents
```javascript
localStorage.getItem('auth_token')  // JWT string
localStorage.getItem('auth_user')   // JSON stringified user object
```

### JWT Token Payload
```javascript
{
  user_id: 1,
  email: "user@example.com",
  role: "user",
  iat: 1234567890,   // issued at (Unix timestamp)
  exp: 1235172690    // expires at (Unix timestamp, +7 days)
}
```

## Role Hierarchy

```
┌─────────────────────────────────┐
│         ADMIN                   │
├─────────────────────────────────┤
│ ✅ View all decisions           │
│ ✅ Create decisions             │
│ ✅ Approve/Reject/Deprecate    │
│ ✅ Delete decisions             │
│ ✅ View audit log               │
│ ✅ Manage users (future)        │
└─────────────────────────────────┘
          ↑ Can do everything


┌─────────────────────────────────┐
│         USER (Regular)          │
├─────────────────────────────────┤
│ ✅ View all decisions           │
│ ✅ Create/propose decisions     │
│ ❌ Approve/Reject/Deprecate    │
│ ❌ Delete decisions             │
│ ❌ Manage other users           │
└─────────────────────────────────┘
        ↑ Can propose & view


┌─────────────────────────────────┐
│         GUEST (Read-only)       │
├─────────────────────────────────┤
│ ✅ View accepted decisions only │
│ ❌ Create/propose              │
│ ❌ Approve/Reject/Deprecate    │
│ ❌ Delete                      │
│ ❌ Access admin features       │
└─────────────────────────────────┘
       ↑ View only (accepted)
```

## Error Handling Flow

```
User Action
    ↓
API Call with token
    ↓
Backend receives request
    ├─ Check Authorization header present
    │  ├─ Missing → 401 Unauthorized
    │  └─ Present → Continue
    ├─ Verify JWT signature
    │  ├─ Invalid → 401 Unauthorized
    │  └─ Valid → Continue
    ├─ Check token expiry
    │  ├─ Expired → 401 Unauthorized
    │  └─ Valid → Continue
    ├─ Check required role
    │  ├─ Not match → 403 Forbidden
    │  └─ Match → Continue
    ├─ Execute request
    │  ├─ Success → 200 OK with data
    │  └─ Error → 400/422/500 with error message
    ↓
Frontend receives response
    ├─ Status 200: Update UI with data
    ├─ Status 401: Redirect to login
    ├─ Status 403: Show permission denied message
    └─ Status 4xx/5xx: Show error toast
```

## Security Flow

```
User Registration/Login
    ↓
Password collected
    ↓
Password hashed (bcrypt, ~100ms)
    ↓
Stored in DB (never plain text)
    ↓
User Login Attempt
    ├─ Input password hashed
    ├─ Compare hash with DB hash
    ├─ Match → Generate JWT
    └─ No match → Return 401
    ↓
JWT Generated
    ├─ Payload: user_id, email, role, iat, exp
    ├─ Signed with HS256 (JWT_SECRET)
    └─ Returned to client
    ↓
Client stores token in localStorage
    ↓
Every API request
    ├─ Token extracted from header
    ├─ Signature verified with HS256
    ├─ Expiry checked
    ├─ User ID/role extracted
    └─ If valid: proceed; else: reject
```

## Performance Characteristics

```
Operation                    Time        Notes
─────────────────────────────────────────────────────
User Registration           100-150ms   Password hashing (intentional)
User Login                  100-150ms   Password hashing
Token Generation            < 1ms       JWT creation
Token Verification          < 5ms       JWT decode
DB Query (single)           < 50ms      SQLite performance
DB Query (list)             < 100ms     Index dependent
API Response                < 200ms     Total round trip
Page Load                   < 2s        Vite bundling
```

---

This architecture ensures:
- ✅ Secure authentication with industry-standard JWT
- ✅ Role-based access control at backend AND frontend
- ✅ Clear separation of concerns
- ✅ Stateless backend (scalable)
- ✅ Persistent frontend state (good UX)
- ✅ Comprehensive error handling
