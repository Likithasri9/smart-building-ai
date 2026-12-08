# Frontend setup (Windows + VS Code)
1. Install Node.js LTS from nodejs.org. Check: `node -v`, `npm -v`.
2. `cd frontend`, `npm install`, `copy .env.example .env`.
3. Make sure the backend is running (docs/BACKEND_SETUP.md). `npm run dev` → http://localhost:5173.
4. Leave VITE_API_BASE_URL empty for local dev (proxy) or set it to http://127.0.0.1:8000. Backend CORS_ORIGINS must include http://localhost:5173.
5. Production build: `npm run build` → `dist/`. For Vercel set root directory `frontend`, env VITE_API_BASE_URL=<your backend URL>, and add the Vercel URL to the backend CORS_ORIGINS.
## Page → endpoint map
Dashboard: /api/dashboard/summary, /api/rooms, /api/analytics/energy, /api/ai/model-performance, /api/automation/toggle · Rooms: /api/rooms, /api/rooms/{id} · AI Predictions: /api/ai/model-performance, /api/ai/predict-occupancy, /api/rooms · System Control: /api/rooms, /api/relays/override, /api/automation/toggle, /api/relays/logs, /api/sensors/readings (simulator) · Analytics: /api/analytics/energy, /api/analytics/occupancy, /api/settings · Sustainability: /api/analytics/energy, /api/settings · Reports: /api/reports, /api/reports/export/csv|pdf · Settings: /api/settings, /api/status.
## Troubleshooting
- "Cannot reach the backend": backend not running, wrong VITE_API_BASE_URL, or CORS_ORIGINS missing your frontend URL.
- 401 on control/settings: backend has ADMIN_API_KEY set → enter it in Settings → Admin access.
- Empty charts: no readings yet – use System Control → Simulator or scripts/simulate_pipeline.py.
- Banner "STALE data": the last refresh failed; values shown are from the time displayed.
