import React, { useState } from 'react';
import { apiFetch } from './utils';

export default function NewDecisionModal({ onClose, onCreated, token }) {
  const [fields, setFields] = useState({ title: '', context: '', decision: '', consequences: '' });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const set = (k) => (e) => setFields(f => ({ ...f, [k]: e.target.value }));

  async function submit() {
    setSubmitting(true);
    try {
      const result = await apiFetch('', {
        method: 'POST',
        body: JSON.stringify(fields),
        headers: { 'Authorization': `Bearer ${token}` },
      });
      onCreated(result);
    } catch (err) {
      throw err;
    } finally {
      setSubmitting(false);
    }
  }

  function validate() {
    const errs = {};
    if (!fields.title.trim()) errs.title = 'Required';
    if (fields.title.length > 200) errs.title = 'Max 200 chars';
    if (!fields.context.trim()) errs.context = 'Required';
    if (!fields.decision.trim()) errs.decision = 'Required';
    if (!fields.consequences.trim()) errs.consequences = 'Required';
    return errs;
  }

  async function handleSubmit() {
    const errs = validate();
    if (Object.keys(errs).length) { setErrors(errs); return; }
    setErrors({});
    try {
      await submit();
    } catch (e) {
      setErrors({ _form: e.message });
    }
  }

  const FIELDS = [
    { key: 'title', label: 'Title', type: 'input', hint: 'Short name for this decision' },
    { key: 'context', label: 'Context', type: 'textarea', hint: 'What problem or situation prompted this decision?' },
    { key: 'decision', label: 'Decision', type: 'textarea', hint: 'What was decided?' },
    { key: 'consequences', label: 'Consequences', type: 'textarea', hint: 'What are the implications, trade-offs, or outcomes?' },
  ];

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <span className="modal-title">New Decision</span>
          <button className="close-btn" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          {errors._form && <div className="error-banner">{errors._form}</div>}
          {FIELDS.map(({ key, label, type, hint }) => (
            <div className="form-field" key={key}>
              <label className="form-label">{label}</label>
              {type === 'input' ? (
                <input
                  className={`form-input${errors[key] ? ' error' : ''}`}
                  value={fields[key]}
                  onChange={set(key)}
                  placeholder={hint}
                />
              ) : (
                <textarea
                  className={`form-textarea${errors[key] ? ' error' : ''}`}
                  value={fields[key]}
                  onChange={set(key)}
                  placeholder={hint}
                  rows={3}
                />
              )}
              {errors[key] && <span className="field-error">{errors[key]}</span>}
            </div>
          ))}
        </div>
        <div className="modal-footer">
          <button className="btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn-primary" onClick={handleSubmit} disabled={submitting}>
            {submitting ? 'Creating…' : 'Create Decision'}
          </button>
        </div>
      </div>
    </div>
  );
}
