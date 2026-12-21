# Secret storage

## What the code does
`.env` and `.env.local` are gitignored. `neon deploy` writes the Neon URLs into `.env.local`. The owner may also keep Neon URLs and model keys in `.env`. The backend loads those files at startup. `.env` wins over `.env.local`. Existing process env wins, so tests can still force SQLite. The browser never gets `DATABASE_URL`. Tokens are stored as SHA-256 hashes.

## What it does NOT protect
A person who can read the machine can read `.env.local`. Logs or chat must never print the URL. This note does not cover Groq or Gemini keys; those are not wired yet.

## Which check proves it
`.gitignore` lists `.env` and `.env.*`. `scripts/secret_scan.sh` scans Git history. Live proof is a local API call against Neon with the URL kept out of the reply.
