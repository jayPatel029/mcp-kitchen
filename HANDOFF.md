# Handoff

Overwrite this file at every pause. Hard limit: 30 lines. History is in Git, not here.
`scripts/check_handoff.sh` fails the check if this file is longer.

Written: 2026-12-21 | Branch: dev

## Where we are
M0 Skeleton is ready for review. `/health` returns ok. Frontend serves on Vite.
`make check` passes. No commerce, MCP, or agent code yet.

## Next
1. Wait for the owner to review M0. Start M1 only after `continue`.

## Decided
- FastAPI + MCP Python SDK, React + Vite, Neon, Groq then Gemini.
- Dataset off Git. No licence. Hosts: Render and Cloudflare Pages.

## Rules to remember
- Fake model while building. Live LLM calls need owner approval.
- Do not push, deploy, or create accounts.
- Do not start M1 until the owner says continue.
