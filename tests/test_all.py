import os, sys, unittest, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.services.automation_service import VacancyController
from app.services.energy_service import schedule, evaluate
from app.ml.preprocessing import process, humidity_ratio

class T(unittest.TestCase):
    def test_no_shutoff_at_exactly_10_min(self):
        c = VacancyController(min_on_s=0)
        for m in range(0, 11): s = c.update(m * 60.0, False, 0.9)
        self.assertTrue(s["light"] and s["hvac"])            # 10.0 min is NOT more than 10
    def test_shutoff_after_10_min(self):
        c = VacancyController(min_on_s=0)
        for m in range(0, 12): s = c.update(m * 60.0, False, 0.9)
        self.assertFalse(s["light"] or s["hvac"])
    def test_redetection_resets_and_turns_on(self):
        c = VacancyController(min_on_s=0)
        for m in range(0, 13): c.update(m * 60.0, False, 0.9)
        s = c.update(13 * 60.0, True, 0.9); self.assertTrue(s["light"] and s["hvac"] and s["vacancy_minutes"] == 0)
    def test_single_empty_prediction_never_switches_off(self):
        c = VacancyController(); s = c.update(0.0, False, 0.99); self.assertTrue(s["hvac"])
    def test_uncertain_prediction_not_counted_as_vacant(self):
        c = VacancyController(min_on_s=0)
        for m in range(0, 20): s = c.update(m * 60.0, False, 0.3)
        self.assertTrue(s["hvac"])
    def test_manual_override_and_sensor_failure(self):
        c = VacancyController(min_on_s=0); c.manual = {"light": False, "hvac": True}
        s = c.update(0.0, True, 1.0); self.assertFalse(s["light"]); c.manual = None
        s = c.update(60.0, False, 0.9, sensor_ok=False); self.assertTrue(s["light"] and s["hvac"])
    def test_relay_log_written(self):
        c = VacancyController(min_on_s=0)
        for m in range(0, 13): c.update(m * 60.0, False, 0.9)
        self.assertEqual(len(c.log), 1)
    def test_energy_formula_and_identical_schedule(self):
        occ = np.ones(60, int); r = evaluate(occ, light_w=100, hvac_w=900)       # always occupied -> no saving
        self.assertAlmostEqual(r["baseline_kwh"], 1.0); self.assertEqual(r["saved_kwh"], 0)
        r2 = evaluate(np.zeros(120, int), light_w=100, hvac_w=900)               # always empty
        self.assertGreater(r2["saved_kwh"], 0)
    def test_energy_week_schedule_runs(self):
        r = evaluate(schedule()); self.assertEqual(r["occupied_minutes_hvac_off"] >= 0, True); print("\nSIMULATED 7-day result:", r)
    def test_preprocessing_handles_invalid_and_missing(self):
        t = pd.date_range("2026-01-01", periods=10, freq="min")
        df = pd.DataFrame({"date": t, "Temperature": [21, 21, np.nan, 999, 21, 21, 21, 21, 21, 21.], "Humidity": 30., "Light": 100., "CO2": 500., "Occupancy": 0})
        p = process(df); self.assertTrue(p["Temperature_s"].between(-10, 60).all()); self.assertIn("CO2_slope", p)
    def test_humidity_ratio_range(self):
        self.assertTrue(0.003 < humidity_ratio(21, 30) < 0.007)
    def test_no_future_leakage_in_features(self):
        t = pd.date_range("2026-01-01", periods=30, freq="min"); co2 = np.r_[np.full(15, 500.), np.full(15, 1500.)]
        base = pd.DataFrame({"date": t, "Temperature": 21., "Humidity": 30., "Light": 100., "CO2": co2, "Occupancy": 0})
        a = process(base); b = process(base.iloc[:15])                          # feature at minute 14 must not depend on later rows
        self.assertAlmostEqual(a["CO2_roll5"].iloc[14], b["CO2_roll5"].iloc[14])
if __name__ == "__main__": unittest.main()
