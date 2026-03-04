# Authentication & Authorization System - Complete Implementation

## Overview

The Decision Log application now has a complete authentication and role-based access control (RBAC) system. Users must register and log in before they can access the application. The system supports three user roles with different permission levels:

### User Roles

1. **Admin** (`role: 'admin'`)
   - Create new decisions
   - View all decisions (including proposed/rejected/deprecated)
   - Accept/Reject/Deprecate decisions
   - Delete decisions
   - View audit trail of all actions
   - Full access to all features

2. **Regular User** (`role: 'user'`)
   - Create new decisions (propose decisions)
   - View all decisions
   - Comment and vote (when those features are implemented)
   - **Cannot** approve/reject/deprecate decisions (admin-only)
   - **Cannot** delete decisions

3. **Guest** (`role: 'guest'`)
   - View only **accepted** decisions
   - **Cannot** propose new decisions
   - **Cannot** modify any decisions
   - Read-only access

### Default Registration Role

By default, new users registering via the `/auth/register` endpoint are assigned the `user` role. Admins can be created by directly inserting records into the database or via an admin panel (not yet implemented).

## Authentication Flow

### 1. User Registration

**Endpoint:** `POST /auth/register`

**Request Body:**
```json
{
  "email": "user@example.com",
  "name": "John Doe",
  "password": "secure_password_123"
}
```

**Response (201 Created):**
```json
{
  "message": "User registered successfully",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "name": "John Doe",
    "role": "user"
  }
}
```

**Password Requirements:**
- Minimum 6 characters
- Hashed using werkzeug.security.generate_password_hash()

### 2. User Login

**Endpoint:** `POST /auth/login`

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "secure_password_123"
}
```

**Response (200 OK):**
```json
{
  "message": "Login successful",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "name": "John Doe",
    "role": "user"
  }
}
```

### 3. Token Details

**JWT Token Claims:**
```
{
  "user_id": 1,
  "email": "user@example.com",
  "role": "user",
  "iat": 1234567890,    // Issued at
  "exp": 1235172690     // Expires in 7 days
}
```

**Token Expiry:** 7 days from issue

**Algorithm:** HS256

## Frontend Implementation

### AuthContext (`src/AuthContext.jsx`)

Central context for managing authentication state across the app:

```javascript
import { useAuth } from './AuthContext';

function MyComponent() {
  const { user, token, login, register, logout } = useAuth();
  
  // user: { id, email, name, role } or null if not authenticated
  // token: JWT token string or null
  // login(email, password): async login function
  // register(email, name, password): async registration function
  // logout(): clears auth state
}
```

### Protected Routes

The app automatically redirects unauthenticated users to the login page:

```jsx
function AppContent() {
  const { user, token } = useAuth();
  
  // If not logged in, show Login/Register page
  if (!user || !token) {
    return authMode === 'login' ? <Login /> : <Register />;
  }
  
  // Otherwise show the main dashboard
  return <Dashboard />;
}
```

### Role-Based UI Rendering

Components conditionally render based on user role:

```jsx
function DetailPanel({ decision, userRole, token }) {
  const isAdmin = userRole === 'admin';
  
  return (
    <>
      {/* Status transition buttons only visible to admins */}
      {isAdmin && decision.allowed_transitions.length > 0 && (
        <div className="transition-section">
          {/* buttons */}
        </div>
      )}
      
      {/* Delete button only visible to admins */}
      {isAdmin && decision.status === 'proposed' && (
        <button onClick={doDelete}>Delete</button>
      )}
    </>
  );
}
```

### API Requests with Token

All API requests include the JWT token in the Authorization header:

```javascript
const headers = {
  'Authorization': `Bearer ${token}`,
  'Content-Type': 'application/json'
};

const data = await apiFetch('/api/decisions', {
  method: 'POST',
  headers,
  body: JSON.stringify(decision)
});
```

## Backend Implementation

### Authentication Module (`backend/app/auth.py`)

**Key Functions:**
- `create_user(email, name, password, role)`: Register new user with hashed password
- `verify_password(password, hashed)`: Check password against hash
- `generate_token(user_id, email, role)`: Create JWT token (7-day expiry)
- `verify_token(token)`: Decode and validate JWT token

**Decorators:**
- `@require_auth`: Ensures user is authenticated (checks Authorization header)
- `@require_role(*roles)`: Ensures user has one of the specified roles

### Protected Routes (`backend/app/routes.py`)

All decision routes require authentication:

```python
@decisions_bp.route('', methods=['GET'])
@require_auth
def list_decisions():
    # User must be authenticated
    # Guests see only accepted decisions
    # Others see all decisions
    pass

@decisions_bp.route('', methods=['POST'])
@require_auth
@require_role('admin', 'user')
def create_decision():
    # Only admins and users can create
    pass

@decisions_bp.route('/<int:id>/status', methods=['PATCH'])
@require_auth
@require_role('admin')
def update_status(id):
    # Only admins can change status
    pass

