# API reference (Swagger at /docs). Mutating endpoints require header `X-API-Key` only if DEVICE_API_KEY / ADMIN_API_KEY are set.
| Method + path | Purpose | Code (file) | Tables |
|---|---|---|---|
| GET /api/status | health, backend kind, model present | main.py | - |
| POST /api/sensors/readings | ingest -> clean -> predict -> vacancy rule -> relay -> store. Body: room_id, source(wokwi/wokwi_csv/esp32/simulation), temperature, humidity, ldr_raw, gas_raw, pir, timestamp(replay sources only). 201; 404 unknown room; 409 out-of-order; 422 invalid | pipeline_service.ingest | sensor_readings, occupancy_predictions, appliance_logs, energy_records, automation_settings, device_status |
| GET /api/sensors/readings?room_id&source&limit | history (max 1000) | store.readings | sensor_readings |
| GET /api/rooms?floor | rooms with live/stale/no-data status, prediction, relays, vacancy minutes | store.rooms | rooms + views |
| GET /api/rooms/{id} | room + 60 readings + 20 relay events | main.py | several |
| GET /api/ai/model-performance | accuracy/precision/recall/F1/confusion matrix/false-empty rate, data source | model_performance.json | - |
| POST /api/ai/predict-occupancy | single reading (no history -> rolling features degenerate); optional room_id persists | main.predict | occupancy_predictions |
| GET /api/relays | all rooms' relay state | store.rooms | automation_settings |
| GET /api/relays/{room_id} | polled by Wokwi; unknown -> ON (fail-safe) | main.py | automation_settings |
| GET /api/relays/logs?room_id&limit | relay change log | repo.select | appliance_logs |
| POST /api/relays/override | {room_id, light, hvac, clear} manual override | pipeline.override | automation_settings, appliance_logs |
| POST /api/automation/toggle | {enabled} global pause/resume | set_settings | system_settings |
| GET/PUT /api/settings | vacancy_limit_min, confidence_threshold, min_on_s, light_w, hvac_w, emission_factor, tariff, automation_enabled, stale_after_min | pipeline.settings | system_settings |
| GET /api/energy/evaluation?days | stored baseline vs optimized (from records) + model-free simulated 7-day schedule | store.evaluation | energy_totals view |
| GET /api/dashboard/summary | counts, relays, energy, model info | store.summary | views |
Energy per reading: kWh = (W_light x light_on + W_hvac x hvac_on) x interval_min / 60 / 1000, using the relay state that held during the interval (capped at 5 min); baseline assumes both always on.

## Added in Stage 4
| Method + path | Purpose | Code |
|---|---|---|
| GET /api/energy/history?hours&bucket_min | baseline vs optimized per time bucket | analytics_service.energy_history |
| GET /api/energy/breakdown | by room, floor, appliance (appliance baseline split is an estimate) | analytics_service.energy_breakdown |
| GET /api/analytics/energy | history + breakdown + summary in one call | main.py |
| GET /api/analytics/occupancy | % of predictions occupied per bucket | analytics_service.occupancy_history |
| GET /api/reports | list of report kinds (energy, occupancy, relays, readings, model, sustainability) | report_service.KINDS |
| GET /api/reports/export/csv?kind&hours&room_id | CSV download from DB records | report_service.to_csv |
| GET /api/reports/export/pdf?kind&hours&room_id | PDF download (text tables, hand-written PDF) | report_service.to_pdf |
Frontend callers: all in frontend/src/api.js; pages in frontend/src/pages/ (Dashboard, Rooms, Predictions, Control, Analytics, Sustainability, Reports, Settings).
