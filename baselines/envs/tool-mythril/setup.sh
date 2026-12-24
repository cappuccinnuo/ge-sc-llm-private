#!/usr/bin/env bash
# Keep Mythril's legacy Ethereum dependencies away from Slither and training.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
command -v uv >/dev/null || { echo "Install uv first. See baselines/envs/tool-mythril." >&2; exit 1; }
native=baselines/.venv-mythril-native
host=baselines/.venv-mythril
if [[ ! -x "$native/bin/python" ]]; then
    uv venv --python 3.10 "$native"
fi
if [[ ! -x "$host/bin/python" ]]; then
    uv venv --python 3.12 "$host"
fi
"$native/bin/python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 10))'
"$host/bin/python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))'
uv pip install --compile-bytecode --python "$native/bin/python" -r baselines/envs/tool-mythril/requirements.txt
uv pip check --python "$native/bin/python"
uv pip install --python "$host/bin/python" -r baselines/envs/tool-slither/requirements.txt
uv pip check --python "$host/bin/python"
"$host/bin/python" -B -m baselines.traditional.slither.verify
"$host/bin/python" -B -m baselines.traditional.mythril.verify --fetch
