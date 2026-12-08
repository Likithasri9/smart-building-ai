import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from "recharts";
import { api } from "../api"; import { usePoll } from "../hooks";
import { Card, Async, RoomTile, Legend, Stat, SimBanner, fmt } from "../components";

const FILTERS = { all: () => true, occupied: (r) => r.status === "live" && r.occupied, vacant: (r) => r.status === "live" && r.occupied === false, relays_off: (r) => r.hvac_on === false, manual: (r) => r.manual, stale: (r) => r.status === "stale", no_data: (r) => r.status === "no data" };

function Detail({ id, onClose }) {
  const d = usePoll(() => api.room(id), [id]);
  return (<div className="panel" role="dialog" aria-label={`Room ${id}`}><div className="row"><h3 style={{ flex: 1 }}>Room {id}</h3><button className="btn sm alt" onClick={onClose}>Close</button></div>
    <Async q={d}>{(r) => (<>
      <div className="stats"><Stat v={r.status} l="Data status" /><Stat v={r.occupied === null ? "–" : r.occupied ? "Occupied" : "Vacant"} l={`Prediction (${fmt(r.confidence ? r.confidence * 100 : null, 0)}% conf.)`} /><Stat v={`${fmt(r.vacancy_minutes, 1)} min`} l="Vacancy duration" />
        <Stat v={r.light_on === null ? "–" : r.light_on ? "ON" : "OFF"} l="Light relay" /><Stat v={r.hvac_on === null ? "–" : r.hvac_on ? "ON" : "OFF"} l="HVAC relay" /><Stat v={r.manual ? "Manual" : "Auto"} l="Mode" />
        <Stat v={fmt(r.temperature, 1) + " °C"} l="Temperature" /><Stat v={fmt(r.humidity, 1) + " %"} l="Humidity" /><Stat v={fmt(r.light, 0)} l="Light (proxy)" /><Stat v={fmt(r.co2, 0)} l="CO₂ (proxy ppm)" /><Stat v={r.pir ?? "–"} l="Motion (PIR)" /><Stat v={r.source || "–"} l="Source" /></div>
      <h3 style={{ marginTop: 14 }}>Recent readings (CO₂ proxy, light proxy)</h3>
      {r.history.length ? (<ResponsiveContainer width="100%" height={180}><LineChart data={[...r.history].reverse().map((h) => ({ t: new Date(h.ts).toLocaleTimeString(), co2: h.co2, light: h.light }))}><CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="t" fontSize={10} /><YAxis fontSize={10} /><Tooltip />
        <Line dataKey="co2" stroke="#2f7df6" dot={false} name="CO₂" /><Line dataKey="light" stroke="#f59e0b" dot={false} name="Light" /></LineChart></ResponsiveContainer>) : <p className="muted">No readings yet.</p>}
      <h3>Relay log</h3><div className="tw"><table><thead><tr><th>Time</th><th>Light</th><th>HVAC</th><th>Reason</th></tr></thead><tbody>
        {r.relay_log.map((l, i) => <tr key={i}><td>{new Date(l.ts).toLocaleString()}</td><td>{l.light_on ? "ON" : "OFF"}</td><td>{l.hvac_on ? "ON" : "OFF"}</td><td>{l.reason}</td></tr>)}</tbody></table></div>
      {!r.relay_log.length && <p className="muted">No relay changes yet.</p>}</>)}</Async></div>);
}

export default function Rooms() {
  const [sp, setSp] = useSearchParams(); const [floor, setFloor] = useState(0); const [flt, setFlt] = useState("all"); const [q, setQ] = useState("");
  const rooms = usePoll(api.rooms, []); const sel = sp.get("room");
  return (<Async q={rooms}>{(all) => { const shown = all.filter((r) => (!floor || r.floor === floor) && FILTERS[flt](r) && String(r.id).includes(q.trim()));
    return (<><SimBanner rooms={all} />
      <Card title={`Rooms (${shown.length} of ${all.length})`} right={<><Legend />
        <select value={floor} onChange={(e) => setFloor(+e.target.value)} aria-label="Floor"><option value={0}>All floors</option>{[1, 2, 3, 4, 5].map((f) => <option key={f} value={f}>Floor {f}</option>)}</select>
        <select value={flt} onChange={(e) => setFlt(e.target.value)} aria-label="Status filter">{Object.keys(FILTERS).map((k) => <option key={k} value={k}>{k.replace("_", " ")}</option>)}</select>
        <input placeholder="Search room…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search room" /></>}>
        {shown.length ? <div className="rooms">{shown.map((r) => <RoomTile key={r.id} r={r} onClick={() => setSp({ room: r.id })} />)}</div> : <p className="muted">No rooms match.</p>}</Card>
      <p className="muted">Adding/editing/deleting rooms is not implemented in this version – rooms are defined by database/seed.sql.</p>
      {sel && <Detail id={+sel} onClose={() => setSp({})} />}</>); }}</Async>);
}
