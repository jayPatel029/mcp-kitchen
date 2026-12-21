# Auth and eval token

## What the code does
`POST /api/eval/token` creates a fresh eval user and returns a bearer token.
The raw token is shown once. The database stores only a SHA-256 hash.

## What it does NOT protect
- Signup and login are not built yet.
- Tokens do not expire yet.
- This does not stop a stolen token from being used.

## Test that proves it
`tests/test_guardrails.py::test_eval_token_returns_token`
