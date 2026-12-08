"""Smart Building AI API (Stage 3: persistent). Run from backend/:  uvicorn app.main:app --reload   -> http://127.0.0.1:8000/docs
Secrets only from environment variables. The Supabase service-role key is used here (trusted backend) and never sent to the frontend."""
import os, time, logging
from datetime import datetime, timezone
from typing import Optional
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()
from .db import make_repo
from .services.store import Store, model_performance
from .services.pipeline_service import RoomNotFound, OutOfOrder, get_model, iso
from .ml.preprocessing import process

log = logging.getLogger("smartbuilding")
app = FastAPI(title="Smart Building AI API", version="0.3.0")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")], allow_methods=["*"], allow_headers=["*"])
store = Store(make_repo())

def need_key(env):
    def dep(x_api_key: str | None = Header(None)):
        want = os.getenv(env)
        if want and x_api_key != want: raise HTTPException(401, "Missing or invalid X-API-Key")   # if the env var is unset the endpoint is open (local dev)
    return dep
device_auth, admin_auth = Depends(need_key("DEVICE_API_KEY")), Depends(need_key("ADMIN_API_KEY"))

class SensorIn(BaseModel):
    room_id: int
    source: str = Field("wokwi", pattern="^(wokwi|wokwi_csv|esp32|simulation)$")
    temperature: Optional[float] = Field(None, ge=-10, le=60)
    humidity: Optional[float] = Field(None, ge=0, le=100)
    ldr_raw: Optional[int] = Field(None, ge=0, le=4095)
    gas_raw: Optional[int] = Field(None, ge=0, le=4095)
    pir: Optional[int] = Field(None, ge=0, le=1)
    timestamp: Optional[datetime] = Field(None, description="Only honoured for source=simulation or wokwi_csv (replay). Live sources use the server clock.")

class PredictIn(BaseModel):
    temperature: float = Field(..., ge=-10, le=60)
    humidity: float = Field(..., ge=0, le=100)
    light: float = Field(..., ge=0, le=10000)
    co2: float = Field(..., ge=300, le=10000)
    room_id: Optional[int] = None

class OverrideIn(BaseModel):
    room_id: int
    light: bool = True
    hvac: bool = True
    clear: bool = False

class ToggleIn(BaseModel):
    enabled: bool

def _db(fn, *a, **k):
    try: return fn(*a, **k)
    except RoomNotFound as e: raise HTTPException(404, f"Room {e} not found")
    except OutOfOrder as e: raise HTTPException(409, str(e))
    except FileNotFoundError: raise HTTPException(503, "Model not trained. Run: python ml/train_model.py")
    except HTTPException: raise
    except Exception as e:
        log.exception("database/pipeline error"); raise HTTPException(500, f"Internal error: {type(e).__name__}")

@app.get("/api/status")
def status():
    return {"status": "online", "backend": store.repo.kind, "model_trained": os.path.exists(os.path.join(os.path.dirname(__file__), "..", "models", "occupancy_model.joblib")),
            "demo_mode": os.getenv("DEMO_MODE", "true") == "true", "time": iso(time.time())}

@app.post("/api/sensors/readings", status_code=201, dependencies=[device_auth])
def post_reading(s: SensorIn):
    """Wokwi/ESP32 -> preprocessing -> prediction -> vacancy controller -> relay state -> database."""
    now = s.timestamp.timestamp() if s.timestamp and s.source in ("simulation", "wokwi_csv") else time.time()
    payload = s.model_dump(exclude={"room_id", "timestamp"}, exclude_none=True)
    return _db(store.ingest, s.room_id, payload, now)

@app.get("/api/sensors/readings")
def get_readings(room_id: Optional[int] = None, source: Optional[str] = None, limit: int = 100):
    return _db(store.readings, room_id, source, limit)

@app.get("/api/rooms")
def rooms(floor: Optional[int] = None): return _db(store.rooms, time.time(), floor)

@app.get("/api/rooms/{room_id}")
def room(room_id: int):
    r = [x for x in _db(store.rooms, time.time()) if x["id"] == room_id]
    if not r: raise HTTPException(404, "Room not found")
    return {**r[0], "history": store.readings(room_id, None, 60), "relay_log": store.repo.select("appliance_logs", eq={"room_id": room_id}, order="ts", limit=20)}

@app.get("/api/ai/model-performance")
def perf():
    p = model_performance()
    if not p: raise HTTPException(503, "No trained model. Run ml/train_model.py")
    return p

