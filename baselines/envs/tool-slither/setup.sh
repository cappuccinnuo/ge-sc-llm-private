#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
source baselines/envs/tool-cfg/host.sh
ensure_uv slither
install_host slither 1
baselines/.venv-slither/bin/python -I -B -m slither --version
