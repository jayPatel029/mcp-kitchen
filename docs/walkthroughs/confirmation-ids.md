# Confirmation ids

## What the code does
`preview_order` creates a random confirmation id. The database stores only a SHA-256 hash.
The row is bound to that user and a hash of the current cart. TTL is 10 minutes.
`place_order` accepts the id only if it is unused, unexpired, for that user, and for the same cart.
A successful place marks the id used.

## What it does NOT protect
- A stolen confirmation id can be used by the same user until it expires or the cart changes.
- The HTTP and MCP paths share this check. A client can still skip Genie's "yes" if it calls preview and place itself.
- Orders above ₹2,000 do not ask a second time yet. That Genie wait is later.

## Tests that prove it
- `test_place_order_without_confirmation_fails`
- `test_preview_then_place_succeeds`
- `test_reused_confirmation_fails`
- `test_other_user_confirmation_fails`
- `test_expired_confirmation_fails`
- `test_cart_change_invalidates_confirmation`
- `test_mcp_place_order_without_confirmation_fails`
