# Runbook

What to do when something breaks. Start as a stub. Add a section each time something breaks.

## Start / stop
Local:
- Backend: `cd backend && uv run uvicorn twiggy.main:app --reload`
- Frontend: `cd frontend && pnpm dev`

Planned deploy (human gate):
- API + MCP: Render free web service
- Frontend: Cloudflare Pages
- Database: Neon

## Symptoms
| Symptom | Likely cause | Fix |
|---|---|---|
| Dataset missing | Files not copied; folder is gitignored | Copy contest files into `data/twiggy_genie_v1/` |
| Render URL slow on first hit | Free service slept | Hit `/health` and wait about one minute |

## Rollback
Not deployed yet. After first deploy, roll back to the last good Render and Cloudflare deploy.
