import React, { useState } from "react";
import { LineChart, Line, AreaChart, Area, BarChart, Bar, XAxis, YAxis, Tooltip, Legend as RLegend, CartesianGrid, ResponsiveContainer } from "recharts";
import { api } from "../api"; import { usePoll } from "../hooks";
import { Card, KPI, Async, SimBanner, fmt } from "../components";

const RANGES = { "Last 24 h (hourly)": [24, 60], "Last 7 days (daily)": [168, 1440], "Last 30 days (daily)": [720, 1440] };
export default function Analytics() {
  const [rk, setRk] = useState("Last 24 h (hourly)"); const [h, b] = RANGES[rk];
  const a = usePoll(() => api.analytics(h, b), [h, b]); const o = usePoll(() => api.occupancy(h, b), [h, b]); const st = usePoll(api.settings, [], 0); const rooms = usePoll(api.rooms, []);
  const lab = (t) => { const d = new Date(t); return b >= 1440 ? d.toLocaleDateString() : d.getHours() + ":00"; };
  return (<><SimBanner rooms={rooms.data} /><div className="row" style={{ marginTop: 10 }}><label>Range<select value={rk} onChange={(e) => setRk(e.target.value)}>{Object.keys(RANGES).map((k) => <option key={k}>{k}</option>)}</select></label></div>
    <Async q={a}>{(d) => { const hist = d.history; const base = hist.reduce((s, x) => s + x.baseline_kwh, 0), opt = hist.reduce((s, x) => s + x.optimized_kwh, 0), saved = base - opt; const tariff = st.data ? st.data.tariff : 0;
      const peak = hist.reduce((m, x) => (x.baseline_kwh > m.baseline_kwh ? x : m), { baseline_kwh: 0 });
      return (<>
        <div className="grid g8" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(150px,1fr))" }}><KPI icon="🔌" value={`${fmt(base)} kWh`} label="Baseline (always-on)" /><KPI icon="⚡" value={`${fmt(opt)} kWh`} label="With automation" /><KPI icon="💚" value={`${fmt(saved)} kWh`} label="Saved" />
          <KPI icon="📉" value={`${base ? fmt((saved / base) * 100, 1) : 0}%`} label="Saving %" /><KPI icon="₹" value={fmt(opt * tariff)} label={`Cost @ ₹${tariff}/kWh`} /><KPI icon="📈" value={peak.t ? lab(peak.t) : "–"} label="Peak baseline period" /></div>
        {!hist.length ? <div className="card muted" style={{ marginTop: 12 }}>No energy records in this range yet.</div> : (<div className="grid e2">
          <Card title="Normal vs optimized consumption (kWh)"><ResponsiveContainer width="100%" height={260}><LineChart data={hist.map((x) => ({ ...x, t: lab(x.t) }))}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="t" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><RLegend />
            <Line name="Baseline (computed)" dataKey="baseline_kwh" stroke="#9aa5b5" dot={false} /><Line name="With automation" dataKey="optimized_kwh" stroke="#16a34a" dot={false} /></LineChart></ResponsiveContainer></Card>
          <Card title="Occupancy trend (% of predictions occupied)">{o.data && o.data.length ? (<ResponsiveContainer width="100%" height={260}><AreaChart data={o.data.map((x) => ({ ...x, t: lab(x.t) }))}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="t" fontSize={11} /><YAxis domain={[0, 100]} fontSize={11} /><Tooltip /><Area dataKey="occupied_pct" name="Occupied %" stroke="#2f7df6" fill="#2f7df655" /></AreaChart></ResponsiveContainer>) : <p className="muted">No predictions in range.</p>}</Card>
          <Card title="Floor-wise consumption (kWh, all time)"><ResponsiveContainer width="100%" height={240}><BarChart data={d.breakdown.by_floor.map((x) => ({ ...x, name: "Floor " + x.floor }))}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="name" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><RLegend /><Bar dataKey="baseline_kwh" name="Baseline" fill="#9aa5b5" /><Bar dataKey="optimized_kwh" name="Optimized" fill="#16a34a" /></BarChart></ResponsiveContainer></Card>
          <Card title="Appliance-wise (kWh; baseline split is an estimate by rated load)"><ResponsiveContainer width="100%" height={240}><BarChart data={d.breakdown.by_appliance}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="appliance" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><RLegend /><Bar dataKey="baseline_kwh" name="Baseline (est.)" fill="#9aa5b5" /><Bar dataKey="optimized_kwh" name="Optimized (measured by relay state)" fill="#2f7df6" /></BarChart></ResponsiveContainer></Card>
          <Card title="Room-wise consumption (kWh, all time)"><ResponsiveContainer width="100%" height={240}><BarChart data={d.breakdown.by_room.map((x) => ({ ...x, name: String(x.room_id) }))}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="name" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><RLegend /><Bar dataKey="baseline_kwh" name="Baseline" fill="#9aa5b5" /><Bar dataKey="optimized_kwh" name="Optimized" fill="#16a34a" /></BarChart></ResponsiveContainer></Card></div>)}</>); }}</Async></>);
}
