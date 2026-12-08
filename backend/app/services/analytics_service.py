"""Aggregations for the Analytics / Sustainability pages. All numbers come from stored records."""
from .pipeline_service import epoch, iso

def _bucket(ts, size_s): return int(epoch(ts) // size_s) * size_s

def energy_history(store, now, hours=24, bucket_min=60):
    size = int(bucket_min * 60); since = iso(now - hours * 3600)
    rows = store.repo.select("energy_records", order="ts", desc=False, limit=50000, gte=("ts", since)); agg = {}
    for r in rows:
        b = agg.setdefault(_bucket(r["ts"], size), {"baseline_kwh": 0.0, "optimized_kwh": 0.0, "n": 0})
        b["baseline_kwh"] += r["baseline_kwh"] or 0; b["optimized_kwh"] += r["optimized_kwh"] or 0; b["n"] += 1
    return [{"t": iso(k), **{x: round(y, 5) if isinstance(y, float) else y for x, y in v.items()}} for k, v in sorted(agg.items())]

def energy_breakdown(store):
    s = store.settings(); floors = {r["id"]: r["floor"] for r in store.repo.select("rooms", limit=1000)}
    tot = store.repo.select("energy_totals", limit=5000); by_room, by_floor = {}, {}
    for r in tot:
        for d, k in ((by_room, r["room_id"]), (by_floor, floors.get(r["room_id"]))):
            x = d.setdefault(k, {"baseline_kwh": 0.0, "optimized_kwh": 0.0}); x["baseline_kwh"] += r["baseline_kwh"] or 0; x["optimized_kwh"] += r["optimized_kwh"] or 0
    light = sum(r.get("light_kwh") or 0 for r in tot); hvac = sum(r.get("hvac_kwh") or 0 for r in tot); base = sum(r["baseline_kwh"] or 0 for r in tot)
    share = s["light_w"] / (s["light_w"] + s["hvac_w"])           # baseline split by rated load (estimate)
    return {"by_room": [{"room_id": k, **{a: round(b, 5) for a, b in v.items()}} for k, v in sorted(by_room.items())],
            "by_floor": [{"floor": k, **{a: round(b, 5) for a, b in v.items()}} for k, v in sorted(by_floor.items())],
            "by_appliance": [{"appliance": "Lighting", "optimized_kwh": round(light, 5), "baseline_kwh": round(base * share, 5)},
                             {"appliance": "HVAC", "optimized_kwh": round(hvac, 5), "baseline_kwh": round(base * (1 - share), 5)}]}

def occupancy_history(store, now, hours=24, bucket_min=60):
    size = int(bucket_min * 60); rows = store.repo.select("occupancy_predictions", order="ts", desc=False, limit=50000, gte=("ts", iso(now - hours * 3600))); agg = {}
    for r in rows:
        if r["occupied"] is None: continue
        b = agg.setdefault(_bucket(r["ts"], size), [0, 0]); b[0] += int(bool(r["occupied"])); b[1] += 1
    return [{"t": iso(k), "occupied_pct": round(100 * o / n, 1), "samples": n} for k, (o, n) in sorted(agg.items())]
