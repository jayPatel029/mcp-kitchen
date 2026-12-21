# Cart and order ownership

## What the code does
`GET /api/cart` and `GET /api/orders/{id}` load the user from the bearer token.
The cart query filters by that user id. An order is returned only when `order.user_id` matches.
Another user's order returns 404.

## What it does NOT protect
- A stolen token can still read that user's cart and orders.
- MCP tools are not built yet. They must reuse the same checks.

## Tests that prove it
- `test_cart_is_hidden_from_another_user`
- `test_order_is_hidden_from_another_user`
