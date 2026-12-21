# Twiggy Genie: design

2026-12-21 · owner
Tags: [S] stated by owner · [A] assumed, owner accepted · [O] open (see DESIGN_OPEN.md)

## Overview
Twiggy Genie lets a customer order food by talking to any MCP-capable assistant, or to Twiggy's own web chat. [S]
The system has three pieces: a commerce API, a remote MCP server, and the Genie web agent. All three use the same tools. [S]
v1 is a contest build for India AI Open Round 2. It uses demo data, not a live restaurant network. [S]

## Problem
In 2026, Indian food apps opened catalogue, cart, and orders to AI assistants as MCP tools. Twiggy wants the same in 6 cities. [S]
Today the user would browse the app by hand. The target is one natural-language request that the agent gets right and safe. [S]
The request can include diet, allergens, budget, spice, and ETA, for example: spicy, under ₹300, arrives in 30 minutes, no peanuts, vegetarian. [S]

## Users
Primary user: a Twiggy customer in Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, or Pune, with a diet, allergens, address, and budget. [S]
Other callers: Genie, and external MCP clients such as Claude Desktop, Cursor, or MCP Inspector, each with a per-user bearer token. [S]
Contest testers create a fresh user through `POST /api/eval/token` and then call `/mcp`. [S]
One user must not see another user's cart, orders, or profile. [S]
v1 stores synthetic catalogue data plus demo and eval users only. No real customer data. [A]

## Goals (measurable)
- A user can sign up, log in, and keep a profile with address, diet, allergens, and default budget. Measured by auth tests and per-user isolation tests. [S]
- Search filters work for cuisine, veg, price, rating, and delivery ETA. ETA = `prep_minutes` + travel time. Measured by API tests on dataset ids. [S]
- Closed restaurants cannot take orders. Order status moves `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` under a simulator. [S]
- MCP tools work from a real client with typed schemas and per-user auth. `place_order` fails without a valid unexpired confirmation id from `preview_order`. [S]
- Genie can do multi-turn cart edits, ask one clarifying question when the request is ambiguous, show a cart preview, and wait for "yes" before ordering. [S]
- Code guardrails block allergen dishes, diet breaks, and hidden instructions in restaurant data. Orders above ₹2,000 ask again. [S]
- An eval script runs at least 25 of the 40 sample intents and reports task success, constraint violations, average tool calls, latency, and cost. Results go in the README. [S]
- Hidden tests: 15 MCP ordering tasks, including allergen, budget, and injected-description traps, should pass. [S]

## Non-goals
- No real payments and no live restaurant or rider network. [A]
- No G2 preference memory in v1. Later todo. [A]
- No G3 live order tracking in chat in v1. Later todo. [A]
- No bonus features in v1: voice, Hinglish, group orders, time-of-day or weather suggestions. Later todo. [A]
- No real customer personal data. [A]

## Version 1 scope
- In: M1 auth and profile; M2 commerce API; M3 MCP server; M4 Genie agent; M5 code guardrails; M6 evals. [S]
- In: Genie streaming chat, visible tool-call trace, and a live cart panel. [S]
- In: public GitHub repo after the brief unlocks, deployment, README, ARCHITECTURE.md, and tests. [S]
- Out: G2, G3, and all bonus features. [A]
- Cut line: no fixed deadline. If time is short, cut polish and extra tests last. Never cut guardrails, confirmation, or evals. [A]

## Architecture
Three services, one tool surface. [S]

```
Genie (React) ──HTTP──► FastAPI commerce API ──► Neon Postgres
                              ▲
External MCP client ──/mcp────┤
Genie agent ──MCP tools───────┘
Eval script ──/api/eval/token + agent or MCP
```

