"""Read-side queries for the API (rooms, dashboard summary, energy evaluation, history)."""
import json, os
from .pipeline_service import Pipeline, epoch
from .energy_service import schedule, evaluate

PERF = os.path.join(os.path.dirname(__file__), "..", "..", "models", "model_performance.json")

def model_performance():
    if not os.path.exists(PERF): return None
    with open(PERF) as f: return json.load(f)

class Store(Pipeline):
    def rooms(self, now, floor=None):
        s = self.settings(); rooms = self.repo.select("rooms", eq={"floor": floor} if floor else None, order="id", desc=False)
        pred = {p["room_id"]: p for p in self.repo.select("latest_predictions", limit=1000)}
        read = {r["room_id"]: r for r in self.repo.select("latest_readings", limit=1000)}
        st = {x["room_id"]: x for x in self.repo.select("automation_settings", limit=1000)}
        out = []
        for r in rooms:
            p, rd, a = pred.get(r["id"]), read.get(r["id"]), st.get(r["id"])
            age = (now - epoch(rd["ts"])) / 60 if rd else None
            status = "no data" if rd is None else "stale" if age > s["stale_after_min"] else "live"   # never present old data as live
            vac = 0.0 if not a or a["vacancy_since"] is None else round((now - a["vacancy_since"]) / 60, 2)
            out.append({"id": r["id"], "floor": r["floor"], "name": r["name"], "status": status, "age_min": None if age is None else round(age, 1),
                        "occupied": None if not p or p["occupied"] is None else bool(p["occupied"]), "confidence": p and p["confidence"],
                        "light_on": None if not a else bool(a["light_on"]), "hvac_on": None if not a else bool(a["hvac_on"]),
                        "manual": bool(a and a["manual_light"] is not None), "vacancy_minutes": vac,
                        "temperature": rd and rd["temperature"], "humidity": rd and rd["humidity"], "light": rd and rd["light"], "co2": rd and rd["co2"],
                        "pir": rd and rd["pir"], "source": rd and rd["source"]})
        return out

    def energy(self, source=None):
        s = self.settings(); rows = self.repo.select("energy_totals", eq={"source": source} if source else None, limit=5000)
        base = sum(r["baseline_kwh"] or 0 for r in rows); opt = sum(r["optimized_kwh"] or 0 for r in rows); saved = base - opt
        return {"baseline_kwh": round(base, 4), "optimized_kwh": round(opt, 4), "saved_kwh": round(saved, 4), "saved_pct": round(saved / base * 100, 2) if base else 0.0,
                "co2_avoided_kg": round(saved * s["emission_factor"], 4), "cost_saved": round(saved * s["tariff"], 2), "records": sum(r["n"] for r in rows), "source": source or "all"}

    def evaluation(self, days=7):
        s = self.settings()
        return {"stored_records": self.energy(),   # from persisted readings (baseline vs optimized per interval)
                "simulated_schedule": evaluate(schedule(days), light_w=s["light_w"], hvac_w=s["hvac_w"], ef=s["emission_factor"]),
                "notes": "stored_records come from Wokwi/ESP32/simulation readings in the database; simulated_schedule is a model-free 7-day schedule assumption."}

    def summary(self, now):
        rooms = self.rooms(now); live = [r for r in rooms if r["status"] == "live"]; perf = model_performance()
        sel = perf and next((x for x in perf["results"] if x["model"] == perf["selected"]), None)
        return {"rooms": len(rooms), "floors": len({r["floor"] for r in rooms}), "live_rooms": len(live), "stale_rooms": sum(r["status"] == "stale" for r in rooms),
                "no_data_rooms": sum(r["status"] == "no data" for r in rooms), "occupied": sum(1 for r in live if r["occupied"]), "unoccupied": sum(1 for r in live if r["occupied"] is False),
                "lights_on": sum(1 for r in rooms if r["light_on"]), "hvac_on": sum(1 for r in rooms if r["hvac_on"]), "rooms_vacant_over_limit": sum(1 for r in rooms if r["hvac_on"] is False),
                "automation_enabled": self.settings()["automation_enabled"], "energy": self.energy(),
                "model": perf and {"selected": perf["selected"], "data_source": perf["data_source"], "accuracy": sel and sel["accuracy"], "false_empty_rate": sel and sel["false_empty_rate"]},
                "backend": self.repo.kind}

    def readings(self, room_id=None, source=None, limit=100):
        eq = {k: v for k, v in (("room_id", room_id), ("source", source)) if v is not None}
        return self.repo.select("sensor_readings", eq=eq or None, order="ts", desc=True, limit=min(limit, 1000))
