#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
case "${1:-}" in
    verify|setup|graphs|prepare|check|smoke|run|test)
        sha256sum --strict --quiet -c "$here/upstream.sha256" ;;
esac
case "${1:-}" in
    verify) echo MANDO_LLM_SOURCES_OK; exit 0 ;;
    setup) shift; exec bash "$here/setup.sh" "$@" ;;
esac
source "$here/env/runtime.sh"
if ! command -v "$python" >/dev/null; then
    echo 'Run bash run.sh setup first or supply MANDO_LLM_PYTHON.' >&2
    exit 2
fi
if [[ "${1:-}" == test ]]; then
    exec "$python" -m unittest discover -s "$here" -p 'test_*.py' -v
fi
exec "$python" -u -m baselines.deep_learning.shared.mando_llm "$@"
