import React, { useState } from "react";
import { api, download, csvText } from "../api"; import { usePoll } from "../hooks";
import { Card, Async } from "../components";

export default function Reports() {
  const kinds = usePoll(api.reports, [], 0); const [kind, setKind] = useState("energy"); const [hours, setHours] = useState(24); const [room, setRoom] = useState("");
  const [prev, setPrev] = useState(null); const [msg, setMsg] = useState(""); const [busy, setBusy] = useState(false);
  const run = async (fn) => { setBusy(true); setMsg(""); try { await fn(); } catch (e) { setMsg(e.message); } setBusy(false); };
  const preview = () => run(async () => { const t = await csvText(kind, hours, room || undefined); setPrev(t.trim().split("\n").slice(0, 11).map((l) => l.split(","))); });
  return (<Async q={kinds}>{(ks) => (<Card title="Generate report (from database records)">
    <div className="row"><label>Report<select value={kind} onChange={(e) => { setKind(e.target.value); setPrev(null); }}>{ks.map((k) => <option key={k.kind} value={k.kind}>{k.title}</option>)}</select></label>
      <label>Period<select value={hours} onChange={(e) => setHours(+e.target.value)}><option value={24}>Daily (24 h)</option><option value={168}>Weekly (7 d)</option><option value={720}>Monthly (30 d)</option></select></label>
      <label>Room (optional)<input value={room} onChange={(e) => setRoom(e.target.value.replace(/\D/g, ""))} placeholder="e.g. 101" style={{ width: 100 }} /></label>
      <button className="btn alt" disabled={busy} onClick={preview}>Preview</button><button className="btn" disabled={busy} onClick={() => run(() => download(kind, "csv", hours, room || undefined))}>Download CSV</button>
      <button className="btn" disabled={busy} onClick={() => run(() => download(kind, "pdf", hours, room || undefined))}>Download PDF</button></div>
    {msg && <div className="banner err" role="alert">{msg}</div>}
    {prev && <div className="tw" style={{ marginTop: 12 }}><table><tbody>{prev.map((r, i) => i === 0 ? <tr key={i}>{r.map((c, j) => <th key={j}>{c}</th>)}</tr> : <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody></table><p className="muted">Showing first 10 rows. Room filter applies to relay and sensor reports; the period applies to energy and occupancy reports.</p></div>}
    <p className="muted">Reports include the summary, generation date and data tables. Charts are not embedded in the PDF in this version.</p></Card>)}</Async>);
}
