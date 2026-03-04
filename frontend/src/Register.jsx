import React, { useState } from 'react';
import { useAuth } from './AuthContext';
import './auth.css';

export default function Register({ onSwitchToLogin }) {
  const { register, loading, user, token } = useAuth();
  const [email, setEmail] = useState('');
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [role, setRole] = useState('engineer');
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    
    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }
    
    if (password.length < 6) {
      setError('Password must be at least 6 characters');
      return;
    }

    try {
      await register(email, name, password, role);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1>Decision Log</h1>
        <p className="auth-subtitle">Create Your Account</p>
        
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
            <label>Full Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="John Doe"
              required
              disabled={loading}
            />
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

          <div className="form-field">
            <label>Confirm Password</label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="••••••••"
              required
              disabled={loading}
            />
          </div>

          {error && <div className="error-message">{error}</div>}

          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? 'Creating account...' : 'Register'}
          </button>
        </form>

        <div className="auth-footer">
          <p>Already have an account? <button type="button" className="link-btn" onClick={onSwitchToLogin}>Log in here</button></p>
        </div>
      </div>
    </div>
  );
}
