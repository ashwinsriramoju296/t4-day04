"""Command line for the t4d4 deployment services.

Each command takes one client record, writes the decision to a JSON store,
and prints the stored event.

Examples:
  python3 -m t4d4.cli gridwindow --record @tests/fixtures/gridwindow_synthetic.json --store data/decisions.json
  python3 -m t4d4.cli cancelguard --data data/hotel_slice.csv --record '{"booking_ref": "SYN-1", ...}' --store data/decisions.json
  python3 -m t4d4.cli berthguard --record @tests/fixtures/berthguard_synthetic.json --store data/decisions.json
  python3 -m t4d4.cli roi gridwindow --assumptions '{"windows_per_week": 1, ...}'
"""

from __future__ import annotations

import argparse
import json
import sys

from . import berthguard, cancelguard, gridwindow
from .store import DecisionStore


def _load_record(raw: str) -> dict:
    if raw.startswith("@"):
        with open(raw[1:], encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            return data[0]
        return data
    return json.loads(raw)


def cmd_gridwindow(args: argparse.Namespace) -> dict:
    record = _load_record(args.record)
    decision = gridwindow.decide(record)
    return DecisionStore(args.store).append(gridwindow.DEPLOYMENT, record, decision)


def cmd_cancelguard(args: argparse.Namespace) -> dict:
    record = _load_record(args.record)
    model = cancelguard.CancelModel.from_csv(args.data, limit=args.limit)
    decision = model.decide(record)
    return DecisionStore(args.store).append(cancelguard.DEPLOYMENT, record, decision)


def cmd_berthguard(args: argparse.Namespace) -> dict:
    record = _load_record(args.record)
    decision = berthguard.decide(record)
    return DecisionStore(args.store).append(berthguard.DEPLOYMENT, record, decision)


def cmd_roi(args: argparse.Namespace) -> dict:
    assumptions = _load_record(args.assumptions)
    modules = {
        "gridwindow": gridwindow,
        "cancelguard": cancelguard,
        "berthguard": berthguard,
    }
    return modules[args.deployment].compute_roi(assumptions)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="t4d4", description="Day 4 Track 4 deployment services")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("gridwindow", help="decide one outage window and store it")
    p.add_argument("--record", required=True, help="JSON string or @path")
    p.add_argument("--store", default="data/decisions.json")
    p.set_defaults(func=cmd_gridwindow)

    p = sub.add_parser("cancelguard", help="decide one booking and store it")
    p.add_argument("--data", required=True, help="hotel bookings CSV")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--record", required=True, help="JSON string or @path")
    p.add_argument("--store", default="data/decisions.json")
    p.set_defaults(func=cmd_cancelguard)

    p = sub.add_parser("berthguard", help="decide one berth request and store it")
    p.add_argument("--record", required=True, help="JSON string or @path")
    p.add_argument("--store", default="data/decisions.json")
    p.set_defaults(func=cmd_berthguard)

    p = sub.add_parser("roi", help="evaluate a labelled ROI formula on given assumptions")
    p.add_argument("deployment", choices=["gridwindow", "cancelguard", "berthguard"])
    p.add_argument("--assumptions", required=True, help="JSON string or @path")
    p.set_defaults(func=cmd_roi)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = args.func(args)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