- Commerce API: restaurants, menus, carts, orders, order-status simulator. Seed from `data/twiggy_genie_v1/`. Keep ids `R001`… and `D0001`…. [S]
- MCP server: Streamable HTTP at `/mcp`, bearer token per user. Tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`. [S]
- Genie: React + Vite UI. Agent is a simple Python tool-calling loop. Primary model Groq. Fallback model Gemini. [A]
- Diet mapping in code: `veg` = `veg_type` veg only; `jain` = veg and `jain_friendly`; `eggetarian` = veg or egg; `nonveg` = any dish. Allergens always block. [A]
- ETA travel: haversine distance, 20 km/h, travel minutes rounded up. Eval users with only a city use that city's centre. [A]
- Confirmation id: 10 minutes, single use, bound to that user and cart. [A]

## Data and storage
| Data | Where | Sensitive? | Real or synthetic |
|---|---|---|---|
| 120 restaurants, 3,000 dishes | Neon Postgres, seeded from `data/twiggy_genie_v1/` [A] | No. Some descriptions contain prompt injections. [S] | Synthetic contest dataset [S] |
| 40 sample intents | Files on disk, used by evals [S] | No [S] | Synthetic [S] |
| User account, password hash, profile | Neon Postgres [A] | Yes: login, address, diet, allergens, budget [S] | Demo and eval only [A] |
| Carts, confirmation ids, orders | Neon Postgres [A] | Yes: tied to one user [S] | Demo and eval only [A] |
| Groq and Gemini API keys | Environment variables, never Git [A] | Yes: secrets [S] | N/A |

Dataset files already live in `data/twiggy_genie_v1/`. [S]
The owner asked to commit and push the dataset to Git. [S]
Keep the original ids. [S]

## Security and privacy
- Untrusted input: user chat, MCP tool arguments, restaurant `description` text, and any external MCP client. [S]
- Hard rules: per-user isolation; never add an allergen dish; never break diet; closed restaurants cannot take orders; `place_order` needs a valid unexpired confirmation id; ignore instructions hidden in restaurant data; ask again above ₹2,000; Genie waits for "yes" after cart preview. [S]
- Security-critical areas: auth and eval token issue; cart and order ownership checks; diet and allergen checks in `add_to_cart` and `place_order`; confirmation-id create, bind, expire, and consume; prompt-injection handling; secret storage. [S]
- Prices are integer rupees. No floating money. [A]
- Passwords hashed. Tokens not logged. `.env` not committed. [A]

## AI components and evaluation
- Model does: understand the request, choose tools, ask one clarifying question when needed, propose cart edits, and write the reply. [S]
- Code decides: auth, diet, allergens, budget reconfirm above ₹2,000, ETA and closed-restaurant rules, confirmation ids, order placement, and treating restaurant text as data. [S]
- Agent framework: simple Python tool-calling loop. [A]
- Primary LLM: Groq free tier. Fallback: Gemini free tier. Keys in env. Ask before any paid usage. [A]
- If Groq fails, try Gemini. If Gemini also fails, commerce API and MCP still work; Genie shows a clear error. [S]
- How measured: eval script on at least 25 sample intents; report task success, constraint violations, average tool calls, latency, and cost. Hidden MCP tests are a separate check. [S]
- Walkthrough must explain: why the confirmation id lives in code; how the agent asks versus acts; one eval failure and the change made. [S]

## Constraints
- Platform and hardware: develop on this machine. Backend Python FastAPI + official MCP Python SDK. Frontend React + Vite. Database Neon Postgres. [A]
- Budget and tiers: free tiers only for Neon, Groq, Gemini, and hosting. Ask before anything that can cost money. [A]
- Deploy: FastAPI + MCP on Render free web service. React app on Cloudflare Pages. Neon stays the database. Local still works for development. [S]
- Licences: no project licence. The public repo stays all rights reserved, except GitHub view and fork. [S]
- No fixed deadline. [A]

## Risks and first experiments
| Risk | Why it matters | First test |
|---|---|---|
| Guardrails fail hidden tests [A] | Allergen, diet, budget, and injection traps are scored, and prompt-only rules will fail. [S] | Call MCP `add_to_cart` and `place_order` with allergen, diet, closed-restaurant, injection, and missing-confirmation cases. The API must reject them even if the model asks. [A] |
| Confirmation flow is bypassed [S] | Hidden tests and the walkthrough both check this. [S] | `place_order` with no id, expired id, reused id, and another user's id. All must fail. [A] |
| Diet mapping is wrong [S] | Profiles use `veg` / `jain` / `eggetarian` / `nonveg`; dishes use `veg_type` and `jain_friendly`. [S] | Unit tests for the accepted mapping, including egg dishes and Jain-unfriendly veg dishes. [A] |
| ETA filter uses prep time only [S] | Brief requires prep + distance-based travel. [S] | Search with a 30-minute ETA in one city; far restaurants drop out. [A] |

## Milestone hints
1. Seed catalogue, eval token, and MCP `add_to_cart` guardrails for diet and allergens. Riskiest first. [A]
2. Commerce search with ETA, closed restaurants, cart, and order simulator. [A]
3. Full MCP tool set, `/mcp` auth, and confirmation-id flow. Prove it in MCP Inspector or Cursor. [A]
4. Genie loop: multi-turn edits, one clarifying question, cart preview, wait for "yes". Groq then Gemini fallback. [A]
5. Injection handling: restaurant descriptions never become instructions. [A]
6. Genie UI: streaming chat, tool-call trace, live cart panel. [A]
7. Eval script on 25+ intents, README numbers, free deploy. [A]

## Human gates
- Need owner approval before: git push, public GitHub repo, deploy, creating Neon/Groq/Gemini accounts, and any spend. [A]
- Never push or open a PR without being asked. [S]
- Commit author is the owner only. No AI co-author lines. [S]

## Owner goals
This is a contest and walkthrough project. [S]
The owner must be able to explain why confirmation ids live in code, how the agent decides to ask versus act, and one eval failure plus the fix. [A]
Prefer simple code over clever code. [S]

## Glossary
- MCP: protocol that exposes Twiggy tools to assistants. [S]
- Genie: Twiggy's own web agent. [S]
- Confirmation id: id returned by `preview_order`; required by `place_order`. [S]
- Eval token: bearer token from `POST /api/eval/token` for a fresh profiled user. [S]
- Jain-friendly: dish flag used with Jain diet. [S]
- ETA: prep minutes plus travel minutes. [S]

## Decisions made while drafting
| # | Decision | Alternatives | Reason |
|---|---|---|---|
| 1 | v1 = M1–M6 + streaming, tool trace, cart panel. G2/G3/bonus later. [A] | Mandatory only; all extras now | Owner accepted recommended scope and asked to keep the rest as todos. [S] |
| 2 | Python FastAPI + MCP Python SDK; React + Vite frontend. [S] | TypeScript Next.js + Node | Owner chose FastAPI, then React Vite. [S] |
| 3 | Neon Postgres. [A] | Supabase, local Postgres, MongoDB | Owner accepted Neon. [A] |
| 4 | Groq primary, Gemini fallback, then Genie error. MCP still works. [S] | Groq only | Owner asked for Gemini fallback. [S] |
| 5 | Diet mapping as in Architecture. [A] | Jain as veg; eggetarian as veg | Owner accepted the strict mapping. [A] |
| 6 | Haversine, 20 km/h, eval users at city centre. [A] | Fixed travel; prep only | Owner accepted this ETA rule. [A] |
| 7 | Confirmation id: 10 min, single use, user+cart bound. [A] | 5 or 30 min | Owner accepted 10 min. [A] |
| 8 | Simple Python tool-calling loop. [A] | LangGraph; OpenAI Agents SDK | Owner accepted the simple loop. [A] |
| 9 | Free tiers only; free public deploy. [A] | Local only; paid cap | Owner accepted free deploy and free tiers. [A] |
| 10 | Synthetic and demo/eval data only. [A] | Real personal data | Owner accepted synthetic only. [A] |
| 11 | Dataset stays off Git. [S] | Commit the dataset | Owner said no data on Git. [S] Superseded 2026-12-21: owner asked to commit and push the dataset. [S] |
| 12 | No project licence. [S] | MIT or another open licence | Owner chose no licence. [S] |
| 13 | Owner adds the dataset by hand. [S] | Download script from the contest URL | Owner asked to add it manually. [S] Superseded 2026-12-21: dataset is committed to Git. [S] |
| 15 | Dataset is committed and pushed to Git. [S] | Keep the dataset off Git | Owner asked to put the dataset on Git. [S] |
| 14 | Render for API/MCP; Cloudflare Pages for React. [S] | Vercel for frontend; other API hosts | Owner accepted the suggested hosts. [S] |

## Change log
| Date | Change |
|---|---|
| 2026-12-21 | First draft from `idea.md` and the design interview. [S] |
| 2026-12-21 | Owner: do not put the dataset on Git. [S] |
| 2026-12-21 | Owner: no project licence. [S] |
| 2026-12-21 | Owner: add dataset by hand; hosts are Render and Cloudflare Pages. [S] |
| 2026-12-21 | Owner: commit and push the dataset. [S] |
