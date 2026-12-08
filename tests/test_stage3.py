import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.db import SqliteRepo
from app.services.store import Store
from app.services.pipeline_service import RoomNotFound, OutOfOrder

T0 = 1_760_000_000.0
EMPTY = {"temperature": 20.5, "humidity": 27, "ldr_raw": 60, "gas_raw": 100, "pir": 0, "source": "simulation"}
BUSY = {"temperature": 22.0, "humidity": 28, "ldr_raw": 1100, "gas_raw": 1400, "pir": 1, "source": "simulation"}

class S3(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "t.db"); self.st = Store(SqliteRepo(self.path))
    def run_minutes(self, st, room, payload, a, b):
        r = None
        for m in range(a, b): r = st.ingest(room, payload, T0 + m * 60)
        return r
    def test_seed_50_rooms_5_floors(self):
        rooms = self.st.rooms(T0); self.assertEqual(len(rooms), 50); self.assertEqual({r["floor"] for r in rooms}, {1, 2, 3, 4, 5})
    def test_persistence_of_all_record_types(self):
        self.run_minutes(self.st, 101, EMPTY, 0, 14)
        rp = self.st.repo
        self.assertEqual(len(rp.select("sensor_readings")), 14); self.assertEqual(len(rp.select("occupancy_predictions")), 14)
        self.assertEqual(len(rp.select("energy_records")), 14); self.assertGreaterEqual(len(rp.select("appliance_logs")), 1)
        self.assertTrue(all(x["source"] == "simulation" for x in rp.select("sensor_readings")))   # data source stored
        self.assertEqual(self.st.readings(room_id=101, limit=5)[0]["room_id"], 101)
    def test_vacancy_rule_and_relay_log(self):
        r = self.run_minutes(self.st, 101, EMPTY, 0, 8); self.assertTrue(r["light"] and r["hvac"])
        r = self.run_minutes(self.st, 101, EMPTY, 8, 14); self.assertFalse(r["light"] or r["hvac"])
        logs = self.st.repo.select("appliance_logs", eq={"room_id": 101}); self.assertIn("vacant", logs[-1]["reason"])
    def test_vacancy_timer_survives_restart(self):
        self.run_minutes(self.st, 102, EMPTY, 0, 7)
        st2 = Store(SqliteRepo(self.path))                       # simulate server restart: brand-new objects, same DB
        r = st2.ingest(102, EMPTY, T0 + 7 * 60); self.assertGreater(r["vacancy_minutes"], 6.5); self.assertTrue(r["hvac"])
        r = self.run_minutes(st2, 102, EMPTY, 8, 14); self.assertFalse(r["hvac"])
    def test_redetection_turns_back_on(self):
        self.run_minutes(self.st, 103, EMPTY, 0, 14)
        r = self.run_minutes(self.st, 103, BUSY, 14, 22)
        self.assertTrue(r["light"] and r["hvac"] and r["occupied"])
    def test_energy_records_and_saving(self):
        self.run_minutes(self.st, 104, EMPTY, 0, 40); e = self.st.energy("simulation")
        self.assertGreater(e["saved_kwh"], 0); self.assertLess(e["optimized_kwh"], e["baseline_kwh"]); self.assertEqual(e["records"], 40)
    def test_manual_override_persists_and_blocks_automation(self):
        self.st.override(105, False, True, False, T0)
        r = self.run_minutes(self.st, 105, EMPTY, 1, 3); self.assertFalse(r["light"]); self.assertTrue(r["manual"])
        self.st.override(105, True, True, True, T0 + 200)
        self.assertFalse(Store(SqliteRepo(self.path)).rooms(T0 + 200)[4]["manual"])
    def test_automation_toggle_pauses(self):
        self.st.set_settings({"automation_enabled": False})
        r = self.run_minutes(self.st, 106, EMPTY, 0, 20); self.assertTrue(r["hvac"])        # paused -> never switched off
    def test_errors(self):
        with self.assertRaises(RoomNotFound): self.st.ingest(999, EMPTY, T0)
        self.st.ingest(101, EMPTY, T0)
        with self.assertRaises(OutOfOrder): self.st.ingest(101, EMPTY, T0)
        with self.assertRaises(KeyError): self.st.set_settings({"nope": 1})
    def test_stale_and_no_data_status(self):
        self.st.ingest(101, EMPTY, T0); rooms = {r["id"]: r for r in self.st.rooms(T0 + 3600)}
        self.assertEqual(rooms[101]["status"], "stale"); self.assertEqual(rooms[102]["status"], "no data")
        self.assertEqual({r["id"]: r for r in self.st.rooms(T0 + 30)}[101]["status"], "live")
    def test_missing_sensor_is_failsafe(self):
        r = self.st.ingest(107, {"source": "simulation", "pir": 1}, T0)                     # no temp/humidity/ldr/gas at all
        self.assertFalse(r["sensor_ok"]); self.assertTrue(r["hvac"])
    def test_summary_and_evaluation_shape(self):
        self.run_minutes(self.st, 101, EMPTY, 0, 5); s = self.st.summary(T0 + 300)
        for k in ("rooms", "occupied", "unoccupied", "energy", "model", "backend"): self.assertIn(k, s)
        self.assertEqual(s["rooms"], 50); self.assertIn("simulated_schedule", self.st.evaluation())
if __name__ == "__main__": unittest.main()
