# Learning notes

For each topic: What it is / Where used / Why / What it does NOT do / Interview question.

## Entries
### Project setup (setup)
- What it is: repo rules, check command, and milestone files before product code.
- Where used: this repository.
- Why: a new session can start from AGENTS.md, HANDOFF.md, and STATUS.md.
- What it does NOT do: it does not order food or run MCP tools.
- Interview question: Why does setup stop before M0?

### Skeleton app (M0)
- What it is: empty FastAPI app with `/health`, empty React page, and `make check`.
- Where used: `backend/src/twiggy/main.py`, `frontend/src/App.tsx`, `Makefile`.
- Why: later milestones need a repo that already installs, tests, and starts.
- What it does NOT do: search, cart, MCP tools, or chat.
- Interview question: Why must the Python package be importable by uvicorn, not only by pytest?

### Diet and allergen guardrails (M1)
- What it is: code checks before a dish enters the cart.
- Where used: `backend/src/twiggy/diet.py`, `POST /api/cart/add`.
- Why: hidden tests will try allergen and diet traps. A prompt is not enough.
- What it does NOT do: it does not place orders or run MCP tools yet.
- Interview question: Why must `place_order` repeat the same checks later?

### Neon Postgres (M1)
- What it is: hosted Postgres. The app reads `DATABASE_URL` from `.env` or `.env.local`.
- Where used: `backend/src/twiggy/db.py`, `neon.ts`.
- Why: v1 stores the catalogue, users, and carts in Neon. Tests still use SQLite.
- What it does NOT do: it does not put the database URL in Git or in the browser.
- Interview question: Why use the pooled URL for app queries and the unpooled URL for `CREATE TABLE`?

### Commerce search, ETA, and orders (M2)
- What it is: restaurant search, cart, place order, and a status clock.
- Where used: `backend/src/twiggy/search.py`, `eta.py`, `orders.py`, `main.py`.
- Why: the contest needs ETA filters, closed-restaurant blocks, and a visible order lifecycle.
- What it does NOT do: it does not issue confirmation ids or run MCP tools.
- Interview question: Why is ETA travel rounded up, and why does a 30-minute search drop Mumbai restaurants for a Bengaluru user?

### MCP tools and confirmation ids (M3)
- What it is: eight MCP tools at `/mcp`, plus a 10-minute single-use confirmation id.
- Where used: `backend/src/twiggy/mcp_app.py`, `confirm.py`, `commerce.py`.
- Why: contest clients call `/mcp` with the eval token. `place_order` must not skip preview.
- What it does NOT do: it does not run Genie chat or hide restaurant prompt injections.
- Interview question: Why is the confirmation id bound to both the user and the cart hash?
