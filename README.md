# Twiggy Genie

Contest build for India AI Open Round 2. A user orders food through MCP tools or Twiggy's own chat.

## Status
Setup only. No product features are built yet. M0 has not started.

## What is here
- `docs/DESIGN.md`: agreed design
- `AGENTS.md`: rules for the coding agent
- `backend/`: empty FastAPI package and one smoke test
- `frontend/`: empty React + Vite app and one smoke test
- Dataset is **not** in Git. Put the contest files in `data/twiggy_genie_v1/` by hand.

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
