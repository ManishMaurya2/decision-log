import React, { useState, useEffect, useCallback } from 'react';
import { useAuth, AuthProvider } from './AuthContext';
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import Login from './Login';
import Register from './Register';
import NewDecisionModal from './NewDecisionModal';
import DetailPanel from './DetailPanel';
import Toast from './Toast';
import { apiFetch, fmt, getBtnClass, getBtnLabel } from './utils';

// Protected route wrapper that redirects to login if not authenticated
function ProtectedRoute({ children }) {
  const { user, token } = useAuth();
  const isAuthenticated = !!(user && token);

  if (!isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return children;
}

// Dashboard component - the main app content
function Dashboard() {
  const { user, token, logout } = useAuth();
  const navigate = useNavigate();
  const [decisions, setDecisions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState(null);
  const [selected, setSelected] = useState(null);
  const [showNew, setShowNew] = useState(false);
  const [toast, setToast] = useState(null);

  const showToast = (message, type = 'success') => {
    setToast({ message, type, key: Date.now() });
  };

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const path = filter ? `?status=${filter}` : '';
      const data = await apiFetch(path, { headers: { 'Authorization': `Bearer ${token}` } });
      setDecisions(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [filter, token]);

  useEffect(() => { load(); }, [load]);

  function handleCreated(d) {
    setShowNew(false);
    setFilter(null);
    setDecisions(prev => [d, ...prev]);
    setSelected(d);
    showToast('Decision recorded.');
  }

  function handleUpdated(d) {
    setDecisions(prev => prev.map(x => x.id === d.id ? d : x));
    setSelected(d);
    showToast(`Status changed to ${d.status}.`);
  }

  function handleDeleted(id) {
    setDecisions(prev => prev.filter(x => x.id !== id));
    setSelected(null);
    showToast('Decision deleted.');
  }

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const counts = decisions.length;
  const isAdmin = user.role === 'admin';
  const canCreate = user.role === 'admin' || user.role === 'engineer';

  const FILTERS = [
    { label: 'All', value: null, dot: 'dot-all' },
    { label: 'Proposed', value: 'proposed', dot: 'dot-proposed' },
    { label: 'Accepted', value: 'accepted', dot: 'dot-accepted' },
    { label: 'Rejected', value: 'rejected', dot: 'dot-rejected' },
    { label: 'Deprecated', value: 'deprecated', dot: 'dot-deprecated' },
  ];

  return (
    <div className="app">
      <header>
        <h1>Decision Log</h1>
        <span className="subtitle">Architecture Decision Records</span>
        <span className="spacer" />
        <span className="user-info">
          {user.name} <span className="role-badge">{user.role}</span>
          <button className="logout-btn" onClick={handleLogout}>Log out</button>
        </span>
        <span className="count">{counts} {filter ? filter : 'total'}</span>
      </header>

      <div className="main">
        <nav className="sidebar">
          <div className="sidebar-label">Filter</div>
          {FILTERS.map(f => (
            <button
              key={f.label}
              className={`filter-btn${filter === f.value ? ' active' : ''}`}
              onClick={() => { setFilter(f.value); setSelected(null); }}
            >
              <span className={`filter-dot ${filter === f.value ? 'dot-all' : f.dot}`} />
              {f.label}
            </button>
          ))}
          <hr className="sidebar-divider" />
          {canCreate && (
            <button className="new-btn" onClick={() => setShowNew(true)}>
              + New Decision
            </button>
          )}
        </nav>

        <main className="content">
          {loading ? (
            <div className="loading">loading…</div>
          ) : error ? (
            <div className="error-banner">{error}</div>
          ) : decisions.length === 0 ? (
            <div className="empty">
              <div className="empty-icon">📋</div>
              <h3>No decisions yet</h3>
              <p>{filter ? `No ${filter} decisions.` : canCreate ? 'Record your first architectural decision.' : 'No decisions to view.'}</p>
            </div>
          ) : (
            <table className="decisions-table">
              <thead>
                <tr>
                  <th className="col-id">ID</th>
                  <th className="col-title">Title</th>
                  <th className="col-status">Status</th>
                  <th className="col-context">Context</th>
                  <th className="col-date">Created</th>
                  <th className="col-action">Action</th>
                </tr>
              </thead>
              <tbody>
                {decisions.map(d => (
                  <tr
                    key={d.id}
                    className={`decision-row${selected?.id === d.id ? ' selected' : ''}`}
                  >
                    <td className="col-id">
                      <span className="row-id">#{d.id}</span>
                    </td>
                    <td className="col-title">{d.title}</td>
                    <td className="col-status">
                      <span className={`status-badge badge-${d.status}`}>{d.status}</span>
                    </td>
                    <td className="col-context">{d.context}</td>
                    <td className="col-date">{fmt(d.created_at)}</td>
                    <td className="col-action">
                      <button 
                        className="view-btn"
                        onClick={() => setSelected(d)}
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </main>
      </div>

      {selected && (
        <DetailPanel
          decision={selected}
          onClose={() => setSelected(null)}
          onUpdated={handleUpdated}
          onDeleted={handleDeleted}
          token={token}
          userRole={user.role}
        />
      )}

      {canCreate && showNew && (
        <NewDecisionModal
          onClose={() => setShowNew(false)}
          onCreated={handleCreated}
          token={token}
        />
      )}

      {toast && (
        <Toast
          key={toast.key}
          message={toast.message}
          type={toast.type}
          onDone={() => setToast(null)}
        />
      )}
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Login and Register pages - accessible without auth */}
          <Route path="/" element={<LoginOrDashboard />} />
          <Route path="/register" element={<RegisterPage />} />
          
          {/* Role-based dashboard routes */}
          <Route path="/admin" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path="/engineer" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path="/trainee" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          
          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

// Login page or redirect to dashboard if already authenticated
function LoginOrDashboard() {
  const { user, token } = useAuth();
  const isAuthenticated = !!(user && token);

  if (isAuthenticated) {
    // Redirect to role-based dashboard
    const role = user.role;
    return <Navigate to={`/${role}`} replace />;
  }

  return <LoginWrapper />;
}

function LoginWrapper() {
  const { user, token } = useAuth();
  const navigate = useNavigate();
  const [authMode, setAuthMode] = useState('login');

  useEffect(() => {
    if (user && token) {
      navigate(`/${user.role}`);
    }
  }, [user, token, navigate]);

  return authMode === 'login' ? (
    <Login onSwitchToRegister={() => setAuthMode('register')} />
  ) : (
    <Register onSwitchToLogin={() => setAuthMode('login')} />
  );
}

function RegisterPage() {
  const { user, token } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (user && token) {
      navigate(`/${user.role}`);
    }
  }, [user, token, navigate]);

  return <Register onSwitchToLogin={() => navigate('/')} />;
}
