#!/usr/bin/env bash
# Backward-compatible entry point for existing jobs.
set -euo pipefail
exec bash "$(dirname "$0")/stage2-autodl.sh" "$@"
