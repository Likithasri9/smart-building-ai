import React, { useEffect, useState } from "react";
import { api, getKey, setKey } from "../api"; import { usePoll } from "../hooks";
import { Card, Async } from "../components";

const FIELDS = [["vacancy_limit_min", "Vacancy limit (minutes) – faculty rule: 10", 1], ["confidence_threshold", "Confidence threshold (0–1)", 0.05], ["min_on_s", "Safety delay: minimum ON time (s)", 10], ["light_w", "Lighting rated power per room (W)", 1],
  ["hvac_w", "HVAC rated power per room (W)", 10], ["emission_factor", "Grid emission factor (kg CO₂/kWh)", 0.01], ["tariff", "Electricity tariff (₹/kWh)", 0.1], ["stale_after_min", "Mark data stale after (minutes)", 1]];
export default function Settings() {
  const q = usePoll(api.settings, [], 0); const st = usePoll(api.status, [], 0); const [f, setF] = useState({}); const [key, setK] = useState(getKey()); const [msg, setMsg] = useState(null);
  useEffect(() => { if (q.data) setF(q.data); }, [q.data]);
  const save = async (e) => { e.preventDefault(); setMsg(null); try { const out = {}; FIELDS.forEach(([k]) => (out[k] = +f[k])); await api.saveSettings(out); setMsg({ ok: true, t: "Saved to the database." }); q.reload(); } catch (x) { setMsg({ ok: false, t: x.message + (/401/.test(x.message) ? " – enter the admin key below." : "") }); } };
  return (<div className="grid e2"><Async q={q}>{() => (<Card title="Automation, energy and carbon settings (stored in database)"><form onSubmit={save} className="grid" style={{ margin: 0 }}>
    {FIELDS.map(([k, l, s]) => <label key={k}>{l}<input type="number" step={s} required value={f[k] ?? ""} onChange={(e) => setF({ ...f, [k]: e.target.value })} /></label>)}
    <div className="row"><button className="btn">Save settings</button>{msg && <span className={msg.ok ? "ok" : "bad"}>{msg.t}</span>}</div></form></Card>)}</Async>
    <div><Card title="Admin access"><p className="muted">If the backend sets ADMIN_API_KEY, enter it here to change settings, override relays or pause automation. It is kept only in this browser tab's session storage and is never part of the built code.</p>
      <div className="row"><input type="password" value={key} onChange={(e) => setK(e.target.value)} placeholder="Admin API key" autoComplete="off" /><button className="btn" onClick={() => { setKey(key); setMsg({ ok: true, t: key ? "Key stored for this session." : "Key cleared." }); }}>Apply</button></div></Card>
      <Card title="System" style={{ marginTop: 12 }}><Async q={st}>{(s) => <p style={{ margin: 0 }}>API status: <b>{s.status}</b><br />Database backend: <b>{s.backend}</b><br />Model trained: <b>{String(s.model_trained)}</b><br />Demo mode: <b>{String(s.demo_mode)}</b></p>}</Async>
        <p className="muted">Building: Demo Building – 5 floors × 10 rooms (database/seed.sql). User accounts / Supabase login are not implemented yet; access control currently uses the optional admin key.</p></Card></div></div>);
}
