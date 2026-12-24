import contextlib
import io
import json
import os
import tempfile
import unittest

from t4d4 import cli, gridwindow
from t4d4.store import DecisionStore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "gridwindow_synthetic.json")


def load_fixture():
    with open(FIXTURE, encoding="utf-8") as handle:
        return json.load(handle)


class GridWindowTests(unittest.TestCase):
    def test_fixture_is_marked_synthetic(self):
        self.assertTrue(load_fixture()["synthetic"])

    def test_good_window_is_approved(self):
        result = gridwindow.decide(load_fixture())
        self.assertEqual(result["decision"], "APPROVE_WINDOW")
        self.assertGreaterEqual(result["window_score"], 0.60)

    def test_missing_crew_holds_window(self):
        rec = load_fixture()
        rec["crew_available"] = False
        self.assertEqual(gridwindow.decide(rec)["decision"], "HOLD_WINDOW")

    def test_high_weather_holds_window(self):
        rec = load_fixture()
        rec["weather_risk"] = 0.8
        self.assertEqual(gridwindow.decide(rec)["decision"], "HOLD_WINDOW")

    def test_bad_score_escalates(self):
        rec = load_fixture()
        rec.update(
            load_headroom_pct=0,
            renewables_forecast_band="high",
            weather_risk=0.65,
            asset_criticality=1,
        )
        self.assertEqual(gridwindow.decide(rec)["decision"], "ESCALATE_TO_PLANNING")

    def test_validation_errors(self):
        rec = load_fixture()
        rec["synthetic"] = False
        with self.assertRaises(ValueError):
            gridwindow.decide(rec)
        for bad in [
            {"window_hours": 30},
            {"window_start_hour": 22, "window_hours": 4},
            {"load_headroom_pct": 150},
            {"renewables_forecast_band": "nuclear"},
            {"asset_criticality": 9},
            {"weather_risk": -0.1},
            {"crew_available": "yes"},
        ]:
            rec = load_fixture()
            rec.update(bad)
            with self.assertRaises(ValueError):
                gridwindow.decide(rec)

    def test_roi_formula_scales_linearly(self):
        base = {
            "windows_per_week": 2,
            "hours_saved_per_window": 1.5,
            "weeks_per_year": 52,
            "loaded_hourly_cost_eur": 80,
        }
        out = gridwindow.compute_roi(base)
        self.assertEqual(out["annual_hours_saved"], 156.0)
        self.assertEqual(out["annual_value_eur"], 12480.0)
        double = dict(base, windows_per_week=4)
        self.assertEqual(gridwindow.compute_roi(double)["annual_value_eur"], 24960.0)
        self.assertIn("annual_value_eur =", out["formula"])
        with self.assertRaises(ValueError):
            gridwindow.compute_roi({"windows_per_week": 1})

    def test_cli_writes_decision_to_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "decisions.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cli.main(["gridwindow", "--record", "@" + FIXTURE, "--store", store])
            self.assertEqual(code, 0)
            event = json.loads(buf.getvalue())
            self.assertEqual(event["decision"]["decision"], "APPROVE_WINDOW")
            self.assertTrue(event["synthetic_input"])
            events = DecisionStore(store).events_for("GRIDWINDOW")
            self.assertEqual(len(events), 1)


if __name__ == "__main__":
    unittest.main()
