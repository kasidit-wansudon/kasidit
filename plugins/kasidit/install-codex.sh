#!/usr/bin/env bash
# Install from a full Kasidit checkout. No Claude settings or Codex trust changes.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
exec python3 -I "$root/codex/install.py" "$@"
