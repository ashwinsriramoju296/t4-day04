"""BERTHGUARD: berth decision service for a Monaco marine operator.

Archetype: Monaco marine operator. Industry: Marine / Cruise.
Dataset: none. Deterministic safety-window rules, not a trained model. Every input
record must be marked "synthetic": true because the repo ships a synthetic fixture.
"""

from __future__ import annotations

import math

DEPLOYMENT = "BERTHGUARD"
DATASET = "none (safety-window rules; synthetic test fixture only)"

ROI_FORMULA = (
    "avoided_conflicts_per_year = conflicts_per_month * conflicts_prevented_share * months_per_year; "
    "annual_value_eur = avoided_conflicts_per_year * cost_per_conflict_eur"
)
ROI_KEYS = ("conflicts_per_month", "conflicts_prevented_share", "months_per_year", "cost_per_conflict_eur")

WIND_KNOTS_HARD = 25.0
WIND_KNOTS_SOFT = 18.0
WAVE_M_HARD = 1.5
WAVE_M_SOFT = 1.0
VISIBILITY_KM_MIN = 2.0


def validate_record(record: dict) -> dict:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    if record.get("synthetic") is not True:
        raise ValueError("berthguard inputs must be marked synthetic: true (no real client data)")
    for key in (
        "vessel_ref",
        "berth_id",
        "requested_date",
        "loa_m",
        "berth_max_loa_m",
        "stay_hours",
        "wind_knots",
        "wave_m",
        "visibility_km",
        "pilot_available",
    ):
        if key not in record:
            raise ValueError(f"missing required field: {key}")
    for key in ("vessel_ref", "berth_id"):
        if not isinstance(record[key], str) or not record[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    date = record["requested_date"]
    if not isinstance(date, str) or len(date) != 10 or date[4] != "-" or date[7] != "-":
        raise ValueError("requested_date must be YYYY-MM-DD")
    if not isinstance(record["pilot_available"], bool):
        raise ValueError("pilot_available must be true or false")
    clean = {
        "synthetic": True,
        "vessel_ref": record["vessel_ref"].strip(),
        "berth_id": record["berth_id"].strip(),
        "requested_date": date,
        "loa_m": _number("loa_m", record, 1, 400),
        "berth_max_loa_m": _number("berth_max_loa_m", record, 1, 400),
        "stay_hours": _number("stay_hours", record, 0.5, 72),
        "wind_knots": _number("wind_knots", record, 0, 100),
        "wave_m": _number("wave_m", record, 0, 15),
        "visibility_km": _number("visibility_km", record, 0, 50),
        "pilot_available": record["pilot_available"],
    }
    return clean


def _number(name: str, record: dict, low: float, high: float) -> float:
    value = record[name]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if value < low or value > high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return float(value)


def decide(record: dict) -> dict:
    clean = validate_record(record)
    reasons = []
    if clean["loa_m"] > clean["berth_max_loa_m"]:
        decision = "DECLINE_BERTH_TOO_SMALL"
        reasons.append(f"LOA {clean['loa_m']} m exceeds berth limit {clean['berth_max_loa_m']} m")
    elif clean["wind_knots"] > WIND_KNOTS_HARD:
        decision = "DECLINE_WEATHER"
        reasons.append(f"wind {clean['wind_knots']} kn is above the {WIND_KNOTS_HARD} kn hard limit")
    elif clean["wave_m"] > WAVE_M_HARD:
        decision = "DECLINE_WEATHER"
        reasons.append(f"wave {clean['wave_m']} m is above the {WAVE_M_HARD} m hard limit")
    elif clean["visibility_km"] < VISIBILITY_KM_MIN:
        decision = "DECLINE_WEATHER"
        reasons.append(f"visibility {clean['visibility_km']} km is below the {VISIBILITY_KM_MIN} km minimum")
    elif not clean["pilot_available"]:
        decision = "HOLD_NO_PILOT"
        reasons.append("no pilot available for the requested slot")
    elif clean["wind_knots"] > WIND_KNOTS_SOFT or clean["wave_m"] > WAVE_M_SOFT:
        decision = "CONDITIONAL_BERTH_HOLD"
        reasons.append(
            f"conditions are between the soft ({WIND_KNOTS_SOFT} kn, {WAVE_M_SOFT} m) "
            "and hard limits; confirm again 6 hours before arrival"
        )
    else:
        decision = "ASSIGN_BERTH"
        reasons.append("size, pilot, and weather checks all pass")
    return {
        "deployment": DEPLOYMENT,
        "vessel_ref": clean["vessel_ref"],
        "berth_id": clean["berth_id"],
        "requested_date": clean["requested_date"],
        "decision": decision,
        "reasons": reasons,
        "dataset": DATASET,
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
    if values["conflicts_prevented_share"] > 1:
        raise ValueError("conflicts_prevented_share must be between 0 and 1")
    conflicts = (
        values["conflicts_per_month"]
        * values["conflicts_prevented_share"]
        * values["months_per_year"]
    )
    value = conflicts * values["cost_per_conflict_eur"]
    return {
        "deployment": DEPLOYMENT,
        "formula": ROI_FORMULA,
        "assumptions": values,
        "avoided_conflicts_per_year": round(conflicts, 2),
        "annual_value_eur": round(value, 2),
        "note": "Assumptions are inputs, not claims about any client. No client figure is asserted.",
    }
