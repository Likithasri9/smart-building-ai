import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.db import SqliteRepo
from app.services.store import Store
from app.services import analytics_service as A, report_service as R
T0 = 1_760_000_000.0
E = {"temperature": 20.5, "humidity": 27, "ldr_raw": 60, "gas_raw": 100, "pir": 0, "source": "simulation"}
B = {"temperature": 22.0, "humidity": 28, "ldr_raw": 1100, "gas_raw": 1400, "pir": 1, "source": "simulation"}
class S4(unittest.TestCase):
    def setUp(self):
        self.st = Store(SqliteRepo(os.path.join(tempfile.mkdtemp(), "t.db")))
        for m in range(90): self.st.ingest(101, E if m > 30 else B, T0 + m * 60)
        for m in range(30): self.st.ingest(205, B, T0 + m * 60)
        self.now = T0 + 91 * 60
    def test_energy_history_buckets_sum_to_totals(self):
        h = A.energy_history(self.st, self.now, 3, 30); tot = self.st.energy()
        self.assertAlmostEqual(sum(x["baseline_kwh"] for x in h), tot["baseline_kwh"], places=3); self.assertGreater(len(h), 2)
    def test_breakdown(self):
        b = A.energy_breakdown(self.st); self.assertEqual({x["floor"] for x in b["by_floor"]}, {1, 2}); self.assertEqual(len(b["by_room"]), 2)
        self.assertAlmostEqual(sum(a["optimized_kwh"] for a in b["by_appliance"]), self.st.energy()["optimized_kwh"], places=3)
    def test_occupancy_history(self):
        o = A.occupancy_history(self.st, self.now, 3, 30); self.assertTrue(all(0 <= x["occupied_pct"] <= 100 for x in o)); self.assertTrue(o)
    def test_reports_csv_and_pdf(self):
        for k in R.KINDS:
            title, rows, summ = R.build(k, self.st, self.now, 3, None); self.assertIsInstance(R.to_csv(rows), bytes)
            pdf = R.to_pdf(title, rows, summ, now=self.now); self.assertTrue(pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF"))
        self.assertIn(b"baseline_kwh", R.to_csv(R.build("energy", self.st, self.now, 3, None)[1]))
        with self.assertRaises(KeyError): R.build("nope", self.st, self.now)
    def test_appliance_columns_stored(self):
        r = self.st.repo.select("energy_totals"); self.assertTrue(any((x["hvac_kwh"] or 0) > 0 for x in r))
if __name__ == "__main__": unittest.main()
