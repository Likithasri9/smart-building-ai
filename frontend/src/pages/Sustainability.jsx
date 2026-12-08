import React from "react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from "recharts";
import { api } from "../api"; import { usePoll } from "../hooks";
import { Card, KPI, Async, fmt } from "../components";

const KG_CO2_PER_TREE_YEAR = 21; // documented assumption: ~21 kg CO2 absorbed per mature tree per year (commonly cited estimate)
export default function Sustainability() {
  const a = usePoll(() => api.analytics(720, 1440), []); const st = usePoll(api.settings, [], 0);
  return (<Async q={a}>{(d) => { const ef = st.data ? st.data.emission_factor : 0.82; const s = d.summary; let cum = 0;
    const trend = d.history.map((x) => { cum += (x.baseline_kwh - x.optimized_kwh) * ef; return { t: new Date(x.t).toLocaleDateString(), co2: +cum.toFixed(4) }; });
    return (<><div className="banner info">All sustainability values are ESTIMATES: CO₂ avoided = energy saved × grid emission factor ({ef} kg CO₂/kWh, editable in Settings). Trees = CO₂ ÷ {KG_CO2_PER_TREE_YEAR} kg per tree-year (assumption).</div>
      <div className="grid g4"><KPI icon="⚡" value={`${fmt(s.saved_kwh)} kWh`} label="Total energy saved" /><KPI icon="🌍" value={`${fmt(s.co2_avoided_kg)} kg`} label="CO₂ avoided (estimate)" /><KPI icon="🌳" value={fmt(s.co2_avoided_kg / KG_CO2_PER_TREE_YEAR, 2)} label="Equivalent tree-years (estimate)" /><KPI icon="🏭" value={`${fmt(s.optimized_kwh * ef)} kg`} label="Emissions still produced (estimate)" /></div>
      <div className="grid e2"><Card title="Energy usage"><div className="stats"><div className="stat"><b>{fmt(s.baseline_kwh)} kWh</b><span>Baseline (always-on)</span></div><div className="stat"><b>{fmt(s.optimized_kwh)} kWh</b><span>With automation</span></div><div className="stat"><b>{fmt(s.saved_pct, 1)}%</b><span>Reduction</span></div></div>
        <p className="muted">Greenhouse-gas emissions: baseline {fmt(s.baseline_kwh * ef)} kg vs {fmt(s.optimized_kwh * ef)} kg with automation (CO₂ only, estimate).</p></Card>
        <Card title="Cumulative CO₂ avoided – last 30 days (kg, estimate)">{trend.length ? (<ResponsiveContainer width="100%" height={220}><AreaChart data={trend}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="t" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><Area dataKey="co2" stroke="#14b8a6" fill="#14b8a655" name="kg CO₂ avoided" /></AreaChart></ResponsiveContainer>) : <p className="muted">No data yet.</p>}</Card></div></>); }}</Async>);
}
