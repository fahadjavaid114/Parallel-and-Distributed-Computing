"""Regression tests for the historical benchmark dashboard build."""
import json
import math
import statistics
import tempfile
import unittest
from pathlib import Path
from scripts.build_dashboard import build, verified_data, ROOT


class DashboardData(unittest.TestCase):
    def test_original_rows_and_medians(self):
        data = verified_data()
        self.assertEqual(12, len(data["metrics"]))
        self.assertEqual(75, len(data["raw"]))
        for row in data["metrics"]:
            serial = [r["time_sec"] for r in data["raw"] if r["n"] == row["n"] and r["p"] == 0]
            parallel = [r["time_sec"] for r in data["raw"] if r["n"] == row["n"] and r["p"] == row["p"]]
            self.assertEqual(5, len(serial))
            self.assertEqual(5, len(parallel))
            self.assertEqual(statistics.median(serial), row["serial_time_sec"])
            self.assertEqual(statistics.median(parallel), row["parallel_time_sec"])
            self.assertTrue(math.isclose(row["speedup"], row["serial_time_sec"]/row["parallel_time_sec"]))
            self.assertTrue(math.isclose(row["efficiency"], row["speedup"]/row["p"]))
            if row["p"] == 1:
                self.assertIsNone(row["serial_fraction"])
        self.assertTrue(any(r["overhead_worker_sec"] < 0 for r in data["metrics"]))
        self.assertTrue(any(r["serial_fraction"] is not None and r["serial_fraction"] < 0
                            for r in data["metrics"]))

    def test_known_recorded_result(self):
        row = next(r for r in verified_data()["metrics"] if r["n"] == 100000000 and r["p"] == 8)
        self.assertAlmostEqual(0.5946374000050128, row["parallel_time_sec"])
        self.assertAlmostEqual(3.709091288216918, row["speedup"])
        self.assertAlmostEqual(0.4636364110271147, row["efficiency"])

    def test_static_output_exact_csv(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            self.assertEqual({".nojekyll", "index.html", "style.css", "app.js",
                              "data.js", "metrics.csv", "raw_timings.csv"},
                             {x.name for x in out.iterdir()})
            for csv in ("metrics.csv", "raw_timings.csv"):
                self.assertEqual((ROOT / "results" / csv).read_bytes(), (out / csv).read_bytes())
            script = (out / "data.js").read_text(encoding="utf-8")
            self.assertEqual(verified_data(), json.loads(script.split("window.BENCHMARK_DATA = ", 1)[1].rstrip(";\n")))
            with self.assertRaises(ValueError):
                build(out)


if __name__ == "__main__":
    unittest.main()
