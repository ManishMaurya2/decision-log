export const API = process.env.REACT_APP_API_URL || 'http://localhost:5000/api/decisions';

export async function apiFetch(path, options = {}) {
  let resp;
  try {
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    };
    resp = await fetch(`${API}${path}`, {
      ...options,
      headers,
    });
  } catch (err) {
    throw new Error('Network error: unable to reach server');
  }
  if (resp.status === 204) return null;
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.error || 'Request failed');
  return data;
}

export function fmt(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
}

export function getBtnClass(status) {
  if (status === 'accepted') return 'btn-accept';
  if (status === 'rejected') return 'btn-reject';
  if (status === 'deprecated') return 'btn-deprecate';
  return 'transition-btn';
}

export function getBtnLabel(status) {
  if (status === 'accepted') return '✓ Accept';
  if (status === 'rejected') return '✗ Reject';
  if (status === 'deprecated') return '↓ Deprecate';
  return status;
}
