# Handoff

Overwrite this file at every pause. Hard limit: 30 lines. History is in Git, not here.
`scripts/check_handoff.sh` fails the check if this file is longer.

Written: 2026-12-21 | Branch: dev

## Where we are
M3 is ready for review. Eight MCP tools work at `/mcp` with the eval bearer token.
`place_order` needs a confirmation id from `preview_order`. Tests use SQLite.

## Next
1. Owner calls one tool from MCP Inspector or Cursor.
2. Start M4 only after `continue`.

## Decided
- Official MCP SDK, Streamable HTTP at `/mcp`.
- Confirmation id: 10 minutes, single use, bound to user and cart.
- HTTP place order uses the same confirmation check.

## Rules to remember
- Do not push or deploy without approval.
- Do not commit `.env` or `.env.local`. Dataset is in Git.
- No AI co-author lines.
