"""Fetch the real dataset used by t4-day04 (Hotel Booking Demand) and rebuild the slice.

Usage:
  python3 scripts/fetch_datasets.py --out data/full

The committed `data/hotel_slice.csv` is the first 150 data rows of the real
`hotel_bookings.csv` from the public Kaggle zip. No simulated rows.
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import urllib.request
import zipfile

HOTEL_URL = "https://www.kaggle.com/api/v1/datasets/download/jessemostipak/hotel-booking-demand"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/full")
    parser.add_argument("--slice-rows", type=int, default=150)
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    req = urllib.request.Request(HOTEL_URL, headers={"User-Agent": "curl/8"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        blob = resp.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        data = zf.read("hotel_bookings.csv")
    full_path = os.path.join(args.out, "hotel_bookings.csv")
    with open(full_path, "wb") as handle:
        handle.write(data)
    with open(full_path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    print("full rows:", len(rows))
    with open("data/hotel_slice.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows[: args.slice_rows])
    print("slice rows written:", min(args.slice_rows, len(rows)))


if __name__ == "__main__":
    main()
