# Piece 6 deployment plan: BERTHGUARD

- **Deployment name:** BERTHGUARD
- **Track / Piece:** Track 4 (FDAIPM, forward deployed AI product manager), Day 4, Piece 6
- **Archetype client:** Monaco marine operator (sector archetype only; no real client named)
- **Industry (primary):** Marine / Cruise
- **Country:** Monaco
- **Dataset used:** none. The service is a deterministic safety-window rule scorer. Test inputs are a clearly labelled synthetic fixture (`tests/fixtures/berthguard_synthetic.json`, `"synthetic": true`).

## Current stack
Berth allocation spreadsheet, VHF radio, a public weather and sea-state feed, and a paper arrival log. The berth coordinator confirms vessels by phone and email.

## Pain
Berth requests arrive with vessel length overall, requested date, stay length, and expected conditions. The coordinator checks berth length limit, wind, wave, visibility, and pilot availability by hand from three sources. Double-booking happens when a conditional slot is treated as confirmed, and a vessel can be told to come in when conditions are above the operator's safety limits. The operator cannot show a regulator or insurer how the go/no-go decision was made.

## AI deployed
A deterministic safety-window decision service. Inputs: vessel reference, berth id, requested date, vessel LOA in metres, berth max LOA in metres, stay in hours, wind in knots, wave height in metres, visibility in kilometres, and pilot availability. Decisions: ASSIGN_BERTH, CONDITIONAL_BERTH_HOLD (conditions between the soft limits of 18 kn / 1.0 m and the hard limits), HOLD_NO_PILOT, DECLINE_BERTH_TOO_SMALL, or DECLINE_WEATHER (wind above 25 kn, wave above 1.5 m, or visibility below 2 km). It is a rule-based decision service, not a trained model, and the plan says so to the client.

## Integration approach
Phase 1 (pilot): the berth coordinator calls the CLI with one request JSON; the service writes the decision to the JSON store (`data/decisions.json`) with an event id and returns reasons. Phase 2: a small internal form on the berth desk calls the service on submit and shows the decision and reasons. Phase 3: an API endpoint is opened to port agents or tender operators so requests arrive as structured records. No vessel personal data is processed; only operational descriptors.

## Before/after workflow
Before: coordinator reads weather feed, checks spreadsheet for the berth and the vessel size, calls the pilot, and replies by email; conditional holds are not tracked. After: coordinator enters or receives one request record; the service returns a decision and its reasons in one step; CONDITIONAL_BERTH_HOLD slots are re-checked six hours before arrival; every decision is logged.

## ROI formula and assumptions
Formula (as coded in `t4d4/berthguard.py`):

`avoided_conflicts_per_year = conflicts_per_month * conflicts_prevented_share * months_per_year`
`annual_value_eur = avoided_conflicts_per_year * cost_per_conflict_eur`

Stated assumptions, each set with the client during the pilot and labelled as an assumption:
- `conflicts_per_month`: berth or slot conflicts recorded per month (assumption; from the coordinator's log during shadow mode).
- `conflicts_prevented_share`: share of conflicts the rule service would have caught (assumption; measured by replaying logged requests, between 0 and 1).
- `months_per_year`: months in the operating year (assumption).
- `cost_per_conflict_eur`: cost of one conflict in EUR, including delay, re-berthing and extra fuel or tender time (assumption; from the client's operations finance).
No client figure is claimed in this repo. `python3 -m t4d4.cli roi berthguard --assumptions '{...}'` evaluates the formula on the client's own inputs.

## Pricing (EUR)
Proposed list prices for this deployment plan, not observed market prices: **EUR 12,000** one-time setup and rule calibration with the operator's safety officer; **EUR 1,500 per month** per berth desk; additional desks quoted per desk.

## Next department to expand
Safety and harbour operations: the same decision log feeds incident review, insurer reporting, and a weather-window analytics view for the operations director.

## Deployment plan text
Week 0, scoping with the operations manager and the safety officer: confirm the safety limits already used by the operator (hard and soft wind, wave, visibility, and LOA rule) and map them to service inputs. Output: signed rule sheet and a pilot charter for one berth desk.

Weeks 1-2, shadow mode: the coordinator logs each real request and runs the CLI with a synthetic or anonymised copy of the same fields. The team compares the service decision with the actual outcome and notes any rule mismatch. No berth decision changes because of the service.

Weeks 3-4, live advisory: the coordinator calls the service before confirming each request; the decision and reasons are shown to the vessel or agent. Conditional holds are re-checked on the six-hour mark.

Weeks 5-6, desk form: a simple internal form replaces the CLI call for daily use; every submit writes one event to the JSON store, and the coordinator can pull the log for the week.

Weeks 7-8, review and handover: train the desk team, review rule mismatches with the safety officer, and evaluate the ROI formula with the client's own measured inputs. Exit criteria: the desk uses the service for all new berth requests and the decision log covers the pilot period with no unrecorded override.

## Thinking skills (5)
Safety, Constraint, Sequential, Inversion, Empathy.

## Key insight
Berth conflicts come from conditional slots that no one re-checks, so a rule service that returns a hold with a six-hour re-check and logs every decision prevents more trouble than a faster booking tool.

## Decision
Use hard safety limits as refusals and soft limits as conditional holds, and keep final confirmation with the berth coordinator.

## Risk killed
The risk of a vessel entering above safety limits is killed by a hard-coded decline on wind, wave, and visibility limits that no operator UI can bypass.

## Status
PASS. Prototype and tests run locally; hosted live link is BLOCKED-TOOL (see README).
