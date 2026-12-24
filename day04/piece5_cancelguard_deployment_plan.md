# Piece 5 deployment plan: CANCELGUARD

- **Deployment name:** CANCELGUARD
- **Track / Piece:** Track 4 (FDAIPM, forward deployed AI product manager), Day 4, Piece 5
- **Archetype client:** Bahrain hotel group (sector archetype only; no real client named)
- **Industry (primary):** Hotel
- **Country:** Bahrain
- **Dataset used:** Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019, 119,390 rows, 32 columns. Full file read during build: 119,390 rows, 44,224 cancelled, 37.0% cancel. Repo slice: first 150 real rows (`data/hotel_slice.csv`).

## Current stack
Property management system (PMS) with a channel manager feeding online travel agencies, a deposit-rule spreadsheet per property, and manual confirmation emails. Cancellation reports are pulled weekly.

## Pain
Long-lead online agency reservations cancel late and leave rooms stranded close to arrival. Each property applies deposit and confirmation rules differently, and the group has no shared view of which incoming bookings are high risk. Revenue managers learn about cancellations after the fact and cannot see which channel or lead-time band is driving them.

## AI deployed
A smoothed naive-Bayes cancellation scorecard over market segment, deposit type, customer type, lead-time band, special-request band, and previous-cancellation band. Output per booking: cancel probability, HIGH (0.50 or above), MID (0.25 to 0.50), or LOW (below 0.25), top three drivers, and one decision: REQUIRE_DEPOSIT_AND_RECONFIRM_72H, SEND_CONFIRMATION_AND_HOLD_ONE_NIGHT, or CONFIRM_AS_BOOKED. Scores are ranking signals, not calibrated probabilities, and the plan states this to the client.

## Integration approach
Phase 1 (pilot): a webhook or nightly export from the PMS sends new and changed bookings as JSON records to the service; the service writes each decision to a JSON store (`data/decisions.json`) and prints or returns the decision. Phase 2: the PMS booking record gets a read-only risk band and next action; the reservations agent decides. Phase 3: the reservation confirmation email template gains a branch for MID and HIGH bookings, still sent only after agent approval. No guest personal data is needed beyond booking reference and booking descriptors.

## Before/after workflow
Before: reservation agent confirms every booking the same way; weekly report shows cancellations after they happen. After: each new booking gets a band and a suggested action at creation; agents work HIGH bookings first for deposit and 72-hour reconfirmation; the weekly review uses the decision store to see which segments drive risk.

## ROI formula and assumptions
Formula (as coded in `t4d4/cancelguard.py`):

`annual_protected_nights = flagged_bookings_per_month * share_converted_to_deposit * months_per_year`
`annual_value_bhd = annual_protected_nights * average_room_night_value_bhd`

Stated assumptions, each set with the client during the pilot and labelled as an assumption:
- `flagged_bookings_per_month`: bookings flagged HIGH per month (assumption; from the service log during shadow mode).
- `share_converted_to_deposit`: share of flagged bookings that accept a deposit or extra confirmation and keep the room (assumption; measured in pilot, between 0 and 1).
- `months_per_year`: months in the operating year (assumption).
- `average_room_night_value_bhd`: average room-night value in BHD (assumption; from the client's finance data).
No client figure is claimed in this repo. `python3 -m t4d4.cli roi cancelguard --assumptions '{...}'` evaluates the formula on the client's own inputs.

## Pricing (BHD)
Proposed list prices for this deployment plan, not observed market prices: **BHD 1,800** one-time setup and PMS mapping; **BHD 320 per month** per property; group bundle for five or more properties quoted after scoping.

## Next department to expand
Revenue management and distribution: the same risk bands feed channel-mix decisions (which agency segments to cap) and a monthly cancellation dashboard.

## Deployment plan text
Week 0, scoping with the group revenue director: agree the six booking fields available from the PMS, the three bands, and which policy each band maps to. Output: field map and a pilot charter for two properties.

Weeks 1-2, shadow mode: the service scores every new booking from an export; agents do not see scores. The team measures the HIGH rate, checks that records are valid, and confirms the band distribution against last year's cancellations.

Weeks 3-5, live advisory on two properties: the risk band and suggested action appear in the booking note. Agents accept, change, or ignore the suggestion and record why. No guest is refused a booking by the service.

Weeks 6-8, policy tightening and review: agreed deposit and reconfirmation rules are applied to HIGH bookings after agent approval; the group reviews the decision store weekly and checks the ROI formula with its own measured inputs. Note on data: the source dataset labels "Non Refund" bookings as 99.4% cancelled, a known quirk, so the service is never used to force non-refundable deposits and deposit type stays a human policy choice.

Exit criteria: two properties run live advisory for four weeks, the decision store is complete, and the revenue director asks to extend to the remaining properties or to stop.

## Thinking skills (5)
Economic, Sequential, Systems, Probabilistic, Decision.

## Key insight
Hotel groups lose rooms late because every booking gets the same confirmation path, so a banded cancellation score with one action per booking moves deposit conversations to the moment the booking is made.

## Decision
Deploy the service in advisory mode first and never let it auto-refuse or auto-convert a booking, because a false HIGH costs a guest relationship.

## Risk killed
The risk of the source-data quirk driving bad deposit policy is killed by keeping deposit type a human choice and flagging the 99.4% Non Refund quirk in the product notes.

## Status
PASS. Prototype and tests run locally on the real 150-row Hotel Booking Demand slice; hosted live link is BLOCKED-TOOL (see README).
