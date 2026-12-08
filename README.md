# Smart Building AI – AI-Based Occupancy-Aware Smart Building Energy Saving System (master project, Stage 4)
One project: ESP32/Wokwi sensors → FastAPI → preprocessing → Random Forest / Logistic Regression → 10-minute vacancy rule → relays → database → React dashboard.
## Folder structure
```
smart-building-ai/
├─ backend/        FastAPI app (app/main.py, db.py, ml/preprocessing.py, services/*), models/ (joblib + metrics JSON), requirements.txt
├─ frontend/       React + Vite dashboard (src/App.jsx, api.js, pages/ x8), package.json, .env.example, vercel.json
├─ ml/             train_model.py (UCI training + evaluation)
├─ database/       schema.sql, seed.sql (Supabase/PostgreSQL)
├─ wokwi/          sketch.ino, diagram.json, libraries.txt
├─ scripts/        simulate_pipeline.py, replay_serial_csv.py
├─ tests/          test_all.py (Stage 2), test_stage3.py, test_stage4.py
├─ data/uci/       put datatraining.txt + datatest.txt here
├─ docs/           FRONTEND_SETUP.md, BACKEND_SETUP.md, DATABASE_SETUP.md, API_REFERENCE.md, SENSOR_DATA_FLOW.md, dashboard_prototype.html
├─ render.yaml, .env.example, .gitignore
```
## Quick start on Windows (VS Code, two terminals) – details in docs/
1. Install Python 3.11/3.12 and Node.js LTS. Open the folder in VS Code.
2. **Backend** (terminal 1):
```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example .env      (edit: set DB_BACKEND=sqlite for a no-account first run)
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs
3. **Frontend** (terminal 2):
```
cd frontend
npm install
copy .env.example .env
npm run dev
```
Open http://localhost:5173 (dev server proxies /api to the backend when VITE_API_BASE_URL is empty).
4. **Fill it with data (no hardware):** from the project root with the backend venv active: `python scripts/simulate_pipeline.py` writes to data/simulation.db – to see it in the dashboard set `SQLITE_PATH=..\data\simulation.db` in backend/.env, or simply use **System Control → Simulator** in the dashboard.
5. **Train on real data:** download the UCI Occupancy Detection files into data/uci/ and run `python ml/train_model.py --train data/uci/datatraining.txt --test data/uci/datatest.txt`. The bundled model is SYNTHETIC-trained.
6. Supabase: docs/DATABASE_SETUP.md. Wokwi: wokwi/ + docs/SENSOR_DATA_FLOW.md.
## Environment variables
Backend (backend/.env): SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY (backend only), DB_BACKEND, CORS_ORIGINS, DEMO_MODE, DEVICE_API_KEY, ADMIN_API_KEY.
Frontend (frontend/.env, public values only): VITE_API_BASE_URL, VITE_REFRESH_MS.
## Test results (what was actually run)
- `python -m unittest tests.test_all tests.test_stage3 tests.test_stage4` → 29 tests pass (Stage 2 logic, SQLite persistence, restart continuity, overrides, analytics, CSV/PDF generation). PDF validated with qpdf/pdftotext.
- All frontend .jsx files compile with esbuild and the relative imports bundle correctly.
## NOT tested (environment had no internet, FastAPI, Postgres, browser)
- `npm install` / `vite build` / running the dashboard in a browser (no visual or interaction testing; expect small fixes).
- FastAPI app and HTTP endpoints (syntax-checked only); frontend↔API calls.
- Supabase backend + schema.sql/seed.sql on real Postgres; Wokwi project; real UCI accuracy; deployment.
## Known gaps
No Supabase login/roles in the UI (optional admin-key header instead); no add/edit/delete room UI; PDF reports have tables but no charts; EUI card from the prototype is omitted because annual data does not exist.
