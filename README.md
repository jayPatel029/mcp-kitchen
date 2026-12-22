# Twiggy Genie

Contest build for India AI Open Round 2. A user orders food through MCP tools or Twiggy's own chat.

## Status
M6 Genie UI is ready for review. Open the Vite app, start a session, then order with `add D0001`, `preview`, and Yes. Local run uses Neon Postgres from `.env` or `.env.local`.

## What is here
- `docs/DESIGN.md`: agreed design
- `AGENTS.md`: rules for the coding agent
- `backend/`: empty FastAPI package and one smoke test
- `frontend/`: empty React + Vite app and one smoke test
- Dataset is in `data/twiggy_genie_v1/`.

## Run locally
Needs: Python 3.12, uv, Node 24, pnpm, make, Docker or gitleaks.

```
make install
make check
make run
```

Backend: `cd backend && uv run uvicorn twiggy.main:app --reload`
Frontend: `cd frontend && pnpm dev`

`SKIP_AUDIT=1 make check` skips dependency audits when offline.

## MCP
1. Start the backend.
2. `POST /api/eval/token` with a profile. Keep the returned token.
3. Point an MCP client at `http://127.0.0.1:8000/mcp` with header `Authorization: Bearer <token>`.

## Genie chat
`POST /api/genie/chat` with the same bearer token and `{"message":"add D0001"}`. Then send `preview`, then `yes`.

## Genie UI
1. Start backend and frontend.
2. Open `http://127.0.0.1:5173`.
3. Start a session, send `add D0001`, send `preview`, then press Yes.

## Licence
No licence. All rights reserved, except GitHub view and fork.
