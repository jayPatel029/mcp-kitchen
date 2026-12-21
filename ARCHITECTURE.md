# Architecture

Planned shape from `docs/DESIGN.md`. Not built yet.

```
Genie (React) ──HTTP──► FastAPI commerce API ──► Neon Postgres
                              ▲
External MCP client ──/mcp────┤
Genie agent ──MCP tools───────┘
Eval script ──/api/eval/token + agent or MCP
```

- Commerce API: restaurants, menus, carts, orders, order-status simulator.
- MCP: Streamable HTTP at `/mcp`, bearer token per user.
- Genie: React UI + simple Python tool-calling loop.
- Guardrails live in code, not only in the prompt.
