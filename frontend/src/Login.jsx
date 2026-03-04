import React, { useState } from 'react';
import { useAuth } from './AuthContext';
import './auth.css';

export default function Login({ onSwitchToRegister }) {
  const { login, loading, user, token } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('engineer');
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await login(email, password, role);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1>Decision Log</h1>
        <p className="auth-subtitle">Architecture Decision Records</p>
        
        <form onSubmit={handleSubmit}>
          <div className="role-selector">
            <label className="role-label">Select Your Role</label>
            <div className="role-options">
              <label className="role-option">
                <input
                  type="radio"
                  name="role"
                  value="admin"
                  checked={role === 'admin'}
                  onChange={(e) => setRole(e.target.value)}
                  disabled={loading}
                />
                <span>Admin</span>
              </label>
              <label className="role-option">
                <input
                  type="radio"
                  name="role"
                  value="engineer"
                  checked={role === 'engineer'}
                  onChange={(e) => setRole(e.target.value)}
                  disabled={loading}
                />
                <span>Engineer</span>
              </label>
              <label className="role-option">
                <input
                  type="radio"
                  name="role"
                  value="trainee"
                  checked={role === 'trainee'}
                  onChange={(e) => setRole(e.target.value)}
                  disabled={loading}
                />
                <span>Trainee</span>
              </label>
            </div>
          </div>

          <div className="form-field">
            <label>Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="your@email.com"
              required
              disabled={loading}
            />
          </div>

          <div className="form-field">
            <label>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
              disabled={loading}
            />
          </div>

          {error && <div className="error-message">{error}</div>}

          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? 'Logging in...' : 'Log In'}
          </button>
        </form>

        <div className="auth-footer">
          <p>Don't have an account? <button type="button" className="link-btn" onClick={onSwitchToRegister}>Register here</button></p>
        </div>
      </div>
    </div>
  );
}
