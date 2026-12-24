import contextlib
import io
import json
import os
import tempfile
import unittest

from t4d4 import cancelguard, cli
from t4d4.store import DecisionStore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOTEL = os.path.join(ROOT, "data", "hotel_slice.csv")


def booking(**over):
    b = {
        "booking_ref": "SYN-BOOKING-001",
        "synthetic": True,
        "market_segment": "Online TA",
        "deposit_type": "No Deposit",
        "customer_type": "Transient",
        "lead_time": 200,
        "total_of_special_requests": 0,
        "previous_cancellations": 0,
    }
    b.update(over)
    return b


class CancelGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = cancelguard.CancelModel.from_csv(HOTEL)

    def test_trains_on_real_slice(self):
        self.assertEqual(self.model.n_rows, 150)
        self.assertGreater(self.model.cancelled_rows, 0)

    def test_long_lead_booking_scores_higher_than_short_direct(self):
        risky = self.model.decide(booking())
        safe = self.model.decide(
            booking(
                market_segment="Direct",
                customer_type="Transient-Party",
                lead_time=2,
                total_of_special_requests=2,
            )
        )
        self.assertGreater(risky["cancel_probability"], safe["cancel_probability"])
        self.assertIn(
            risky["decision"],
            {
                "REQUIRE_DEPOSIT_AND_RECONFIRM_72H",
                "SEND_CONFIRMATION_AND_HOLD_ONE_NIGHT",
                "CONFIRM_AS_BOOKED",
            },
        )
        self.assertTrue(0 < risky["cancel_probability"] < 1)

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            self.model.decide(booking(lead_time=-1))
        with self.assertRaises(ValueError):
            self.model.decide(booking(booking_ref=""))
        with self.assertRaises(ValueError):
            self.model.decide(booking(market_segment="Unknown channel"))
        with self.assertRaises(ValueError):
            self.model.decide({"booking_ref": "SYN"})

    def test_roi_formula_in_bhd(self):
        out = cancelguard.compute_roi(
            {
                "flagged_bookings_per_month": 10,
                "share_converted_to_deposit": 0.5,
                "months_per_year": 12,
                "average_room_night_value_bhd": 90,
            }
        )
        self.assertEqual(out["annual_protected_nights"], 60.0)
        self.assertEqual(out["annual_value_bhd"], 5400.0)
        self.assertIn("annual_value_bhd =", out["formula"])
        with self.assertRaises(ValueError):
            cancelguard.compute_roi(
                {
                    "flagged_bookings_per_month": 1,
                    "share_converted_to_deposit": 1.5,
                    "months_per_year": 12,
                    "average_room_night_value_bhd": 90,
                }
            )

    def test_cli_writes_decision_to_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "decisions.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = cli.main(
                    [
                        "cancelguard",
                        "--data",
                        HOTEL,
                        "--record",
                        json.dumps(booking()),
                        "--store",
                        store,
                    ]
                )
            self.assertEqual(code, 0)
            events = DecisionStore(store).events_for("CANCELGUARD")
            self.assertEqual(len(events), 1)
            self.assertIn("cancel_probability", events[0]["decision"])


if __name__ == "__main__":
    unittest.main()
