// Central API client. Base URL comes from VITE_API_BASE_URL (never hardcoded). The optional admin key is typed by the user
// in Settings and kept only in sessionStorage - it is NOT part of the built code.
const BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
export const REFRESH_MS = Number(import.meta.env.VITE_REFRESH_MS) || 10000;
export const getKey = () => sessionStorage.getItem("sb_admin_key") || "";
export const setKey = (k) => (k ? sessionStorage.setItem("sb_admin_key", k) : sessionStorage.removeItem("sb_admin_key"));

async function req(path, opts = {}) {
  const headers = { "Content-Type": "application/json", ...(getKey() ? { "X-API-Key": getKey() } : {}) };
  let res;
  try { res = await fetch(BASE + path, { ...opts, headers }); }
  catch { throw new Error("Cannot reach the backend. Is the API running and VITE_API_BASE_URL correct?"); }
  if (!res.ok) {
    let d = res.statusText; try { const j = await res.json(); d = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch {}
    throw new Error(`${res.status}: ${d}`);
  }
  return opts.raw ? res : res.json();
}
const post = (p, b) => req(p, { method: "POST", body: JSON.stringify(b) });
export const api = {
  status: () => req("/api/status"),
  summary: () => req("/api/dashboard/summary"),
  rooms: () => req("/api/rooms"),
  room: (id) => req(`/api/rooms/${id}`),
  perf: () => req("/api/ai/model-performance"),
  predict: (b) => post("/api/ai/predict-occupancy", b),
  evaluation: () => req("/api/energy/evaluation"),
  analytics: (hours, bucket) => req(`/api/analytics/energy?hours=${hours}&bucket_min=${bucket}`),
  occupancy: (hours, bucket) => req(`/api/analytics/occupancy?hours=${hours}&bucket_min=${bucket}`),
  relayLogs: (limit = 30) => req(`/api/relays/logs?limit=${limit}`),
  override: (b) => post("/api/relays/override", b),
  toggle: (enabled) => post("/api/automation/toggle", { enabled }),
  settings: () => req("/api/settings"),
  saveSettings: (b) => req("/api/settings", { method: "PUT", body: JSON.stringify(b) }),
  reports: () => req("/api/reports"),
  reading: (b) => post("/api/sensors/readings", b),
};
export async function download(kind, fmt, hours, roomId) {
  const q = `kind=${kind}&hours=${hours}` + (roomId ? `&room_id=${roomId}` : "");
  const res = await req(`/api/reports/export/${fmt}?${q}`, { raw: true });
  const blob = await res.blob(); const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = `${kind}_report.${fmt}`; a.click(); URL.revokeObjectURL(a.href);
}
export async function csvText(kind, hours, roomId) {
  const res = await req(`/api/reports/export/csv?kind=${kind}&hours=${hours}` + (roomId ? `&room_id=${roomId}` : ""), { raw: true });
  return res.text();
}
