"""Sensor -> cleaning/features -> model -> vacancy controller -> relay state -> database.
STATELESS between calls: history and controller state are reloaded from the database, so restarts lose nothing."""
import os, joblib, numpy as np, pandas as pd
from datetime import datetime, timezone
from ..ml.preprocessing import process, raw_to_proxy
from .automation_service import VacancyController

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "models", "occupancy_model.joblib")
DEFAULTS = {"vacancy_limit_min": 10.0, "confidence_threshold": 0.6, "min_on_s": 120.0, "light_w": 120.0, "hvac_w": 1500.0,
            "emission_factor": 0.82, "tariff": 8.0, "automation_enabled": True, "stale_after_min": 5.0}
_m = None

def get_model():
    global _m
    if _m is None: _m = joblib.load(MODEL_PATH)
    return _m

def iso(ts): return datetime.fromtimestamp(ts, timezone.utc).isoformat()
def epoch(s):
    """ISO string -> epoch seconds. Naive strings are treated as UTC."""
    d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return (d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d).timestamp()

class RoomNotFound(Exception): pass
class OutOfOrder(Exception): pass

class Pipeline:
    def __init__(self, repo): self.repo = repo

    def settings(self):
        s = dict(DEFAULTS)
        for r in self.repo.select("system_settings"):
            d = DEFAULTS.get(r["key"])
            s[r["key"]] = (str(r["value"]).lower() == "true") if isinstance(d, bool) else float(r["value"]) if d is not None else r["value"]
        return s

    def set_settings(self, upd):
        for k, v in upd.items():
            if k not in DEFAULTS: raise KeyError(k)
            self.repo.upsert("system_settings", {"key": k, "value": str(v).lower() if isinstance(v, bool) else str(v)}, "key")
        return self.settings()

    def controller(self, room_id, s):
        st = (self.repo.select("automation_settings", eq={"room_id": room_id}) or [None])[0]
        c = VacancyController(vacancy_limit_min=s["vacancy_limit_min"], min_on_s=s["min_on_s"], conf_threshold=s["confidence_threshold"], auto_enabled=s["automation_enabled"])
        if st:
            c.vacant_since, c.last_on_ts, c.light, c.hvac = st["vacancy_since"], st["last_on_ts"] or 0.0, bool(st["light_on"]), bool(st["hvac_on"])
            if st["manual_light"] is not None: c.manual = {"light": bool(st["manual_light"]), "hvac": bool(st["manual_hvac"])}
        return c

    def save_state(self, room_id, c, now):
        m = c.manual
        self.repo.upsert("automation_settings", {"room_id": room_id, "vacancy_since": c.vacant_since, "last_on_ts": c.last_on_ts, "light_on": c.light, "hvac_on": c.hvac,
                         "manual_light": None if m is None else m["light"], "manual_hvac": None if m is None else m["hvac"], "updated_at": iso(now)}, "room_id")

    def _log(self, room_id, c, source):
        for e in c.log:
            self.repo.insert("appliance_logs", {"room_id": room_id, "ts": iso(e["ts"]), "light_on": e["light"], "hvac_on": e["hvac"], "reason": e["reason"],
                             "vacancy_minutes": round(0.0 if c.vacant_since is None else (e["ts"] - c.vacant_since) / 60, 2), "source": source})

    def loads(self, room_id):
        s = self.settings(); a = {r["type"]: r["rated_w"] for r in self.repo.select("appliances", eq={"room_id": room_id})}
        return a.get("light", s["light_w"]), a.get("hvac", s["hvac_w"])

    def ingest(self, room_id, r, now):
        """r: temperature, humidity, ldr_raw, gas_raw, pir, source. now: epoch seconds (server clock, or supplied for replay/simulation)."""
        if not self.repo.select("rooms", eq={"id": room_id}): raise RoomNotFound(room_id)
        src = r.get("source", "wokwi"); s = self.settings()
        hist = self.repo.select("sensor_readings", eq={"room_id": room_id}, order="ts", desc=True, limit=29)[::-1]
        last_ts = epoch(hist[-1]["ts"]) if hist else None
        if last_ts is not None and now <= last_ts: raise OutOfOrder(f"timestamp not after last reading ({iso(last_ts)})")
        if "ldr_raw" in r and "gas_raw" in r: light, co2 = (float(x) for x in raw_to_proxy(r["ldr_raw"], r["gas_raw"]))
        else: light, co2 = r.get("light"), r.get("co2")
        rows = [{"date": datetime.fromtimestamp(epoch(h["ts"]), timezone.utc).replace(tzinfo=None), "Temperature": h["temperature"], "Humidity": h["humidity"], "Light": h["light"], "CO2": h["co2"]} for h in hist]
        newdate = datetime.fromtimestamp(now, timezone.utc).replace(tzinfo=None)
        rows.append({"date": newdate, "Temperature": r.get("temperature"), "Humidity": r.get("humidity"), "Light": light, "CO2": co2})
        feats = process(pd.DataFrame(rows))
        ok = len(feats) > 0 and feats.index[-1] == newdate                    # newest sample survived cleaning
        c = self.controller(room_id, s); prev = (c.light, c.hvac)
        if not ok: out = {"sensor_ok": False, "occupied": None, "confidence": None, "model": None, "trained_on": None}; c.update(now, True, 1.0, sensor_ok=False)
        else:
            m = get_model(); p = float(m["pipeline"].predict_proba(feats[m["features"]].iloc[[-1]])[0, 1]); occ = p >= m["threshold"]
            conf = p if occ else 1 - p; c.update(now, bool(occ), conf)
            out = {"sensor_ok": True, "occupied": bool(occ), "confidence": round(conf, 4), "model": m["name"], "trained_on": m["source"]}
        # ---- persist ----
        self.repo.insert("sensor_readings", {"room_id": room_id, "ts": iso(now), "temperature": r.get("temperature"), "humidity": r.get("humidity"), "light": light, "co2": co2,
                         "ldr_raw": r.get("ldr_raw"), "gas_raw": r.get("gas_raw"), "pir": r.get("pir"), "source": src})
        self.repo.insert("occupancy_predictions", {"room_id": room_id, "ts": iso(now), "occupied": out["occupied"], "confidence": out["confidence"], "model_name": out["model"],
                         "trained_on": out["trained_on"], "source": src, "sensor_ok": out["sensor_ok"]})
        self._log(room_id, c, src); self.save_state(room_id, c, now)
        dt_min = min((now - last_ts) / 60, 5.0) if last_ts else 1.0           # interval governed by the PREVIOUS relay state, capped at 5 min
        lw, hw = self.loads(room_id)
        self.repo.insert("energy_records", {"room_id": room_id, "ts": iso(now), "interval_min": round(dt_min, 3), "baseline_kwh": (lw + hw) * dt_min / 60 / 1000,
                         "optimized_kwh": (lw * prev[0] + hw * prev[1]) * dt_min / 60 / 1000, "source": src,
                         "light_kwh": lw * prev[0] * dt_min / 60 / 1000, "hvac_kwh": hw * prev[1] * dt_min / 60 / 1000})
        self.repo.upsert("device_status", {"room_id": room_id, "device_id": f"esp32-{room_id}", "source": src, "last_seen": iso(now), "status": "online"}, "room_id")
        return {**out, **c.state(now), "relay_changed": len(c.log) > 0, "source": src, "ts": iso(now)}

    def override(self, room_id, light, hvac, clear, now):
        if not self.repo.select("rooms", eq={"id": room_id}): raise RoomNotFound(room_id)
        c = self.controller(room_id, self.settings())
        if clear: c.manual = None; c.log.append({"ts": now, "light": c.light, "hvac": c.hvac, "reason": "manual override cleared"})
        else: c.manual = {"light": light, "hvac": hvac}; c.update(now, True, 1.0)
        self._log(room_id, c, "api"); self.save_state(room_id, c, now); return c.state(now)
