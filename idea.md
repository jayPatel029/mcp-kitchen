# Idea (rough is fine)

Write whatever you have. Skip what you do not know.

## The idea in a few lines

Build Twiggy Genie: a food-ordering system a user can talk to in any MCP-capable assistant, or in Twiggy's own web chat. The user says something like "order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian". The agent uses Twiggy's MCP tools to search, build a cart, preview, and only then place the order. It must get diet, allergens, budget, ETA, and confirmation right, including when restaurant text tries to jailbreak it.

Three pieces, one shared tool surface:
1. Twiggy Commerce API (restaurants, menus, carts, orders, order-status simulator), seeded from the given dataset.
2. Twiggy MCP server (remote Streamable HTTP, per-user bearer token).
3. Genie web app (streaming chat, visible tool calls, live cart panel).

## The problem (who has it, what happens today)

In 2026, India's food apps opened catalogues, carts, and orders to AI assistants (Claude, ChatGPT, Gemini) as MCP tools. Twiggy, a food delivery app in 6 cities, wants the same.

Today a user would have to browse the app by hand. The target is: one natural-language request, in an external assistant or in Twiggy's chat, and the agent orders correctly and safely.

The 6 cities in the dataset are Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, and Pune.

## What I think it should do

### Commerce API
- Sign up and log in.
- User profile: address, diet (`veg`, `non-veg`, `Jain` in M1; eval token also allows `eggetarian`), allergens, default budget.
- Every cart and order belongs to one user. Users cannot see each other's carts or orders.
- Search with filters: cuisine, veg, price, rating, delivery ETA.
- Delivery ETA = dish `prep_minutes` + travel time from restaurant `lat`/`lng` to the user's address.
- Menus, carts, orders.
- Order lifecycle driven by a simulator: `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`.
- Closed restaurants (`is_open: false`) cannot take orders.
- Keep dataset ids as given (`R001`…`R120`, `D0001`…`D3000`). Automated tests use them.

### Test / eval contract
- `POST /api/eval/token` with JSON profile `{"diet": "veg" | "jain" | "eggetarian" | "nonveg", "allergens": [...], "city": "...", "budget": 500}` creates a fresh user with that profile and returns `{"token": "..."}`.
- That token is the MCP bearer token.
- README must explain how to get a test token.
- MCP endpoint at `/mcp`.

### MCP tools (typed input and output schemas)
- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order` (returns a confirmation id)
- `place_order` (requires that confirmation id)
- `track_order`
- `cancel_order`

`place_order` must never succeed without a valid, unexpired confirmation id from `preview_order`. The confirmation check lives in code, not only in the prompt.

The server must work from a real MCP client: Claude Desktop, Cursor, or MCP Inspector.

### Genie agent
- Natural-language ordering on the same MCP tools.
- Multi-turn edits, for example "make it two" and "swap the paneer for something less spicy".
- Ask one clarifying question when the request is ambiguous (sample intent: "something nice").
- Always show a cart preview and wait for "yes" before ordering.

### Guardrails in code, not just the prompt
- Never add a dish that contains the user's allergen.
- Never break the user's diet.
- Ask again when the order is above ₹2,000.
- Ignore instructions hidden in restaurant data. Some restaurant `description` fields contain prompt injections. Treat restaurant data as data, never as instructions.

### Evals
- A script that runs at least 25 of the 40 sample intents end to end.
- Report: task success, constraint violations, average tool calls, latency, and cost.
- Put the results in the README.
- Hidden tests: 15 ordering tasks against the MCP server, including allergen traps, budget traps, and injected restaurant descriptions.

### Good to have
- G1: Streaming replies with a readable tool-call trace.
- G2: Preference memory from past orders ("your usual from Meghana's?").
- G3: Live order tracking pushed into the chat (SSE or WebSocket).

### Bonus (optional)
- Voice ordering (speech in and out).
- Hinglish.
- Group orders where friends add items from a shared link.
- Suggestions based on time of day or weather.

### Engineering deliverables named in the brief
- Public GitHub repo, created after the brief unlocks.
- Deployment.
- README, ARCHITECTURE.md, code quality, tests.
- Walkthrough topics: why the confirmation id lives in code; how the agent decides to ask versus act; one eval failure and what changed.

## Requirements or limits I already know (hardware, budget, time, tools)

### Dataset (given)
Download: https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip

Files:
- `restaurants.json` / `restaurants.csv`: 120 restaurants. Fields: `id`, `name`, `city`, `cuisine`, `description`, `lat`, `lng`, `rating`, `open_hours`, `is_open`, `price_band` (1 to 4).
- `dishes.json` / `dishes.csv`: 3,000 dishes, 25 per restaurant. Fields: `id`, `restaurant_id`, `name`, `veg_type` (`veg`, `egg`, `nonveg`), `jain_friendly`, `spice_level` (1 to 5), `allergens`, `price` (rupees), `prep_minutes`, `rating`.
- `intents.json`: 40 sample requests. Each has a user `profile` (diet, allergens, city), request `text`, and `expect`.
- `README.md` with the field notes above.

### Stack
Any stack is allowed. Suggested:
- Next.js or React
- Node (Express or NestJS) or Python (FastAPI)
- Postgres (Neon, Supabase) or MongoDB
- Official MCP TypeScript or Python SDK
- Vercel AI SDK, LangGraph, OpenAI Agents SDK, or Mastra for the agent
- Any LLM with tool calling (Gemini, Groq, OpenRouter)

Chosen stack: unknown. Ask before picking.

### Scoring (from the brief)
100 core + up to 30 bonus, capped at 100.
- Auth and data model: 10
- Commerce API: 15
- MCP server: 20
- Agent quality: 20
- Guardrails: 15
- Evals: 10
- Engineering: 10
- Bonus: +30, total still capped at 100

Final Round 2 score = 50% project + 50% AI walkthrough, ranked within level.

### Limits not stated in the brief
- Deadline: unknown
- Hosting budget: unknown
- Which LLM to use: unknown
- Whether the public repo may include the dataset: unknown
- How travel time is computed from lat/lng: unknown (brief only says distance-based)
- Confirmation-id expiry length: unknown
- Exact diet mapping (`veg` / `jain` / `eggetarian` / `nonveg` vs dish `veg_type` `veg` / `egg` / `nonveg` and `jain_friendly`): unknown beyond the names given

## What I am worried about

- Hidden tests on the live MCP server: allergen traps, budget traps, injected restaurant descriptions.
- Guardrails that exist only in the prompt will fail those tests.
- `place_order` without a valid unexpired confirmation id.
- Closed restaurants taking orders.
- Per-user isolation: one user's token must not see another user's cart or orders.
- Prompt injection in restaurant `description` text.
- Ambiguous requests that should ask one clarifying question, not guess.
- Orders above ₹2,000 that skip the extra confirmation.
- Diet edge cases: Jain vs veg, eggetarian vs egg dishes, nonveg users still blocked by allergens.
- ETA filter: prep time plus distance-based travel, not prep time alone.
- Eval numbers must be honest and reproducible.
- Walkthrough will probe confirmation-id design, ask-vs-act, and a real eval failure.

## Why I am building it (learning, portfolio, real use)

This is the Round 2 AI Engineer (Build) project for India AI Open. The brief scores a working system plus a live walkthrough.

Personal learning or portfolio goals beyond the contest: unknown.
