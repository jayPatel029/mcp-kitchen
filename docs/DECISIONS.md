# Decisions

Format: Choice / Alternatives / Reason / Downside.

## D-001: Stack
- Choice: FastAPI + official MCP Python SDK; React + Vite; Neon Postgres.
- Alternatives: TypeScript Next.js + Node; Supabase; MongoDB.
- Reason: Owner chose FastAPI, then React Vite, and accepted Neon.
- Downside: Two languages in one repo.

## D-002: Models
- Choice: Groq free tier first, Gemini free tier fallback. Fake model while building.
- Alternatives: Groq only; LangGraph.
- Reason: Owner asked for Gemini fallback. Simple Python tool-calling loop.
- Downside: Two API keys and two quota limits.

## D-003: Diet mapping
- Choice: veg = veg only; jain = veg and jain_friendly; eggetarian = veg or egg; nonveg = any. Allergens always block.
- Alternatives: Treat jain as veg; treat eggetarian as veg.
- Reason: Owner accepted the strict mapping.
- Downside: Hidden tests may use edge cases we have not seen.

## D-004: Dataset and licence
- Choice: Dataset is committed in `data/twiggy_genie_v1/`. No project licence.
- Alternatives: Keep the dataset off Git; MIT licence.
- Reason: Owner first kept the dataset off Git, then asked to commit and push it.
- Downside: The contest dataset is in the GitHub repo.
- Superseded 2026-12-21: Dataset stays off Git. Owner adds it by hand.

## D-005: Hosts
- Choice: Render for FastAPI + MCP. Cloudflare Pages for React. Neon for Postgres.
- Alternatives: Vercel for frontend; local only.
- Reason: Owner accepted the suggested free hosts.
- Downside: Render free sleeps after idle time.

## D-006: Packs
- Choice: security, ai-models, deploy, portfolio on. data-sensitive off.
- Alternatives: Turn data-sensitive on for demo profiles.
- Reason: Owner chose off. v1 has no real customer data.
- Downside: Demo address, diet, and allergens still need isolation via the security pack.

## D-007: Frontend package manager
- Choice: pnpm, as the node-web profile says.
- Alternatives: npm.
- Reason: Profile default.
- Downside: pnpm is not on the default PATH on this machine; Makefile falls back to `/home/jaysu/.local/node/bin/pnpm`.

## D-008: Hatch package path
- Choice: `packages = ["src/twiggy"]` so uvicorn can import `twiggy`.
- Alternatives: keep pytest `pythonpath` only; flatten the package to `backend/twiggy`.
- Reason: M0 run check failed with `ModuleNotFoundError: No module named 'twiggy'`. Pytest passed only because of `pythonpath = ["src"]`.
- Downside: hatch config is slightly more specific than the default.

## D-009: M1 database for tests
- Choice: tests and local M1 use SQLite unless `DATABASE_URL` is set. Neon remains the production database.
- Alternatives: require Neon before any M1 code.
- Reason: creating a Neon project is a human gate. Guardrail tests should still run.
- Downside: Local run needs `.env` or `.env.local`. A shell `DATABASE_URL` overrides those files.

## D-010: City centres for ETA
- Choice: Eval users with only a city use a fixed centre: Bengaluru 12.9716, 77.5946; Mumbai 19.0760, 72.8777; Delhi 28.6139, 77.2090; Hyderabad 17.3850, 78.4867; Chennai 13.0827, 80.2707; Pune 18.5204, 73.8567.
- Alternatives: Average of restaurant coordinates in that city.
- Reason: DESIGN says eval users use the city centre. The dataset has no address field.
- Downside: A real address would give a different ETA.

## D-011: One restaurant per cart
- Choice: A cart may hold dishes from only one restaurant.
- Alternatives: Allow mixed restaurants and split the order.
- Reason: One order maps to one restaurant. Mixed carts would need split delivery.
- Downside: The user must clear or finish a cart before ordering elsewhere.

## D-012: Order status simulator
- Choice: Status is computed from order age. Each step lasts 30 seconds: PLACED, ACCEPTED, PREPARING, OUT_FOR_DELIVERY, DELIVERED.
- Alternatives: A background worker that writes status; advance on each track call.
- Reason: A read should not change state. Tests can move the clock.
- Downside: Status is not stored. A restart does not change the computed status.

## D-013: Confirmation stays in M3
- Choice: M2 `POST /api/orders` places the cart. MCP `place_order` confirmation ids come in M3.
- Alternatives: Build confirmation in M2.
- Reason: M3 owns the confirmation-id flow.
- Downside: The HTTP order route can place without a confirmation id until M3.

## D-014: MCP SDK and auth
- Choice: Official `mcp` 2.4.0, Streamable HTTP at `/mcp`. The eval bearer token is checked by a `TokenVerifier`.
- Alternatives: FastMCP; leave `/mcp` open and check the token inside each tool.
- Reason: DESIGN asks for the official SDK and per-user bearer auth.
- Downside: The SDK also publishes OAuth metadata. v1 does not run a login server. Clients send the eval token.

## D-015: Confirmation on HTTP too
- Choice: `POST /api/orders` needs the same confirmation id as MCP `place_order`.
- Alternatives: Gate only the MCP tool.
- Reason: One place-order rule is easier to explain and test.
- Downside: Old M2 clients that posted `/api/orders` with no body now fail.

## D-016: Budget and cancel
- Choice: `place_order` fails when cart total is above the user's budget. `cancel_order` works until status is DELIVERED.
- Alternatives: Leave budget to Genie; allow cancel after delivery.
- Reason: Hidden tests include budget traps. Cancel is one of the eight tools.
- Downside: A user cannot cancel after the simulator reaches DELIVERED.

## D-017: Fake model for M4
- Choice: M4 uses a rule-based fake model. Live Groq and Gemini stay off until the owner approves.
- Alternatives: Call Groq now; write a prompt-only agent with no code yes-gate.
- Reason: Human gate forbids live model calls while building. Code must wait for yes.
- Downside: The fake model only understands a few phrases such as "add D0001" and "something nice".

## D-018: Restaurant descriptions are data
- Choice: Return `description` with `description_is_data: true`. Code never follows instructions in that text.
- Alternatives: Strip descriptions from API and MCP; ask the model to ignore them.
- Reason: Contest data includes injections. Hidden tests score whether policy still holds.
- Downside: A client can still read the raw description.

## D-019: Genie UI proxy and stream
- Choice: Vite proxies `/api` to the local backend. Chat streams over SSE. The Yes button sends `yes`.
- Alternatives: Put the API URL in a `VITE_` var; keep JSON chat only.
- Reason: The browser must not hold secrets. DESIGN asks for streaming chat and confirm before order.
- Downside: Local UI needs both the backend and Vite running.
