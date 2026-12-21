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
