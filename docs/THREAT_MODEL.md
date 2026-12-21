# Threat model

| Threat | Control | Test that proves it | Status |
|---|---|---|---|
| User A reads user B cart or orders | Per-user auth and ownership checks | Isolation tests on cart and order routes | not built |
| Allergen dish added | Code check in add_to_cart and place_order | Allergen trap tests | add_to_cart done; place_order later |
| Diet broken | Diet mapping in code | Diet trap tests | add_to_cart done; place_order later |
| Order without confirmation | Confirmation id required, 10 min, single use | Missing, expired, reused, other-user id tests | not built |
| Prompt injection in restaurant text | Treat description as data | Injection intent tests | not built |
| Secret leaked to Git or browser | .env gitignored; only VITE_ vars in frontend | secret scan; review of frontend env | setup only |
| Closed restaurant takes order | is_open check in code | Closed-restaurant tests | not built |

## Known gaps
Eval tokens and add-to-cart guardrails exist. Signup, MCP, confirmation ids, and place_order checks are not built. Do not call the project secure.
