# Sensor data flow and data sources
```
Wokwi ESP32 (DHT22, LDR, MQ135-proxy, PIR; 1 sample/min)
  -> POST /api/sensors/readings   (fallback: Serial Monitor CSV -> scripts/replay_serial_csv.py)
  -> cleaning + features (backend/app/ml/preprocessing.py; history of last 29 readings reloaded from the DB)
  -> model prediction (backend/models/occupancy_model.joblib)
  -> VacancyController (backend/app/services/automation_service.py): vacant > 10 min, confident -> lights + HVAC OFF
  -> relay state saved (automation_settings, appliance_logs) -> ESP32 polls GET /api/relays/{room} -> relay pins
```
## Two data sources - never mixed
- **UCI Occupancy Detection (357):** used only to train and evaluate (`ml/train_model.py`). Never stored in sensor_readings.
- **Wokwi/ESP32/simulation:** live end-to-end testing. Every stored row carries `source`.
## Wokwi calibration (rough, uncalibrated proxies)
- LDR: `light = ADC/4095 x 1500` (lux-like). MQ135-proxy: `co2 = 400 + ADC/4095 x 1600` (ppm-like). DHT22 temperature/humidity are used as measured.
- Humidity ratio is computed from temperature/humidity (Magnus formula) in both sources.
## Limitations (state these in your report)
1. The Wokwi gas sensor and LDR are not CO2/lux instruments; the linear mapping only places values in UCI-like ranges.
2. UCI was recorded in one real office with specific light/CO2 behaviour; a model trained there will not necessarily reach the same accuracy on Wokwi values. Measure it; do not assume it.
3. Wokwi readings you generate by hand are scripted, so accuracy on them is a software-integration check, not evidence of real-world performance.
4. Wokwi's free web simulator cannot reach `localhost`; use the CSV replay, a tunnel, or your deployed backend URL for live posting.
