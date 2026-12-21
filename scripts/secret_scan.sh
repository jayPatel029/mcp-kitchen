#!/usr/bin/env bash
# Usage: secret_scan.sh history|staged [repo]. Exit 1 means a finding.
# Uses a pinned gitleaks Docker image; falls back to a local `gitleaks` binary.
set -euo pipefail
IMAGE="ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f"
mode="${1:-history}"
repo="$(cd "${2:-.}" && pwd)"
case "$mode" in
  history) args=() ;;
  staged) args=(--pre-commit --staged) ;;
  *) echo "unknown mode: $mode" >&2; exit 2 ;;
esac
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  exec docker run --rm --network none --user "$(id -u):$(id -g)" -v "$repo:/repo:ro" \
    -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/repo \
    "$IMAGE" git --redact --no-banner "${args[@]}" /repo
elif command -v gitleaks >/dev/null 2>&1; then
  cd "$repo" && exec gitleaks git --redact --no-banner "${args[@]}" .
else
  echo "secret_scan: neither docker nor gitleaks found. Install one. Failing closed." >&2
  exit 2
fi
