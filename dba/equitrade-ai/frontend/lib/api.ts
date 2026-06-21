const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function fetchJSON(path: string) {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

export async function postJSON(path: string, body: Record<string, unknown>) {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

export const api = {
  klines: (symbol: string, limit = 200) =>
    fetchJSON(`/api/market/klines?symbol=${symbol}&limit=${limit}`),
  latestSignals: () => fetchJSON("/api/signals/latest"),
  signalHistory: (symbol?: string, limit = 50) =>
    fetchJSON(`/api/signals/history?${symbol ? `symbol=${symbol}&` : ""}limit=${limit}`),
  portfolio: () => fetchJSON("/api/portfolio"),
  risk: () => fetchJSON("/api/risk"),
  backtest: (symbol: string) => fetchJSON(`/api/backtest?symbol=${symbol}`),
  audit: (limit = 100) => fetchJSON(`/api/audit?limit=${limit}`),
  generateSignal: (symbol: string) =>
    fetch(`${BASE}/api/signals/generate?symbol=${symbol}`, { method: "POST" }).then((r) => r.json()),
  health: () => fetchJSON("/api/health"),
};
