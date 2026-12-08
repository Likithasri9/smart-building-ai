import React, { useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend as RLegend, CartesianGrid, ResponsiveContainer } from "recharts";
import { api } from "../api"; import { usePoll } from "../hooks";
import { Card, Async, Stat, fmt } from "../components";

function Confusion({ m }) { const [[tn, fp], [fn, tp]] = m; const c = (v, bad) => ({ background: bad ? "var(--dis)" : "var(--un)", textAlign: "center", fontWeight: 700 });
  return (<table style={{ width: "auto" }}><thead><tr><th></th><th>Pred. empty</th><th>Pred. occupied</th></tr></thead><tbody>
    <tr><th>Actually empty</th><td style={c(tn)}>{tn}</td><td style={c(fp, true)}>{fp}</td></tr><tr><th>Actually occupied</th><td style={c(fn, true)}>{fn} (false-empty)</td><td style={c(tp)}>{tp}</td></tr></tbody></table>); }

export default function Predictions() {
  const perf = usePoll(api.perf, [], 0); const rooms = usePoll(api.rooms, []);
  const [f, setF] = useState({ temperature: 21, humidity: 27, light: 450, co2: 800 }); const [res, setRes] = useState(null); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const go = async (e) => { e.preventDefault(); setBusy(true); setErr(""); try { setRes(await api.predict({ temperature: +f.temperature, humidity: +f.humidity, light: +f.light, co2: +f.co2 })); } catch (x) { setErr(x.message); setRes(null); } setBusy(false); };
  const synth = perf.data && /synthetic/i.test(perf.data.data_source);
  return (<>
    <Async q={perf}>{(p) => (<>
      <div className={"banner " + (synth ? "warn" : "ok")}>{synth ? "⚠ The loaded model was trained on SYNTHETIC data. These scores only prove the pipeline runs – retrain on the UCI dataset (357) before reporting accuracy." : `Model trained on: ${p.data_source}`}</div>
      <div className="grid e2"><Card title="Model comparison (held-out test set)"><div className="tw"><table><thead><tr><th>Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th><th>False-empty</th><th>≥95%</th></tr></thead><tbody>
        {p.results.map((r) => <tr key={r.model} style={r.model === p.selected ? { fontWeight: 700 } : {}}><td>{r.model}{r.model === p.selected ? " ✔ selected" : ""}</td><td>{fmt(r.accuracy * 100, 2)}%</td><td>{fmt(r.precision * 100, 2)}%</td><td>{fmt(r.recall * 100, 2)}%</td><td>{fmt(r.f1 * 100, 2)}%</td><td>{fmt(r.false_empty_rate * 100, 2)}%</td><td>{r.meets_95pct_accuracy ? "yes" : "no"}</td></tr>)}</tbody></table></div>
        <p className="muted">Test rows: {p.test_rows} · Train rows: {p.train_rows}. False-empty = occupied minutes predicted empty (lower is better).</p></Card>
        <Card title="Metrics chart"><ResponsiveContainer width="100%" height={230}><BarChart data={p.results.map((r) => ({ model: r.model, Accuracy: +(r.accuracy * 100).toFixed(2), Recall: +(r.recall * 100).toFixed(2), F1: +(r.f1 * 100).toFixed(2) }))}>
          <CartesianGrid strokeDasharray="3 3" opacity={0.3} /><XAxis dataKey="model" fontSize={11} /><YAxis domain={[0, 100]} fontSize={11} /><Tooltip /><RLegend /><Bar dataKey="Accuracy" fill="#2f7df6" /><Bar dataKey="Recall" fill="#14b8a6" /><Bar dataKey="F1" fill="#f59e0b" /></BarChart></ResponsiveContainer></Card></div>
      <div className="grid e2">{p.results.map((r) => <Card key={r.model} title={`Confusion matrix – ${r.model} (threshold ${r.threshold})`}><Confusion m={r.confusion_matrix} /></Card>)}</div></>)}</Async>
    <div className="grid e2"><Card title="Predict occupancy (single reading)"><form onSubmit={go} className="row">
      {[["temperature", "Temperature °C"], ["humidity", "Humidity %"], ["light", "Light"], ["co2", "CO₂ ppm"]].map(([k, l]) => <label key={k}>{l}<input type="number" step="any" required value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} /></label>)}
      <button className="btn" disabled={busy}>{busy ? "…" : "Predict Occupancy"}</button></form>
      <p className="muted">Single readings have no history, so rolling/slope features equal the current values; the live pipeline (sensor → API) is more accurate.</p>
      {err && <div className="banner err">{err}</div>}
      {res && <div className="stats"><Stat v={res.occupied ? "Occupied" : "Vacant"} l="Prediction" /><Stat v={fmt(res.confidence * 100, 1) + "%"} l="Confidence" /><Stat v={res.model} l="Model" /><Stat v={new Date(res.timestamp).toLocaleTimeString()} l="Timestamp" /></div>}</Card>
      <Card title="Room-wise predictions (live pipeline)"><div className="tw" style={{ maxHeight: 280 }}><Async q={rooms}>{(rs) => (<table><thead><tr><th>Room</th><th>Prediction</th><th>Conf.</th><th>Data</th></tr></thead><tbody>
        {rs.filter((r) => r.status !== "no data").map((r) => <tr key={r.id}><td>{r.id}</td><td>{r.occupied === null ? "–" : r.occupied ? "Occupied" : "Vacant"}</td><td>{fmt(r.confidence ? r.confidence * 100 : null, 0)}%</td><td>{r.status}</td></tr>)}</tbody></table>)}</Async></div></Card></div></>);
}
