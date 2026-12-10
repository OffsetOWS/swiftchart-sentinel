const API_BASE = (import.meta.env.VITE_API_BASE || "").replace(/\/$/, "");

async function requestJson(path, { method = "GET", body, signal } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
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

export function getSignalResearch({ source = "sentinel", signalId = null, symbol = null, timeframe = "4h", exchange = "coingecko", mint = null } = {}, options = {}) {
  return requestJson("/api/research/signal", {
    method: "POST",
    body: {
      source,
      signal_id: signalId,
      symbol,
      timeframe,
      exchange,
      mint,
    },
    signal: options.signal,
  });
}
