"""CANCELGUARD: deposit and cancellation decision service for a Bahrain hotel group.

Archetype: Bahrain hotel group. Industry: Hotel.
Dataset: Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019,
119,390 rows, 32 columns. Model: smoothed naive-Bayes additive log-odds scorecard.
Writes a decision per booking; the caller stores it with DecisionStore.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field

DEPLOYMENT = "CANCELGUARD"
DATASET = "Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019, 119,390 rows, 32 columns"

ROI_FORMULA = (
    "annual_protected_nights = flagged_bookings_per_month * share_converted_to_deposit * months_per_year; "
    "annual_value_bhd = annual_protected_nights * average_room_night_value_bhd"
)
ROI_KEYS = (
    "flagged_bookings_per_month",
    "share_converted_to_deposit",
    "months_per_year",
    "average_room_night_value_bhd",
)

CATEGORICAL_ALLOWED = {
    "market_segment": {
        "Online TA",
        "Offline TA/TO",
        "Groups",
        "Direct",
        "Corporate",
        "Complementary",
        "Aviation",
        "Undefined",
    },
    "deposit_type": {"No Deposit", "Non Refund", "Refundable"},
    "customer_type": {"Transient", "Transient-Party", "Contract", "Group"},
}
NUMERIC_RANGES = {
    "lead_time": (0, 1000),
    "total_of_special_requests": (0, 10),
    "previous_cancellations": (0, 50),
}
LEAD_BANDS = ((7, "0-7"), (30, "8-30"), (90, "31-90"), (180, "91-180"), (10**9, "181+"))
HIGH_BAND = 0.50
MID_BAND = 0.25


def lead_band(days: float) -> str:
    for upper, label in LEAD_BANDS:
        if days <= upper:
            return label
    return "181+"


def _logit(p: float) -> float:
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1 / (1 + z)
    z = math.exp(x)
    return z / (1 + z)


def validate_booking(booking: dict) -> dict:
    if not isinstance(booking, dict):
        raise ValueError("booking must be a JSON object")
    missing = [k for k in list(CATEGORICAL_ALLOWED) + list(NUMERIC_RANGES) + ["booking_ref"] if k not in booking]
    if missing:
        raise ValueError("missing required field(s): " + ", ".join(sorted(missing)))
    if not isinstance(booking["booking_ref"], str) or not booking["booking_ref"].strip():
        raise ValueError("booking_ref must be a non-empty string")
    clean = {"booking_ref": booking["booking_ref"].strip()}
    if "synthetic" in booking:
        if not isinstance(booking["synthetic"], bool):
            raise ValueError("synthetic flag must be true or false")
        clean["synthetic"] = booking["synthetic"]
    for name, allowed in CATEGORICAL_ALLOWED.items():
        value = booking[name]
        if value not in allowed:
            raise ValueError(f"invalid {name}={value!r}; allowed: {', '.join(sorted(allowed))}")
        clean[name] = value
    for name, (low, high) in NUMERIC_RANGES.items():
        value = booking[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number")
        if value < low or value > high or value != int(value):
            raise ValueError(f"{name} must be an integer between {low} and {high}")
        clean[name] = int(value)
    return clean


def _buckets(clean: dict) -> dict:
    out = {name: clean[name] for name in CATEGORICAL_ALLOWED}
    out["lead_band"] = lead_band(clean["lead_time"])
    out["special_requests_band"] = "0" if clean["total_of_special_requests"] == 0 else "1+"
    out["previous_cancellations_band"] = "0" if clean["previous_cancellations"] == 0 else "1+"
    return out


@dataclass
class CancelModel:
    alpha: float = 1.0
    n_rows: int = 0
    cancelled_rows: int = 0
    base_rate: float = 0.0
    tables: dict = field(default_factory=dict)

    def train(self, rows: list[dict]) -> "CancelModel":
        if not rows:
            raise ValueError("cannot train on zero rows")
        required = list(CATEGORICAL_ALLOWED) + list(NUMERIC_RANGES) + ["is_canceled"]
        missing = [c for c in required if c not in rows[0]]
        if missing:
            raise ValueError("dataset missing column(s): " + ", ".join(missing))
        tables: dict = {}
        cancelled = 0
        for row in rows:
            label = str(row["is_canceled"]).strip() == "1"
            cancelled += int(label)
            clean = {
                "market_segment": row["market_segment"],
                "deposit_type": row["deposit_type"],
                "customer_type": row["customer_type"],
                "lead_time": float(row["lead_time"]),
                "total_of_special_requests": float(row["total_of_special_requests"]),
                "previous_cancellations": float(row["previous_cancellations"]),
            }
            for name, bucket in _buckets(clean).items():
                cell = tables.setdefault(name, {}).setdefault(bucket, [0, 0])
                cell[0] += 1
                cell[1] += int(label)
        self.n_rows = len(rows)
        self.cancelled_rows = cancelled
        self.base_rate = (cancelled + self.alpha) / (len(rows) + 2 * self.alpha)
        self.tables = tables
        return self

    @classmethod
    def from_csv(cls, path: str, limit: int | None = None) -> "CancelModel":
        with open(path, newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        if limit is not None:
            rows = rows[:limit]
        return cls().train(rows)

    def decide(self, booking: dict) -> dict:
        if self.n_rows == 0:
            raise ValueError("model is not trained")
        clean = validate_booking(booking)
        base_logit = _logit(self.base_rate)
        score = base_logit
        drivers = []
        for name, bucket in _buckets(clean).items():
            cell = self.tables.get(name, {}).get(bucket)
            if cell is None:
                continue
            rate = (cell[1] + self.alpha) / (cell[0] + 2 * self.alpha)
            contribution = _logit(rate) - base_logit
            score += contribution
            drivers.append(
                {"field": name, "bucket": bucket, "log_odds_contribution": round(contribution, 4)}
            )
        probability = round(min(max(_sigmoid(score), 0.001), 0.999), 4)
        if probability >= HIGH_BAND:
            decision = "REQUIRE_DEPOSIT_AND_RECONFIRM_72H"
        elif probability >= MID_BAND:
            decision = "SEND_CONFIRMATION_AND_HOLD_ONE_NIGHT"
        else:
            decision = "CONFIRM_AS_BOOKED"
        drivers.sort(key=lambda d: d["log_odds_contribution"], reverse=True)
        return {
            "deployment": DEPLOYMENT,
            "booking_ref": clean["booking_ref"],
            "cancel_probability": probability,
            "decision": decision,
            "top_drivers": drivers[:3],
            "dataset": DATASET,
            "rows_used": self.n_rows,
            "base_cancel_rate": round(self.cancelled_rows / self.n_rows, 4),
        }


def compute_roi(assumptions: dict) -> dict:
    if not isinstance(assumptions, dict):
        raise ValueError("assumptions must be a JSON object")
    missing = [k for k in ROI_KEYS if k not in assumptions]
    if missing:
        raise ValueError("missing assumption(s): " + ", ".join(missing))
    values = {}
    for k in ROI_KEYS:
        v = assumptions[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
            raise ValueError(f"assumption {k} must be a non-negative number")
        values[k] = float(v)
    if values["share_converted_to_deposit"] > 1:
        raise ValueError("share_converted_to_deposit must be between 0 and 1")
    nights = (
        values["flagged_bookings_per_month"]
        * values["share_converted_to_deposit"]
        * values["months_per_year"]
    )
    value = nights * values["average_room_night_value_bhd"]
    return {
        "deployment": DEPLOYMENT,
        "formula": ROI_FORMULA,
        "assumptions": values,
        "annual_protected_nights": round(nights, 2),
        "annual_value_bhd": round(value, 2),
        "note": "Assumptions are inputs, not claims about any client. No client figure is asserted.",
    }
