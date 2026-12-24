#!/usr/bin/env bash
# Install only in the two checkout-local environments. An external native
# interpreter is verified in place and is never an installation target.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
case "${1:-}" in
    '') verify_flags=(--fetch) ;;
    --local-compilers) verify_flags=() ;;
    *) echo 'Usage: setup.sh [--local-compilers]' >&2; exit 2 ;;
esac
source baselines/envs/tool-cfg/host.sh
ensure_uv mythril
python3 -B -m baselines.traditional.mythril.snapshot
profile=baselines/envs/tool-mythril
native=baselines/.venv-mythril-native
host=baselines/.venv-mythril
if [[ -n "${MYTHRIL_NATIVE_PYTHON:-}" ]]; then
    [[ "$MYTHRIL_NATIVE_PYTHON" == /* && -x "$MYTHRIL_NATIVE_PYTHON" ]] ||
        { echo 'MYTHRIL_NATIVE_PYTHON must be an absolute executable path.' >&2; exit 1; }
    echo "Reusing native Python in read-only mode at $MYTHRIL_NATIVE_PYTHON"
    "$MYTHRIL_NATIVE_PYTHON" -I -B - "$profile/requirements.txt" <<'PY'
import sys
from importlib.metadata import version
from pathlib import Path
if sys.version_info[:2] != (3, 10):
    raise SystemExit("Expected Python 3.10 in the existing native environment")
for line in Path(sys.argv[1]).read_text().splitlines():
    # The worker also checks the exact installed Mythril package digest.
    if "==" in line:
        name, pin = line.split("==")
        if version(name) != pin:
            raise SystemExit(f"Expected {line} in the native environment. Use a local install.")
PY
    uv pip check --python "$MYTHRIL_NATIVE_PYTHON"
else
    if [[ ! -x "$native/bin/python" ]]; then uv venv --python 3.10 "$native"; fi
    "$native/bin/python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 10))'
    # Build a disposable copy. Upstream setup.py writes packaging metadata.
    stage=$(mktemp -d)
    trap 'rm -rf -- "$stage"' EXIT
    cp -R baselines/traditional/mythril/upstream "$stage/mythril"
    uv pip install --compile-bytecode --python "$native/bin/python" -r "$profile/requirements.txt" "$stage/mythril"
    uv pip check --python "$native/bin/python"
fi
install_host mythril 1
"$host/bin/python" -B -m baselines.traditional.mythril.verify "${verify_flags[@]}"
