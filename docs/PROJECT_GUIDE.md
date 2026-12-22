# Project guide

Twiggy Genie is a contest project. A user asks for food in chat. The agent uses MCP tools. Code enforces diet, allergens, confirmation, and budget.

The repo can install, check, and run empty apps. The backend answers `/health`. The frontend shows a title.
M1 adds an eval token and a cart add that refuses diet and allergen breaks.
M2 adds search with ETA, closed-restaurant blocks, place order, and a status clock.
M3 adds MCP tools at `/mcp`. Place order needs a confirmation id from preview.
M4 adds Genie chat. The fake model can add a dish, preview, and place only after yes.
M5 treats restaurant descriptions as data. Hidden instructions do not change diet, allergens, or confirmation.
M6 adds a browser chat. Start a session, send `add D0001`, `preview`, then Yes.

## Change log
- 2026-12-21: Setup created. No product code.
- 2026-12-21: M0 skeleton runs. `/health` returns ok. Frontend serves.
- 2026-12-21: M1 eval token and cart guardrails.
- 2026-12-21: Dataset is committed in `data/twiggy_genie_v1/`.
- 2026-12-21: Local backend reads Neon from `.env` or `.env.local` and seeds the catalogue there.
- 2026-12-21: M2 search, cart, orders, ETA, and status simulator.
- 2026-12-21: M3 MCP tools and confirmation ids.
- 2026-12-22: M4 Genie chat with a fake model.
- 2026-12-22: M5 restaurant descriptions stay data.
- 2026-12-22: M6 Genie UI with streaming chat and a cart panel.
