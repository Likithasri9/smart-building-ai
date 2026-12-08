import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, Tooltip, Legend as RLegend, CartesianGrid, ResponsiveContainer } from "recharts";
import { api } from "../api"; import { usePoll } from "../hooks";
import { Card, KPI, Switch, Stat, Async, Donut, RoomTile, Legend, SimBanner, fmt, when } from "../components";

export default function Dashboard() {
  const nav = useNavigate(); const [floor, setFloor] = useState(1); const [q, setQ] = useState(""); const [err, setErr] = useState("");
  const sum = usePoll(api.summary, []); const rooms = usePoll(api.rooms, []); const hist = usePoll(() => api.analytics(24, 60), []); const perf = usePoll(api.perf, [], 0);
  const toggle = async () => { try { setErr(""); await api.toggle(!sum.data.automation_enabled); sum.reload(); } catch (e) { setErr(e.message); } };
  return (<Async q={sum}>{(s) => { const e = s.energy; const live = s.live_rooms; const pct = live ? Math.round((s.occupied / live) * 100) : 0;
    const shown = (rooms.data || []).filter((r) => r.floor === floor && String(r.id).includes(q.trim()));
    const sel = perf.data && perf.data.results.find((x) => x.model === perf.data.selected);
    return (<>
      <SimBanner rooms={rooms.data} />
      <div className="grid g8">
        <KPI icon="🏢" value={s.floors} label="Floors" /><KPI icon="🚪" value={s.rooms} label="Rooms" /><KPI icon="📡" value={live} label="Live rooms" />
        <KPI icon="👥" value={s.occupied} label="Occupied" /><KPI icon="🧑‍🤝‍🧑" value={s.unoccupied} label="Vacant" />
        <KPI icon="⚡" value={`${fmt(e.saved_kwh)} kWh`} label="Energy saved" /><KPI icon="₹" value={fmt(e.cost_saved)} label="Cost saved (est.)" /><KPI icon="🌿" value={`${fmt(e.co2_avoided_kg)} kg`} label="CO₂ avoided (est.)" /></div>
      <div className="grid g4">
        <Card title="People Occupancy"><div className="row"><Donut pct={pct} label="Occupied" /><div><b>{s.occupied}</b> occupied<br /><b>{s.unoccupied}</b> vacant<br /><span className="muted">{s.stale_rooms} stale · {s.no_data_rooms} no data</span></div></div></Card>
        <Card title="Building Automation" right={<Switch on={s.automation_enabled} onClick={toggle} label="Toggle automation" />}>
          <p className={s.automation_enabled ? "ok" : "bad"} style={{ margin: 0 }}>{s.automation_enabled ? "Active – 10-minute vacancy rule" : "PAUSED – relays stay ON"}</p>
          <p className="muted" style={{ margin: "6px 0" }}>Lights ON: {s.lights_on} · HVAC ON: {s.hvac_on} · Relays OFF rooms: {s.rooms_vacant_over_limit}</p>{err && <div className="banner err">{err}</div>}
          <span className="muted">Updated {when(sum.updated)}</span></Card>
        <Card title="Energy (stored records)"><div className="stats"><Stat v={`${fmt(e.baseline_kwh)} kWh`} l="Always-on baseline" /><Stat v={`${fmt(e.optimized_kwh)} kWh`} l="With automation" /><Stat v={`${fmt(e.saved_pct, 1)}%`} l="Saved" /></div><p className="muted">{e.records} interval records · baseline computed from rated loads.</p></Card>
        <Card title="AI Model" right={<button className="btn sm alt" onClick={() => nav("/ai")}>Details</button>}>{perf.data ? (<><b>{perf.data.selected}</b><div className="muted">Trained on: {perf.data.data_source}</div>
          <div className="stats" style={{ marginTop: 8 }}><Stat v={fmt(sel.accuracy * 100, 1) + "%"} l="Accuracy (test)" /><Stat v={fmt(sel.false_empty_rate * 100, 1) + "%"} l="False-empty rate" /></div></>) : <span className="muted">{perf.error || "Loading…"}</span>}</Card></div>
      <div className="grid g2">
        <Card title={`Building Layout – Floor ${floor}`} right={<><Legend /><select value={floor} onChange={(e) => setFloor(+e.target.value)} aria-label="Floor">{[1, 2, 3, 4, 5].map((f) => <option key={f} value={f}>Floor {f}</option>)}</select>
          <input placeholder="Search room…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search room" /></>}>
          <div className="rooms">{shown.map((r) => <RoomTile key={r.id} r={r} onClick={() => nav(`/rooms?room=${r.id}`)} />)}</div></Card>
        <Card title="Power Consumption – last 24 h (kWh per hour)">{hist.data && hist.data.history.length ? (<ResponsiveContainer width="100%" height={260}><LineChart data={hist.data.history.map((h) => ({ ...h, t: new Date(h.t).getHours() + ":00" }))}>
          <CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="t" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><RLegend />
          <Line name="Always-on baseline (computed)" dataKey="baseline_kwh" stroke="#9aa5b5" dot={false} /><Line name="With automation (from relay states)" dataKey="optimized_kwh" stroke="#16a34a" dot={false} /></LineChart></ResponsiveContainer>)
          : <p className="muted">No energy records in the last 24 h. Send sensor readings (Wokwi, scripts/simulate_pipeline.py, or System Control → simulator).</p>}</Card></div>
    </>); }}</Async>);
}
