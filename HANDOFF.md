# Handoff

Overwrite this file at every pause. Hard limit: 30 lines. History is in Git, not here.
`scripts/check_handoff.sh` fails the check if this file is longer.

Written: 2026-12-21 | Branch: dev

## Where we are
Project setup is done. No product code yet. M0 has not started.
Design is in `docs/DESIGN.md`. Dataset is local only, not in Git.

## Next
1. Wait for the owner to say `continue`, then start `docs/milestones/M0.md`.

## Decided
- FastAPI + MCP Python SDK, React + Vite, Neon, Groq then Gemini.
- v1 is M1-M6 plus streaming chat, tool trace, and cart panel.
- Dataset off Git. No licence. Hosts: Render and Cloudflare Pages.

## Rules to remember
- Do not start M0 until the owner says continue.
- Fake model while building. Live LLM calls need owner approval.
- Do not push, deploy, or create accounts.
