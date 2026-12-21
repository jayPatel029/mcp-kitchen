# Twiggy Genie

Contest build for India AI Open Round 2. A user orders food through MCP tools or Twiggy's own chat.

## Status
M3 MCP is ready for review. `/mcp` needs the eval bearer token. `place_order` needs a confirmation id from `preview_order`. Local run uses Neon Postgres from `.env` or `.env.local`.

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

`SKIP_AUDIT=1 make check` skips dependency audits when offline.

## MCP
1. Start the backend.
2. `POST /api/eval/token` with a profile. Keep the returned token.
3. Point an MCP client at `http://127.0.0.1:8000/mcp` with header `Authorization: Bearer <token>`.

## Licence
No licence. All rights reserved, except GitHub view and fork.
