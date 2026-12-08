"""Replay Wokwi Serial-Monitor CSV (when Wokwi cannot reach your backend).
Copy the Serial Monitor lines (header + data rows) into a .csv file, then:
  python scripts/replay_serial_csv.py wokwi_log.csv --room 101                         # local SQLite, no server
  python scripts/replay_serial_csv.py wokwi_log.csv --room 101 --api http://127.0.0.1:8000   # through a running FastAPI
Rows are time-stamped at 1-minute spacing ending now (source=wokwi_csv). Lines starting with RELAY are ignored."""
import argparse, csv, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
a = argparse.ArgumentParser(); a.add_argument("csv"); a.add_argument("--room", type=int, default=101); a.add_argument("--api"); a = a.parse_args()
rows = [r for r in csv.DictReader(l for l in open(a.csv) if l.strip() and not l.startswith("RELAY"))]
start = time.time() - 60 * len(rows)
def num(x, f): return None if x in ("", None) else f(x)
if not a.api:
    os.environ["DB_BACKEND"] = "sqlite"; from app.db import make_repo; from app.services.store import Store; st = Store(make_repo())
for i, r in enumerate(rows):
    p = {"source": "wokwi_csv", "temperature": num(r["temperature_c"], float), "humidity": num(r["humidity_pct"], float), "ldr_raw": num(r["ldr_raw"], int),
         "gas_raw": num(r["gas_raw"], int), "pir": num(r["pir"], int)}; p = {k: v for k, v in p.items() if v is not None}; ts = start + 60 * i
    if a.api:
        body = json.dumps({**p, "room_id": a.room, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(ts))}).encode()
        out = json.load(urllib.request.urlopen(urllib.request.Request(a.api + "/api/sensors/readings", body, {"Content-Type": "application/json"})))
    else: out = st.ingest(a.room, p, ts)
    print(i + 1, out["occupied"], out["confidence"], "light", out["light"], "hvac", out["hvac"])
