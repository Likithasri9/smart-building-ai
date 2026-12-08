import React from "react";
export const Card = ({ title, right, children, style }) => (
  <section className="card" style={style}>{(title || right) && <div className="row" style={{ marginBottom: 8 }}><h3 style={{ margin: 0, flex: 1 }}>{title}</h3>{right}</div>}{children}</section>);
export const KPI = ({ icon, value, label, tone }) => (
  <div className={`card k ${tone || ""}`}><i>{icon}</i><div><b>{value ?? "–"}</b><span>{label}</span></div></div>);
export const Switch = ({ on, onClick, label, disabled }) => (
  <button className={"sw" + (on ? " on" : "")} onClick={onClick} aria-label={label} aria-pressed={!!on} disabled={disabled} />);
export const Stat = ({ v, l }) => (<div className="stat"><b>{v ?? "–"}</b><span>{l}</span></div>);
export const fmt = (n, d = 2) => (n === null || n === undefined ? "–" : Number(n).toLocaleString(undefined, { maximumFractionDigits: d }));
export const when = (d) => (d ? d.toLocaleTimeString() : "–");

// Shows loading / error / stale-data states around a usePoll result.
export function Async({ q, children, empty }) {
  if (q.loading && !q.data) return <div className="card muted">Loading…</div>;
  if (!q.data) return <div className="banner err" role="alert">⚠ {q.error}<button className="btn sm" onClick={q.reload}>Retry</button></div>;
  return (<>
    {q.error && <div className="banner warn" role="alert">⚠ Backend unreachable – showing STALE data from {when(q.updated)}. ({q.error})</div>}
    {empty && empty(q.data) ? <div className="card muted">{empty(q.data)}</div> : children(q.data)}
  </>);
}
export const SimBanner = ({ rooms }) => {
  const src = [...new Set((rooms || []).map((r) => r.source).filter(Boolean))];
  if (!src.length) return null;
  const sim = src.some((s) => ["simulation", "wokwi", "wokwi_csv"].includes(s));
  return <div className={"banner " + (sim ? "info" : "ok")}>{sim ? "🧪 SIMULATED sensor data" : "Sensor data"} – sources: {src.join(", ")}. Not real building measurements unless the source is a real device.</div>;
};
export function Donut({ pct, label }) {
  const c = 2 * Math.PI * 15.9;
  return (<svg width="120" height="120" viewBox="0 0 42 42" role="img" aria-label={`${pct}% ${label}`}>
    <circle cx="21" cy="21" r="15.9" fill="none" stroke="#7fd3b5" strokeWidth="5" />
    <circle cx="21" cy="21" r="15.9" fill="none" stroke="#2f7df6" strokeWidth="5" strokeDasharray={`${(c * pct) / 100} ${c}`} transform="rotate(-90 21 21)" />
    <text x="21" y="22" textAnchor="middle" fontSize="8" fontWeight="700" fill="currentColor">{pct}%</text>
    <text x="21" y="28" textAnchor="middle" fontSize="3.6" fill="#64748b">{label}</text></svg>);
}
export const tileClass = (r) => (r.status === "no data" ? "n" : r.status === "stale" ? "d" : r.hvac_on === false ? "p" : r.occupied ? "o" : "u");
export const tileText = (r) => (r.status === "no data" ? "No data" : r.status === "stale" ? "Stale" : r.occupied === null ? "Unknown" : r.occupied ? "Occupied" : "Vacant");
export const RoomTile = ({ r, onClick }) => (
  <button className={`room ${tileClass(r)}`} onClick={() => onClick && onClick(r)}>
    <b>{r.id}</b><span style={{ textAlign: "right" }}>{r.temperature != null ? `🌡 ${fmt(r.temperature, 1)}°C` : ""}<br />{tileText(r)}{r.hvac_on === false ? " · relays OFF" : ""}</span></button>);
export const Legend = () => (<span className="leg">
  <span><i className="dot" style={{ background: "#2f7df6" }} />Occupied</span><span><i className="dot" style={{ background: "#14b8a6" }} />Vacant</span>
  <span><i className="dot" style={{ background: "#f59e0b" }} />Relays OFF</span><span><i className="dot" style={{ background: "#ef4444" }} />Stale</span><span><i className="dot" style={{ background: "#94a3b8" }} />No data</span></span>);
