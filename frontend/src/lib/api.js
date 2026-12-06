const API_BASE = (import.meta.env.VITE_API_BASE || "").replace(/\/$/, "");

async function requestJson(path, { signal } = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { Accept: "application/json" },
    signal,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.detail || `Request failed (${response.status})`);
  }
  return payload;
}

export function getSentinelUniverse(options) {
  return requestJson("/api/sentinel/universe", options);
}

export function searchSentinelAssets(query, options) {
  return requestJson(`/api/sentinel/search?q=${encodeURIComponent(query)}`, options);
}

export function getSentinelAsset(mint, options) {
  return requestJson(`/api/sentinel/assets/${encodeURIComponent(mint)}`, options);
}
