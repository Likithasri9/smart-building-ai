# Backend setup on Windows with VS Code
1. Install Python 3.11 or 3.12 from python.org (tick **Add python.exe to PATH**) and VS Code. Open the `smart-building-ai` folder in VS Code (File -> Open Folder).
2. Terminal -> New Terminal (PowerShell):
```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
If activation is blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then retry.
3. Download the UCI data (https://archive.ics.uci.edu/dataset/357/occupancy+detection) and put `datatraining.txt` and `datatest.txt` in `data/uci/`. Train from the project root:
```
cd ..
python ml/train_model.py --train data/uci/datatraining.txt --test data/uci/datatest.txt
```
The ZIP contains a model trained on SYNTHETIC data so the pipeline runs out of the box. **Retrain on UCI before reporting any accuracy.** Results are written to `backend/models/model_performance.json`.
4. Copy `.env.example` to `backend/.env` and fill the backend section. For a first local test use `DB_BACKEND=sqlite`.
5. Run the API (from `backend/`, venv active): `uvicorn app.main:app --reload`. Open http://127.0.0.1:8000/docs.
6. Test without any hardware: from the project root `python scripts/simulate_pipeline.py`, or in Swagger call POST /api/sensors/readings repeatedly (one per minute-of-data; use source `simulation` with a `timestamp` to fake minutes).
7. Run the automated tests: `python -m unittest tests.test_all tests.test_stage3`.
## Troubleshooting
- `ModuleNotFoundError: app` -> run uvicorn from inside `backend/`.
- 503 "Model not trained" -> step 3.
- 409 on a reading -> timestamp is not newer than the room's last reading.
- Supabase errors -> check URL/service-role key, and that schema.sql and seed.sql both ran.
