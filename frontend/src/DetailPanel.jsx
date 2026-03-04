import React, { useState } from 'react';
import { apiFetch, fmt, getBtnClass, getBtnLabel } from './utils';

export default function DetailPanel({ decision, onClose, onUpdated, onDeleted, token, userRole }) {
  const [busy, setBusy] = useState(false);

  async function doTransition(status) {
    setBusy(true);
    try {
      const updated = await apiFetch(`/${decision.id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
        headers: { 'Authorization': `Bearer ${token}` },
      });
      onUpdated(updated);
    } catch (e) {
      alert(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function doDelete() {
    if (!confirm('Delete this decision? This cannot be undone.')) return;
    setBusy(true);
    try {
      await apiFetch(`/${decision.id}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` },
      });
      onDeleted(decision.id);
    } catch (e) {
      alert(e.message);
    } finally {
      setBusy(false);
    }
  }

  const SECTIONS = [
    { label: 'Context', key: 'context' },
    { label: 'Decision', key: 'decision' },
    { label: 'Consequences', key: 'consequences' },
  ];

  const isAdmin = userRole === 'admin';

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  return (
    <div className="modal-overlay" onClick={handleBackdropClick}>
      <div className="detail-panel">
        <div className="detail-header">
          <div className="detail-header-row">
            <span className="detail-title">{decision.title}</span>
            <button className="close-btn" onClick={onClose}>×</button>
          </div>
          <div className="detail-meta">
            <span className={("status-badge badge-" + decision.status)}>{decision.status}</span>
            <span className="detail-date">Created {fmt(decision.created_at)}</span>
            {decision.updated_at !== decision.created_at && (
              <span className="detail-date">· Updated {fmt(decision.updated_at)}</span>
            )}
          </div>
        </div>

        <div className="detail-body">
          {SECTIONS.map(({ label, key }, i) => (
            <React.Fragment key={key}>
              {i > 0 && <hr className="detail-divider" />}
              <div className="detail-section">
                <div className="section-label">{label}</div>
                <div className="section-text">{decision[key]}</div>
              </div>
            </React.Fragment>
          ))}
        </div>

        {isAdmin && decision.allowed_transitions.length > 0 && (
          <div className="transition-section">
            <div className="transition-label">Transition status</div>
            <div className="transition-buttons">
              {decision.allowed_transitions.map(s => (
                <button
                  key={s}
                  className={getBtnClass(s)}
                  onClick={() => doTransition(s)}
                  disabled={busy}
                >
                  {getBtnLabel(s)}
                </button>
              ))}
            </div>
          </div>
        )}

        {isAdmin && decision.status === 'proposed' && (
          <div className="delete-zone">
            <button className="delete-btn" onClick={doDelete} disabled={busy}>
              delete this decision
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
