#!/usr/bin/env bash
# Fails if HANDOFF.md is longer than the limit. HANDOFF is overwritten, not appended. History is in Git.
set -euo pipefail
root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
f="$root/HANDOFF.md"
limit="${HANDOFF_MAX_LINES:-30}"
[ -f "$f" ] || { echo "check_handoff: HANDOFF.md missing" >&2; exit 1; }
n=$(wc -l < "$f")
if [ "$n" -gt "$limit" ]; then
  echo "check_handoff: HANDOFF.md has $n lines (limit $limit). Rewrite it short. Old text is in Git." >&2
  exit 1
fi
