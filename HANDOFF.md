# Handoff

Overwrite this file at every pause. Hard limit: 30 lines. History is in Git, not here.
`scripts/check_handoff.sh` fails the check if this file is longer.

Written: 2026-12-21 | Branch: dev

## Where we are
M2 is ready for review. Search, cart, orders, ETA, closed restaurants, and the status simulator work.
Neon catalogue is seeded. Tests use SQLite.

## Next
1. Owner reviews M2. Try one search and one order locally.
2. Start M3 only after `continue`.

## Decided
- ETA uses haversine, 20 km/h, city centres for eval users.
- One cart stays at one restaurant.
- Order status is computed from age, 30 seconds per step.
- Confirmation ids stay in M3.

## Rules to remember
- Do not push or deploy without approval.
- Do not commit `.env` or `.env.local`. Dataset is in Git.
- No AI co-author lines.