@app.post("/api/ai/predict-occupancy")
def predict(x: PredictIn):
    """Single-reading prediction. Rolling/slope features have no history here, so they equal the instantaneous values (less accurate than the live pipeline)."""
    def run():
        m = get_model(); now = time.time()
        f = process(pd.DataFrame([{"date": datetime.fromtimestamp(now, timezone.utc).replace(tzinfo=None), "Temperature": x.temperature, "Humidity": x.humidity, "Light": x.light, "CO2": x.co2}]))
        p = float(m["pipeline"].predict_proba(f[m["features"]])[0, 1]); occ = p >= m["threshold"]; conf = round(p if occ else 1 - p, 4)
        if x.room_id is not None:
            if not store.repo.select("rooms", eq={"id": x.room_id}): raise RoomNotFound(x.room_id)
            store.repo.insert("occupancy_predictions", {"room_id": x.room_id, "ts": iso(now), "occupied": bool(occ), "confidence": conf, "model_name": m["name"], "trained_on": m["source"], "source": "manual", "sensor_ok": True})
        return {"occupied": bool(occ), "confidence": conf, "model": m["name"], "trained_on": m["source"], "timestamp": iso(now), "persisted": x.room_id is not None}
    return _db(run)

@app.get("/api/relays")
def relays():
    return [{k: r[k] for k in ("id", "floor", "light_on", "hvac_on", "manual", "vacancy_minutes", "status")} for r in _db(store.rooms, time.time())]

@app.get("/api/relays/logs")
def relay_logs(room_id: Optional[int] = None, limit: int = 100):
    return _db(store.repo.select, "appliance_logs", {"room_id": room_id} if room_id else None, "ts", True, min(limit, 1000))

@app.get("/api/relays/{room_id}")   # polled by the Wokwi sketch
def relay_state(room_id: int):
    r = [x for x in _db(store.rooms, time.time()) if x["id"] == room_id]
    if not r: raise HTTPException(404, "Room not found")
    r = r[0]; return {"light": r["light_on"] is not False, "hvac": r["hvac_on"] is not False, "manual": r["manual"], "vacancy_minutes": r["vacancy_minutes"]}   # unknown state -> ON (fail-safe)

@app.post("/api/relays/override", dependencies=[admin_auth])
def relay_override(o: OverrideIn): return _db(store.override, o.room_id, o.light, o.hvac, o.clear, time.time())

@app.post("/api/automation/toggle", dependencies=[admin_auth])
def automation_toggle(t: ToggleIn): return _db(store.set_settings, {"automation_enabled": t.enabled})

@app.get("/api/settings")
def get_settings(): return _db(store.settings)

@app.put("/api/settings", dependencies=[admin_auth])
def put_settings(s: dict):
    try: return store.set_settings(s)
    except KeyError as e: raise HTTPException(422, f"Unknown setting {e}")
    except ValueError: raise HTTPException(422, "Invalid value")

@app.get("/api/energy/evaluation")
def energy_eval(days: int = 7): return _db(store.evaluation, max(1, min(days, 60)))

@app.get("/api/dashboard/summary")
def dashboard(): return _db(store.summary, time.time())

# ======================= STAGE 4 additions (analytics + reports) =======================
from fastapi.responses import Response
from .services import analytics_service as A, report_service as R

@app.get("/api/energy/history")
def energy_history(hours: int = 24, bucket_min: int = 60): return _db(A.energy_history, store, time.time(), max(1, min(hours, 720)), max(1, min(bucket_min, 1440)))

@app.get("/api/energy/breakdown")
def energy_breakdown(): return _db(A.energy_breakdown, store)

@app.get("/api/analytics/energy")
def analytics_energy(hours: int = 168, bucket_min: int = 60):
    return {"history": energy_history(hours, bucket_min), "breakdown": energy_breakdown(), "summary": _db(store.energy)}

@app.get("/api/analytics/occupancy")
def analytics_occupancy(hours: int = 24, bucket_min: int = 60): return _db(A.occupancy_history, store, time.time(), max(1, min(hours, 720)), max(1, min(bucket_min, 1440)))

@app.get("/api/reports")
def reports(): return [{"kind": k, "title": v} for k, v in R.KINDS.items()]

def _report(kind, hours, room_id):
    try: return _db(R.build, kind, store, time.time(), hours, room_id)
    except KeyError: raise HTTPException(404, f"Unknown report kind '{kind}'")

@app.get("/api/reports/export/csv")
def report_csv(kind: str = "energy", hours: int = 24, room_id: Optional[int] = None):
    title, rows, _ = _report(kind, hours, room_id)
    return Response(R.to_csv(rows), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{kind}_report.csv"'})

@app.get("/api/reports/export/pdf")
def report_pdf(kind: str = "energy", hours: int = 24, room_id: Optional[int] = None):
    title, rows, summ = _report(kind, hours, room_id)
    return Response(R.to_pdf(title, rows, summ, now=time.time()), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{kind}_report.pdf"'})
