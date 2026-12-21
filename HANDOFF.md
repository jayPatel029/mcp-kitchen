# Handoff

Overwrite this file at every pause. Hard limit: 30 lines. History is in Git, not here.
`scripts/check_handoff.sh` fails the check if this file is longer.

Written: 2026-12-21 | Branch: dev

## Where we are
M1 is ready for review. Eval token and add-to-cart guardrails work.
Neon project `sparkling-art-67032983` is linked. Catalogue is seeded there.

## Next
1. Owner reviews M1.
2. Start M2 only after `continue`.

## Decided
- Diet mapping and allergen checks live in code.
- Tests use SQLite. Local run uses Neon from `.env` or `.env.local`.
- Dataset is committed in `data/twiggy_genie_v1/`.

## Rules to remember
- Do not push or deploy without approval.
- Do not commit `.env` or `.env.local`. Dataset is now in Git.
- No AI co-author lines.
