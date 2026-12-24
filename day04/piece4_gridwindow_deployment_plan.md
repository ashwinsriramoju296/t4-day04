# Piece 4 deployment plan: GRIDWINDOW

- **Deployment name:** GRIDWINDOW
- **Track / Piece:** Track 4 (FDAIPM, forward deployed AI product manager), Day 4, Piece 4
- **Archetype client:** EU transmission system operator (sector archetype only; no real client named)
- **Industry (primary):** Energy Storage / Transmission
- **Country:** EU
- **Dataset used:** none. The service is a deterministic weighted-constraint scorer. Test inputs are a clearly labelled synthetic fixture (`tests/fixtures/gridwindow_synthetic.json`, `"synthetic": true`).

## Current stack
Outage planner spreadsheet, SCADA alarm list, a renewable-forecast portal, a crew roster in a separate planning tool, and email approval chains. The planner reads each system and copies key values into the spreadsheet.

## Pain
Planned substation outages need a window where load headroom is high, renewable curtailment risk is low, weather risk is low, and a crew is free. The planner checks these across four systems by hand for each candidate window. Conflicts (crew not free, forecast band shifts, weather alert) are often found late, and the same reasoning is not recorded in one place. The operator also lacks an audit trail that shows why a window was approved or held.

## AI deployed
A deterministic weighted-constraint decision service. Inputs: substation reference, start hour, duration, load headroom percent, renewable forecast band (low, medium, high), crew availability, asset criticality (1-5), and weather risk (0-1). The service returns a 0-1 window score with component breakdown and one decision: APPROVE_WINDOW (score 0.60 or above), HOLD_WINDOW (score 0.40-0.60, no crew, or weather risk 0.70 or above), or ESCALATE_TO_PLANNING (score below 0.40). It is a rule-based decision service, not a trained model, and the plan says so to the client.

## Integration approach
Phase 1 (pilot): the planner calls the CLI with one outage request as JSON; the service writes the decision event to an append-only JSON store (`data/decisions.json`) with a timestamp and an event id. Phase 2: wrap the module in an internal REST endpoint behind the operator's network; the outage form calls it on submit and shows score, components, and reasons. Phase 3: write the decision back to the planning sheet row. No client data leaves the operator's network in any phase.

## Before/after workflow
Before: planner opens four systems, copies values into the spreadsheet, judges the window by experience, records approve or hold in email. After: planner fills one form; the service returns a scored decision, its reasons, and an event id in the same interaction; the planner overrides only with a written reason. The decision record becomes the audit trail.

## ROI formula and assumptions
Formula (as coded in `t4d4/gridwindow.py`):

`annual_hours_saved = windows_per_week * hours_saved_per_window * weeks_per_year`
`annual_value_eur = annual_hours_saved * loaded_hourly_cost_eur`

Stated assumptions, each set with the client during the pilot and labelled as an assumption:
- `windows_per_week`: number of outage windows reviewed per week (assumption; count from the client's planner log).
- `hours_saved_per_window`: planner hours saved per window (assumption; time a window review before and after).
- `weeks_per_year`: working weeks in the planning year (assumption).
- `loaded_hourly_cost_eur`: loaded planner hourly cost in EUR (assumption; from the client's finance team).
No client figure is claimed in this repo. `python3 -m t4d4.cli roi gridwindow --assumptions '{...}'` evaluates the formula on the client's own inputs.

## Pricing (EUR)
Proposed list prices for this deployment plan, not observed market prices: **EUR 18,000** one-time setup and integration with one planning workflow; **EUR 2,400 per month** per control area; optional REST endpoint phase quoted separately.

## Next department to expand
Grid planning and procurement: the same decision events can feed a procurement view of planned outages versus maintenance contracts and spare-part lead times.

## Deployment plan text
Week 0, scoping with the outage planning lead: agree the eight input fields, the two score thresholds, and the evidence that a window decision needs. Output: one signed field map and a pilot charter that names one planning team.

Weeks 1-2, shadow mode: the planner keeps the existing spreadsheet process and also calls the CLI for each candidate window. The team compares the service decision with its own choice and logs disagreements. No decision changes because of the service. Output: disagreement list, threshold check.

Weeks 3-4, live advisory: the service decision and its reasons appear on the outage request form. The planner can override, and every override needs a reason in the JSON store. Output: first audit trail of approve, hold, and escalate decisions.

Weeks 5-6, integration: the outage form calls the service on submit; decisions write back to the planning sheet row. The same JSON store backs a weekly review of held windows.

Weeks 7-8, handover and review: train two planners and one IT contact, hand over the runbook, and review the ROI formula with the client's own measured inputs. If the planner still overrides most decisions, the plan is to revise the weights before any expansion. Exit criteria: the planning team uses the service for all new outage requests and the audit store is complete for the pilot period.

## Thinking skills (5)
Constraint, Systems, Sequential, Decision, Economic.

## Key insight
Outage windows fail late because the constraints live in four systems and one person's head, so one scored, recorded decision per request removes the late surprise and creates an audit trail.

## Decision
Ship a transparent weighted-constraint scorer with an override reason field, not a learned model, because the operator must defend every approve and hold decision to its regulator and its own planners.

## Risk killed
The risk of an unexplainable approval on a critical asset is killed by returning the five score components and a stored event id for every decision.

## Status
PASS. Prototype and 26-test suite for the repo pass locally; hosted live link is BLOCKED-TOOL (see README).
