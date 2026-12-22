# Handoff

Overwrite this file at every pause. Hard limit: 30 lines. History is in Git, not here.
`scripts/check_handoff.sh` fails the check if this file is longer.

Written: 2026-12-22 | Branch: dev

## Where we are
M6 is ready for review. The Vite UI streams Genie chat, shows tool calls and the cart,
and places an order only after Yes.

## Next
1. Owner opens `http://127.0.0.1:5173` and places one demo order.
2. Start M7 only after `continue`.

## Decided
- Vite proxies `/api` to the backend. No secrets in the frontend.
- Fake model only. No live Groq or Gemini calls.
- Yes button sends `yes` after preview.

## Rules to remember
- Do not push or deploy without approval.
- Do not commit `.env` or `.env.local`. Dataset is in Git.
- No AI co-author lines.
- No live Groq or Gemini calls without approval.
