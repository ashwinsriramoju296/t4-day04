# t4-day04: Track 4, Day 4 (FDAIPM)

Day 4 rotation A catch-up. Three simulated client deployments for three industries and three countries. Day 1 archetype/industry combinations (Kuwait offshore operator + Offshore, Bahrain telecom operator + Telecommunication, Monaco yacht dealer + Yachts / Car-Yacht Dealing) are not repeated.

| Piece | Deployment | Archetype client | Industry | Country | Dataset | Prototype |
|---|---|---|---|---|---|---|
| 4 | GRIDWINDOW | EU transmission system operator | Energy Storage / Transmission | EU | none (rules; synthetic fixture) | `t4d4/gridwindow.py` |
| 5 | CANCELGUARD | Bahrain hotel group | Hotel | Bahrain | Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019, 119,390 rows, 32 columns | `t4d4/cancelguard.py` |
| 6 | BERTHGUARD | Monaco marine operator | Marine / Cruise | Monaco | none (rules; synthetic fixture) | `t4d4/berthguard.py` |

Deployment plans (Archetype client, Industry, Country, Current stack, Pain, AI deployed, Dataset used, Integration approach, Before/after workflow, ROI formula with stated assumptions, Pricing, Next department, plan text, thinking skills, key insight, decision, risk killed, status): `day04/piece4_gridwindow_deployment_plan.md`, `day04/piece5_cancelguard_deployment_plan.md`, `day04/piece6_berthguard_deployment_plan.md`.

## What is real and what is not
- CANCELGUARD uses the real Kaggle Hotel Booking Demand dataset. `data/hotel_slice.csv` is the first 150 real rows; full file has 119,390 rows (read during build).
- GRIDWINDOW and BERTHGUARD use no dataset. They are deterministic rule services, not trained models. Their test inputs are synthetic fixtures with `"synthetic": true` in the file, and the modules reject any record that is not marked synthetic.
- ROI is a formula only. Assumptions are named inputs, not claimed client numbers. No client names, client data, or invented figures appear here.
- Prices are proposed list prices for these deployment plans, not observed market prices.

## Layout
```
t4d4/__init__.py
t4d4/store.py        JSON decision store (atomic append, event ids, UTC time)
t4d4/gridwindow.py   GRIDWINDOW (EU grid operator)
t4d4/cancelguard.py  CANCELGUARD (Bahrain hotel group, real dataset)
t4d4/berthguard.py   BERTHGUARD (Monaco marine operator)
t4d4/cli.py          CLI: gridwindow, cancelguard, berthguard, roi
tests/               unittest suite (26 tests) + synthetic fixtures
data/                real Hotel Booking Demand slice + MANIFEST.md
scripts/fetch_datasets.py  rebuild slice from public Kaggle URL
day04/               one deployment plan per deployment
```

## Run
```
cd t4-day04
python3 -m unittest discover -s tests -t . -v
python3 -m t4d4.cli gridwindow --record @tests/fixtures/gridwindow_synthetic.json --store data/decisions.json
python3 -m t4d4.cli cancelguard --data data/hotel_slice.csv --record '{"booking_ref":"SYN-1","synthetic":true,"market_segment":"Online TA","deposit_type":"No Deposit","customer_type":"Transient","lead_time":200,"total_of_special_requests":0,"previous_cancellations":0}' --store data/decisions.json
python3 -m t4d4.cli berthguard --record @tests/fixtures/berthguard_synthetic.json --store data/decisions.json
```
Python 3.12, standard library only. No install step.

## Test result (real output, run 2026-12-24)
```
$ python3 -m unittest discover -s tests -t . 
----------------------------------------------------------------------
Ran 26 tests in 0.020s

OK
```

## Hosted live link
BLOCKED-TOOL: no hosting provider or deploy credential is available in this run, so no live hosted link exists. The repo is the working artifact: `https://github.com/ashwinsriramoju296/t4-day04`. Each deployment runs as a service module and CLI that takes one client record and writes the decision back to a JSON store.

## SHA256 of committed data slice
```
3655301718fd788ca60673ffd070cfe297963d8274e2f22d47fbb0806d3ff98b  data/hotel_slice.csv
```
