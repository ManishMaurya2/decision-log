# Quick Start Guide - Authentication System

## Running the Application

### 1. Start the Backend Server
```bash
cd backend
python run.py
```
The backend will start on `http://localhost:5000`

### 2. Start the Frontend Dev Server
```bash
cd frontend
npm run dev
```
The frontend will start on `http://localhost:3000`

### 3. Open in Browser
Navigate to `http://localhost:3000`

## First Time Setup

### Step 1: Register a New User
1. You'll see the **Login** page
2. Click "Don't have an account? Register here"
3. Fill in:
   - Name: Your name
   - Email: Your email address
   - Password: At least 6 characters
   - Confirm Password: Must match
4. Click "Create Account"

### Step 2: You're Now Logged In
After registration, you'll automatically be logged in and see the Decision Log dashboard.

## How to Use Each Role

### As a Regular User (Default)
After registering, you have:
- ✅ View all decisions
- ✅ Create new decisions (click "+ New Decision")
- ❌ Cannot approve/reject/deprecate decisions
- ❌ Cannot delete decisions

### Creating a New Decision
1. Click "+ New Decision" button
2. Fill in the form:
   - **Title**: Short name for the decision
   - **Context**: The problem or situation
   - **Decision**: What was decided
   - **Consequences**: What are the implications
3. Click "Record Decision"

### Viewing Decision Details
1. Click any decision in the list
2. Details panel opens on the right
3. See full context, decision, and consequences

### To Become an Admin
You need to manually update your role in the database (for now):

```bash
# Using SQLite
sqlite3 backend/decisions.db
UPDATE users SET role='admin' WHERE email='your@email.com';
.quit
```

Then refresh the page. You'll now see:
- ✅ Accept/Reject/Deprecate buttons
- ✅ Delete button for proposed decisions
- ✅ All administrative features

## Test Data

A test user has been created with the test script:
- **Email**: testuser@example.com
- **Password**: testpass123
- **Role**: user

To update this user to admin:
```bash
sqlite3 backend/decisions.db
UPDATE users SET role='admin' WHERE email='testuser@example.com';
.quit
```

## Authentication Details

### Token Storage
Your authentication token is stored in the browser's `localStorage`:
- Persists across page refreshes
- Cleared when you click "Log out"
- Token expires after 7 days (you'll need to log in again)

### API Calls
All API requests to `/api/decisions` require the token:
```javascript
headers: {
  'Authorization': `Bearer {token}`,
  'Content-Type': 'application/json'
}
```

### Token Validation
The backend validates the token on every request:
- Checks if token is present in Authorization header
- Verifies token signature (JWT)
- Checks if token has expired
- Returns 401 if token is invalid/missing

## Troubleshooting

### "Missing or invalid Authorization header"
This means:
- You're not logged in
- Your session expired
- Your token is invalid

**Solution:** Log in again

### "Insufficient permissions for this action"
This means:
- Your role doesn't have permission for that action
- Only admins can: approve/reject/deprecate/delete decisions

**Solution:** Ask an admin to change your role to admin

### "Network error: unable to reach server"
This means:
- The backend server isn't running
- Check that `http://localhost:5000` is accessible

**Solution:** Start the backend: `cd backend && python run.py`

### Registration fails with "password must be at least 6 characters"
The password must be at least 6 characters long.

### Registration fails with "email already exists"
That email is already registered in the system. Use a different email or log in with that email instead.

## File Locations

```
decision-log/
├── backend/
│   ├── app/
│   │   ├── auth.py              ← Authentication module
│   │   ├── routes.py            ← API endpoints
│   │   ├── db.py                ← Database schema
│   │   ├── __init__.py          ← App factory
│   │   └── ...
│   ├── decisions.db             ← SQLite database
│   ├── run.py                   ← Backend entry point
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx              ← Main app component
│   │   ├── AuthContext.jsx      ← Auth state management
│   │   ├── Login.jsx            ← Login component
│   │   ├── Register.jsx         ← Registration component
│   │   ├── auth.css             ← Auth styling
│   │   └── ...
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
│
├── AUTH_SYSTEM.md               ← Complete auth documentation
├── test_auth.py                 ← Auth test script
└── README.md
```

## Running Tests

To verify the auth system is working:

```bash
python test_auth.py
```

This will:
1. Register a test user
2. Log in with that user
3. Verify authenticated API access works
4. Verify unauthenticated requests are rejected
5. Create a decision and verify it works

Expected output:
```
🧪 Testing Authentication Flow

1️⃣  Testing /auth/register
   Status: 201
   Response: {...}

2️⃣  Testing /auth/login
   Status: 200
   Response: {...}

... (more tests)

✅ All tests passed!
```

## Next Steps

After getting familiar with the system:
1. Create multiple users with different roles
2. Test the different permission levels
3. Customize the styling in `frontend/src/auth.css`
4. Add additional roles or permissions as needed
5. Implement the admin panel for user management

## Environment Variables

The only configuration needed is the JWT secret (optional):

```bash
# Set in production for security
export JWT_SECRET="your-secret-key-here"
```

Development uses a default value (not suitable for production).

