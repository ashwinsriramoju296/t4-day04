# Data manifest: t4-day04

| Deployment | Dataset used | Source | Real rows read | Committed slice |
|---|---|---|---|---|
| GRIDWINDOW (EU grid operator) | none | No public dataset is used. The service is a weighted-constraint rule scorer. Inputs in tests and fixtures are clearly marked `"synthetic": true`. | 0 | `tests/fixtures/gridwindow_synthetic.json` (synthetic) |
| CANCELGUARD (Bahrain hotel group) | Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019, 119,390 rows, 32 columns | `https://www.kaggle.com/api/v1/datasets/download/jessemostipak/hotel-booking-demand` | 150 (and the full file has 119,390 rows) | `data/hotel_slice.csv` = first 150 data rows, read 2026-12-24 |
| BERTHGUARD (Monaco marine operator) | none | No public dataset is used. The service is a deterministic safety-window rule scorer. Inputs in tests and fixtures are clearly marked `"synthetic": true`. | 0 | `tests/fixtures/berthguard_synthetic.json` (synthetic) |

## Notes
- Full-data counts from the build check (not committed): Hotel Booking Demand has 119,390 rows, 44,224 cancelled, base rate 37.0%. City Hotel: 41.7% cancel. Resort Hotel: 27.8% cancel. Groups segment: 61.1% cancel. Lead time 181+ days: 57.0% cancel. Deposit type "Non Refund": 99.4% cancel (source-file quirk).
- No other dataset is used. No client data, client names, or client numbers appear in this repo.
- Rebuild with `python3 scripts/fetch_datasets.py --out data/full`.
