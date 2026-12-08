import React, { useEffect, useState } from "react";
import { NavLink, Route, Routes, Navigate } from "react-router-dom";
import { api } from "./api";
import { usePoll } from "./hooks";
import Dashboard from "./pages/Dashboard.jsx"; import Rooms from "./pages/Rooms.jsx"; import Predictions from "./pages/Predictions.jsx"; import Control from "./pages/Control.jsx";
import Analytics from "./pages/Analytics.jsx"; import Sustainability from "./pages/Sustainability.jsx"; import Reports from "./pages/Reports.jsx"; import Settings from "./pages/Settings.jsx";

const NAV = [["/", "Dashboard", Dashboard], ["/rooms", "Rooms", Rooms], ["/ai", "AI Predictions", Predictions], ["/control", "System Control", Control],
  ["/analytics", "Analytics", Analytics], ["/sustainability", "Sustainability", Sustainability], ["/reports", "Reports", Reports], ["/settings", "Settings", Settings]];

export default function App() {
  const st = usePoll(api.status, []);
  const [now, setNow] = useState(new Date()); const [theme, setTheme] = useState(localStorage.getItem("sb_theme") || "");
  useEffect(() => { const t = setInterval(() => setNow(new Date()), 1000); return () => clearInterval(t); }, []);
  useEffect(() => { if (theme) document.documentElement.dataset.theme = theme; else delete document.documentElement.dataset.theme; localStorage.setItem("sb_theme", theme); }, [theme]);
  const online = st.data && !st.error;
  return (<div className="shell">
    <aside><div className="brand"><b>Smart<br />Building AI</b><small>Intelligent Buildings.<br />Greener Tomorrow.</small></div>
      <nav>{NAV.map(([to, name]) => <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => (isActive ? "on" : "")}>{name}</NavLink>)}</nav>
      <div className="tag"><b>Save Energy<br />Save Planet</b></div></aside>
    <main>
      <header><h1>Smart Building AI</h1>
        <span className={"pill " + (online ? "" : "off")}>{online ? "● System Online" : "● Backend Offline"}</span>
        {online && <span className="hd">DB: <b>{st.data.backend}</b>{st.data.demo_mode ? " · demo mode" : ""}{!st.data.model_trained ? " · MODEL NOT TRAINED" : ""}</span>}
        <span className="sp" /><button className="btn sm" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label="Toggle theme">{theme === "dark" ? "☀ Light" : "🌙 Dark"}</button>
        <div className="hd"><b>{now.toLocaleString()}</b>Local time</div></header>
      <Routes>{NAV.map(([to, , C]) => <Route key={to} path={to} element={<C />} />)}<Route path="*" element={<Navigate to="/" />} /></Routes>
    </main></div>);
}