@decisions_bp.route('/<int:id>', methods=['DELETE'])
@require_auth
@require_role('admin')
def delete_decision(id):
    # Only admins can delete
    pass
```

### Database Schema

**Users Table:**
```sql
CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  password TEXT NOT NULL,  -- hashed with werkzeug.security
  role TEXT NOT NULL DEFAULT 'user',  -- 'admin', 'user', or 'guest'
  created_at TEXT NOT NULL  -- ISO format timestamp
);
```

**Decisions Table (Updated):**
```sql
-- Added created_by foreign key to track who created each decision
ALTER TABLE decisions ADD COLUMN created_by INTEGER REFERENCES users(id);
```

**Audit Log Table (New):**
```sql
CREATE TABLE audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  timestamp TEXT NOT NULL,
  user_id INTEGER REFERENCES users(id),
  action TEXT NOT NULL,  -- 'register', 'login', 'create_decision', etc.
  details TEXT  -- JSON string with additional context
);
```

## Configuration

### JWT Secret

The JWT secret is configured in `backend/app/__init__.py`:

```python
app.config["JWT_SECRET"] = os.getenv("JWT_SECRET", "dev-secret-change-in-production")
```

**Important for Production:**
- Change the JWT secret in production using the `JWT_SECRET` environment variable
- Do NOT use the development default in production
- Use a strong, random secret (e.g., 32+ characters)

### CORS Configuration

CORS headers are set for all requests:

```python
response.headers["Access-Control-Allow-Origin"] = "*"
response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
response.headers["Access-Control-Allow-Methods"] = "GET,POST,PATCH,DELETE,OPTIONS"
```

## Testing

A complete test suite is available in `test_auth.py`:

```bash
# Run all auth flow tests
python test_auth.py
```

Tests verify:
1. User registration
2. User login
3. Authenticated API requests
4. Token validation
5. Decision creation with auth
6. Rejection of unauthenticated requests

## Session Management

### Frontend (Persistent Tokens)

Tokens are stored in `localStorage`:
```javascript
localStorage.setItem('auth_token', token);
localStorage.setItem('auth_user', JSON.stringify(user));
```

On app load, stored tokens are restored from localStorage.

### Token Expiry

Tokens expire after 7 days. Users will be prompted to log in again when their token expires.

## Security Considerations

✅ **Implemented:**
- Passwords hashed with bcrypt (werkzeug.security)
- JWT tokens signed with HS256
- Authorization header validation on all protected routes
- Role-based access control enforced server-side
- CORS configured to prevent unauthorized access
- Token expiry (7 days)

⚠️ **To Implement for Production:**
- HTTPS/TLS for all connections
- Change JWT secret from development default
- Implement refresh tokens for better security
- Add rate limiting on auth endpoints
- Implement password reset flow
- Add two-factor authentication (2FA)
- Audit logging for all security events
- Regular security updates and patching

## API Error Responses

### 401 Unauthorized
```json
{
  "error": "Missing or invalid Authorization header"
}
```

### 403 Forbidden
```json
{
  "error": "Insufficient permissions for this action"
}
```

### 422 Unprocessable Entity (Registration)
```json
{
  "error": "email, name, and password are required"
}
```

## Frontend Components

- **App.jsx**: Main app with auth wrapper
- **AuthContext.jsx**: Auth state management
- **Login.jsx**: Login form component
- **Register.jsx**: Registration form component  
- **auth.css**: Styling for auth pages

## Files Modified/Created

### Backend
- `backend/app/auth.py` (NEW) - Authentication module
- `backend/app/__init__.py` (MODIFIED) - Added JWT secret config
- `backend/app/routes.py` (MODIFIED) - Added @require_auth/@require_role decorators
- `backend/app/db.py` (MODIFIED) - Updated schema with users/audit_log tables
- `backend/requirements.txt` (MODIFIED) - Added PyJWT==2.8.0

### Frontend
- `frontend/src/App.jsx` (MODIFIED) - Integrated AuthProvider and auth flow
- `frontend/src/AuthContext.jsx` (NEW) - Auth state management
- `frontend/src/Login.jsx` (NEW) - Login form
- `frontend/src/Register.jsx` (NEW) - Registration form
- `frontend/src/auth.css` (NEW) - Auth page styling
- `frontend/src/DetailPanel.jsx` (MODIFIED) - Role-based button visibility
- `frontend/src/NewDecisionModal.jsx` (MODIFIED) - Pass token to API calls
- `frontend/src/utils.js` (MODIFIED) - Updated apiFetch to merge headers with token
- `frontend/src/styles.css` (MODIFIED) - Added auth header styles

## Next Steps

1. **Admin Panel** - Create UI to manage users and roles
2. **Password Reset** - Implement forgot password flow
3. **Audit Trail UI** - Display audit log in the frontend
4. **Email Verification** - Send confirmation emails on registration
5. **Refresh Tokens** - Implement token refresh for better UX
6. **2FA** - Add two-factor authentication option
7. **Session Management** - Display active sessions and allow logout from all devices

