import React, { useState } from "react";
import { api } from "../api"; import { usePoll } from "../hooks";
import { Card, Async, Switch, fmt, tileText } from "../components";

const OCC = { temperature: 22, humidity: 28, ldr_raw: 1100, gas_raw: 1400, pir: 1 }, EMPTY = { temperature: 20.5, humidity: 27, ldr_raw: 60, gas_raw: 100, pir: 0 };

function Simulator({ rooms, onDone }) {
  const [room, setRoom] = useState(101); const [msg, setMsg] = useState(""); const [busy, setBusy] = useState(false);
  const run = async (base, n, label) => {
    setBusy(true); setMsg("");
    try {
      const d = await api.room(room); const last = d.history[0] ? new Date(d.history[0].ts).getTime() : Date.now() - n * 60000; let out;
      for (let i = 1; i <= n; i++) out = await api.reading({ ...base, room_id: room, source: "simulation", timestamp: new Date(last + i * 60000).toISOString() });  // 1 simulated minute per reading
      setMsg(`${label}: ${n} simulated minute(s) sent → predicted ${out.occupied === null ? "sensor fault" : out.occupied ? "occupied" : "vacant"}, vacancy ${fmt(out.vacancy_minutes, 1)} min, light ${out.light ? "ON" : "OFF"}, HVAC ${out.hvac ? "ON" : "OFF"}.`); onDone();
    } catch (e) { setMsg("Error: " + e.message); } setBusy(false);
  };
  return (<Card title="🧪 Simulator (SIMULATED readings through the real pipeline)">
    <div className="row"><label>Room<select value={room} onChange={(e) => setRoom(+e.target.value)}>{rooms.map((r) => <option key={r.id}>{r.id}</option>)}</select></label>
      <button className="btn" disabled={busy} onClick={() => run(OCC, 1, "Person enters")}>Person enters (1 min)</button>
      <button className="btn alt" disabled={busy} onClick={() => run(EMPTY, 1, "Room empty")}>Empty (1 min)</button>
      <button className="btn warn" disabled={busy} onClick={() => run(EMPTY, 12, "Fast-forward")}>Fast-forward 12 empty minutes</button></div>
    {msg && <p>{msg}</p>}<p className="muted">Readings are time-stamped one minute apart after the room's last reading, so the real 10-minute vacancy rule is exercised without waiting. No physical device is switched.</p></Card>);
}

export default function Control() {
  const rooms = usePoll(api.rooms, []); const sum = usePoll(api.summary, []); const logs = usePoll(() => api.relayLogs(30), []);
  const [floor, setFloor] = useState(1); const [err, setErr] = useState(""); const refresh = () => { rooms.reload(); sum.reload(); logs.reload(); };
  const act = async (fn) => { try { setErr(""); await fn(); refresh(); } catch (e) { setErr(e.message); } };
  return (<>
    <Async q={sum}>{(s) => (<Card title="Global automation" right={<Switch on={s.automation_enabled} label="Global automation" onClick={() => act(() => api.toggle(!s.automation_enabled))} />}>
      <span className={s.automation_enabled ? "ok" : "bad"}>{s.automation_enabled ? "AUTOMATIC: vacant > 10 min (confident) → lights + HVAC relays OFF; re-detection → ON" : "AUTOMATION PAUSED: all relays held ON"}</span>
      <p className="muted">Manual override per room below. Emergency: use "Force ON" for any room, or pause automation globally. Relay actuation is simulated in software (and in Wokwi) – no real appliances are controlled.</p></Card>)}</Async>
    {err && <div className="banner err" role="alert">{err} {/401/.test(err) && "→ enter the admin key in Settings."}</div>}
    <Async q={rooms}>{(all) => (<>
      <div className="grid g2"><Card title="Room relays" right={<select value={floor} onChange={(e) => setFloor(+e.target.value)} aria-label="Floor">{[1, 2, 3, 4, 5].map((f) => <option key={f} value={f}>Floor {f}</option>)}</select>}>
        <div className="tw"><table><thead><tr><th>Room</th><th>Occupancy</th><th>Vacant (min)</th><th>Light</th><th>HVAC</th><th>Mode</th><th>Control</th></tr></thead><tbody>
          {all.filter((r) => r.floor === floor).map((r) => (<tr key={r.id}><td><b>{r.id}</b></td><td>{tileText(r)}</td><td>{fmt(r.vacancy_minutes, 1)}</td><td>{r.light_on === null ? "–" : r.light_on ? "ON" : "OFF"}</td><td>{r.hvac_on === null ? "–" : r.hvac_on ? "ON" : "OFF"}</td><td>{r.manual ? "Manual" : "Auto"}</td>
            <td><button className="btn sm" onClick={() => act(() => api.override({ room_id: r.id, light: true, hvac: true }))}>Force ON</button>{" "}
              <button className="btn sm warn" onClick={() => act(() => api.override({ room_id: r.id, light: false, hvac: false }))}>Force OFF</button>{" "}
              <button className="btn sm alt" disabled={!r.manual} onClick={() => act(() => api.override({ room_id: r.id, clear: true }))}>Auto</button></td></tr>))}</tbody></table></div></Card>
        <Simulator rooms={all} onDone={refresh} /></div>
      <Card title="Relay state log (latest 30)"><Async q={logs} empty={(l) => (l.length ? "" : "No relay changes recorded yet.")}>{(l) => (<div className="tw"><table><thead><tr><th>Time</th><th>Room</th><th>Light</th><th>HVAC</th><th>Reason</th><th>Source</th></tr></thead><tbody>
        {l.map((x, i) => <tr key={i}><td>{new Date(x.ts).toLocaleString()}</td><td>{x.room_id}</td><td>{x.light_on ? "ON" : "OFF"}</td><td>{x.hvac_on ? "ON" : "OFF"}</td><td>{x.reason}</td><td>{x.source}</td></tr>)}</tbody></table></div>)}</Async></Card></>)}</Async></>);
}
