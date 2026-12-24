#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
case "${1:-}" in
    "") cfg=1 ;;
    --standalone) cfg=0 ;;
    *) echo "Usage: bash baselines/envs/tool-securify/setup.sh [--standalone]" >&2; exit 2 ;;
esac
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo 'Use x86-64 Linux or WSL2.' >&2; exit 1; }
for cmd in dpkg-deb g++ python3; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd. See envs/tool-securify." >&2; exit 1; }
done
java=${SECURIFY_JAVA:-java}
if ! binary=$(command -v "$java") ||
    ! "$binary" -Xlog:os+container=off -version 2>&1 | grep -E 'version "(17|21)(\.|")' >/dev/null; then
    echo "Set SECURIFY_JAVA to the java executable from OpenJDK 17 or 21." >&2
    exit 1
fi
source baselines/envs/tool-cfg/host.sh
ensure_uv securify
install_host securify "$cfg"
python=baselines/.venv-securify/bin/python
"$python" -B -m baselines.traditional.securify.verify
PYTHONPATH="$PWD" "$python" -B baselines/envs/tool-securify/build.py "$binary"
