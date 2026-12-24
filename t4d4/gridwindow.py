"""GRIDWINDOW: outage-window decision service for an EU grid operator.

Archetype: EU transmission system operator. Industry: Energy Storage / Transmission.
Dataset: none. The service is a deterministic weighted-constraint scorer, not a
trained model. Every input record must be marked "synthetic": true because the
repo ships a synthetic test fixture, not client data.
"""

from __future__ import annotations

import math

DEPLOYMENT = "GRIDWINDOW"
DATASET = "none (weighted-constraint rules; synthetic test fixture only)"

ROI_FORMULA = (
    "annual_hours_saved = windows_per_week * hours_saved_per_window * weeks_per_year; "
    "annual_value_eur = annual_hours_saved * loaded_hourly_cost_eur"
)
ROI_KEYS = ("windows_per_week", "hours_saved_per_window", "weeks_per_year", "loaded_hourly_cost_eur")

RENEWABLE_BAND = {"low": 1.0, "medium": 0.6, "high": 0.2}
WEIGHTS = {
    "headroom": 0.30,
    "renewables": 0.25,
    "weather": 0.20,
    "crew": 0.15,
    "criticality": 0.10,
}


def validate_record(record: dict) -> dict:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    if record.get("synthetic") is not True:
        raise ValueError("gridwindow inputs must be marked synthetic: true (no real client data)")
    for key in (
        "substation_ref",
        "window_start_hour",
        "window_hours",
        "load_headroom_pct",
        "renewables_forecast_band",
        "crew_available",
        "asset_criticality",
        "weather_risk",
    ):
        if key not in record:
            raise ValueError(f"missing required field: {key}")
    if not isinstance(record["substation_ref"], str) or not record["substation_ref"].strip():
        raise ValueError("substation_ref must be a non-empty string")
    start = _number("window_start_hour", record, 0, 23)
    hours = _number("window_hours", record, 1, 12)
    if start + hours > 24:
        raise ValueError("window must end by hour 24")
    headroom = _number("load_headroom_pct", record, 0, 100)
    band = record["renewables_forecast_band"]
    if band not in RENEWABLE_BAND:
        raise ValueError("renewables_forecast_band must be low, medium, or high")
    if not isinstance(record["crew_available"], bool):
        raise ValueError("crew_available must be true or false")
    criticality = _number("asset_criticality", record, 1, 5)
    risk = _number("weather_risk", record, 0, 1)
    return {
        "synthetic": True,
        "substation_ref": record["substation_ref"].strip(),
        "window_start_hour": int(start),
        "window_hours": int(hours),
        "load_headroom_pct": headroom,
        "renewables_forecast_band": band,
        "crew_available": record["crew_available"],
        "asset_criticality": int(criticality),
        "weather_risk": risk,
    }


def _number(name: str, record: dict, low: float, high: float) -> float:
    value = record[name]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if value < low or value > high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return float(value)


def decide(record: dict) -> dict:
    clean = validate_record(record)
    headroom = min(clean["load_headroom_pct"] / 30.0, 1.0)
    renewables = RENEWABLE_BAND[clean["renewables_forecast_band"]]
    weather = 1.0 - clean["weather_risk"]
    crew = 1.0 if clean["crew_available"] else 0.0
    criticality = (clean["asset_criticality"] - 1) / 4.0
    score = (
        WEIGHTS["headroom"] * headroom
        + WEIGHTS["renewables"] * renewables
        + WEIGHTS["weather"] * weather
        + WEIGHTS["crew"] * crew
        + WEIGHTS["criticality"] * criticality
    )
    score = round(score, 4)
    reasons = []
    if not clean["crew_available"]:
        decision = "HOLD_WINDOW"
        reasons.append("no crew available in the requested window")
    elif clean["weather_risk"] >= 0.7:
        decision = "HOLD_WINDOW"
        reasons.append("weather risk 0.70 or above blocks planned outage")
    elif score >= 0.60:
        decision = "APPROVE_WINDOW"
        reasons.append("score at or above 0.60")
    elif score >= 0.40:
        decision = "HOLD_WINDOW"
        reasons.append("score between 0.40 and 0.60; re-check next candidate window")
    else:
        decision = "ESCALATE_TO_PLANNING"
        reasons.append("score below 0.40; needs planner review")
    return {
        "deployment": DEPLOYMENT,
        "decision": decision,
        "window_score": score,
        "reasons": reasons,
        "substation_ref": clean["substation_ref"],
        "dataset": DATASET,
        "components": {
            "headroom": round(headroom, 4),
            "renewables": renewables,
            "weather": round(weather, 4),
            "crew": crew,
            "criticality": round(criticality, 4),
        },
    }


def compute_roi(assumptions: dict) -> dict:
    values = _validate_roi(assumptions, ROI_KEYS)
    hours = values["windows_per_week"] * values["hours_saved_per_window"] * values["weeks_per_year"]
    value = hours * values["loaded_hourly_cost_eur"]
    return {
        "deployment": DEPLOYMENT,
        "formula": ROI_FORMULA,
        "assumptions": values,
        "annual_hours_saved": round(hours, 2),
        "annual_value_eur": round(value, 2),
        "note": "Assumptions are inputs, not claims about any client. No client figure is asserted.",
    }


def _validate_roi(assumptions: dict, keys: tuple) -> dict:
    if not isinstance(assumptions, dict):
        raise ValueError("assumptions must be a JSON object")
    missing = [k for k in keys if k not in assumptions]
    if missing:
        raise ValueError("missing assumption(s): " + ", ".join(missing))
    out = {}
    for k in keys:
        v = assumptions[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
            raise ValueError(f"assumption {k} must be a non-negative number")
        out[k] = float(v)
    return out
