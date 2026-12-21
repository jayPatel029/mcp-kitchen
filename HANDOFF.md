# Handoff

Overwrite this file at every pause. Hard limit: 30 lines. History is in Git, not here.
`scripts/check_handoff.sh` fails the check if this file is longer.

Written: 2026-12-21 | Branch: dev

## Where we are
M1 is ready for review. Eval token and add-to-cart guardrails work on SQLite.
Catalogue seeds from local dataset ids. Neon project is not created.

## Next
1. Owner reviews M1. Create Neon only if the owner approves.
2. Start M2 only after `continue`.

## Decided
- Diet mapping and allergen checks live in code.
- Tests use SQLite. Production DB remains Neon.

## Rules to remember
- Do not create Neon, push, or deploy without approval.
- Do not commit `.env`. Dataset is now in Git.
- No AI co-author lines.
