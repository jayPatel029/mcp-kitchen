# Twiggy Genie

Contest build for India AI Open Round 2. A user orders food through MCP tools or Twiggy's own chat.

## Status
M2 commerce is ready for review. Search can filter by ETA. Closed restaurants cannot take orders. `POST /api/orders` places a cart. Local run uses Neon Postgres from `.env` or `.env.local`.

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

## Licence
No licence. All rights reserved, except GitHub view and fork.
