
const BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export async function api(path, options = {}) {
  const response = await fetch(`${BASE}${path}`, options);

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = data.detail;

    throw new Error(
      typeof detail === 'string'
        ? detail
        : JSON.stringify(detail || `HTTP ${response.status}`)
    );
  }

  return data;
}

export const post = (path, payload) =>
  api(path, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload)
  });
