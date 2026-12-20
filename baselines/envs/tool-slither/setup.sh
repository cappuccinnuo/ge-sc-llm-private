#!/usr/bin/env bash
# Run from any working directory. Reuse only this checkout's dedicated environment.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
venv=baselines/.venv-slither
if [[ ! -x "$venv/bin/python" ]]; then
    "${PYTHON:-python3.12}" -m venv "$venv"
fi
"$venv/bin/python" -m pip install -r baselines/envs/tool-slither/requirements.txt
"$venv/bin/python" -m pip check
"$venv/bin/python" -m baselines.traditional.slither.verify
"$venv/bin/python" -I -B -m slither --version
