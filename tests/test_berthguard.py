import contextlib
import io
import json
import os
import tempfile
import unittest

from t4d4 import berthguard, cli
from t4d4.store import DecisionStore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "berthguard_synthetic.json")


def load_fixture():
    with open(FIXTURE, encoding="utf-8") as handle:
        return json.load(handle)


class BerthGuardTests(unittest.TestCase):
    def test_fixture_is_marked_synthetic(self):
        self.assertTrue(load_fixture()["synthetic"])

    def test_good_conditions_assign_berth(self):
        self.assertEqual(berthguard.decide(load_fixture())["decision"], "ASSIGN_BERTH")

    def test_soft_weather_gives_conditional_hold(self):
        rec = load_fixture()
        rec["wind_knots"] = 20
        self.assertEqual(berthguard.decide(rec)["decision"], "CONDITIONAL_BERTH_HOLD")

    def test_hard_weather_declines(self):
        for bad in [{"wind_knots": 30}, {"wave_m": 2.0}, {"visibility_km": 1.0}]:
            rec = load_fixture()
            rec.update(bad)
            self.assertEqual(berthguard.decide(rec)["decision"], "DECLINE_WEATHER")

    def test_vessel_too_large_declines(self):
        rec = load_fixture()
        rec["loa_m"] = 80
        self.assertEqual(berthguard.decide(rec)["decision"], "DECLINE_BERTH_TOO_SMALL")

    def test_missing_pilot_holds(self):
        rec = load_fixture()
        rec["pilot_available"] = False
        self.assertEqual(berthguard.decide(rec)["decision"], "HOLD_NO_PILOT")

    def test_validation_errors(self):
        rec = load_fixture()
        rec["synthetic"] = "yes"
        with self.assertRaises(ValueError):
            berthguard.decide(rec)
        for bad in [
            {"loa_m": 0},
            {"requested_date": "24-12-2026"},
            {"wind_knots": -1},
            {"pilot_available": 1},
            {"visibility_km": 100},
        ]:
            rec = load_fixture()
            rec.update(bad)
            with self.assertRaises(ValueError):
                berthguard.decide(rec)

    def test_roi_formula_in_eur(self):
        out = berthguard.compute_roi(
            {
                "conflicts_per_month": 2,
                "conflicts_prevented_share": 0.5,
                "months_per_year": 12,
                "cost_per_conflict_eur": 1500,
            }
        )
        self.assertEqual(out["avoided_conflicts_per_year"], 12.0)
        self.assertEqual(out["annual_value_eur"], 18000.0)
        self.assertIn("annual_value_eur =", out["formula"])

    def test_cli_writes_decision_to_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "decisions.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cli.main(["berthguard", "--record", "@" + FIXTURE, "--store", store])
            self.assertEqual(code, 0)
            events = DecisionStore(store).events_for("BERTHGUARD")
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["decision"]["decision"], "ASSIGN_BERTH")


if __name__ == "__main__":
    unittest.main()
