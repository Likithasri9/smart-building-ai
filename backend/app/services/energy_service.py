"""Baseline vs optimized energy on the IDENTICAL occupancy schedule and loads.
Energy (kWh) = Power (W) x ON minutes / 60 / 1000.  CO2 avoided = kWh saved x grid emission factor."""
import numpy as np
from .automation_service import VacancyController

def schedule(days=7, seed=3):
    """Simulated occupancy per minute: weekday office use 08-18 with random 20-60 min absences. SIMULATED assumption."""
    r = np.random.default_rng(seed); n = days * 1440; occ = np.zeros(n, int)
    for d in range(days):
        if d % 7 in (5, 6): continue
        occ[d * 1440 + 480: d * 1440 + 1080] = 1
        for _ in range(3):
            s = d * 1440 + int(r.integers(500, 1000)); occ[s: s + int(r.integers(20, 60))] = 0
    return occ

def evaluate(occ, pred=None, conf=None, light_w=120.0, hvac_w=1500.0, ef=0.82, ctrl_kwargs=None):
    """occ: true schedule. pred: occupancy the controller SEES (default = occ, a perfect detector; pass model output for realism)."""
    pred = occ if pred is None else pred
    c = VacancyController(**(ctrl_kwargs or {})); light_min = hvac_min = occupied_hvac_off = 0
    for i, p in enumerate(pred):
        s = c.update(i * 60.0, bool(p), 1.0 if conf is None else float(conf[i]))
        light_min += s["light"]; hvac_min += s["hvac"]
        occupied_hvac_off += int(occ[i] == 1 and not s["hvac"])      # comfort penalty: occupied but HVAC off
    n = len(occ)
    base = (light_w + hvac_w) * n / 60 / 1000                         # always-on baseline
    opt = (light_w * light_min + hvac_w * hvac_min) / 60 / 1000
    saved = base - opt
    return {"baseline_kwh": round(base, 3), "optimized_kwh": round(opt, 3), "saved_kwh": round(saved, 3),
            "saved_pct": round(saved / base * 100, 2), "co2_avoided_kg": round(saved * ef, 3),
            "occupied_minutes_hvac_off": occupied_hvac_off, "relay_switches": len(c.log), "simulated": True,
            "meets_20pct_target": bool(saved / base >= .20)}
