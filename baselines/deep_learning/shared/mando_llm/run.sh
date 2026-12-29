#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ "${1:-}" == export ]]; then
    shift
    exec bash "$here/export.sh" "$@"
fi
case "${1:-}" in
    verify|setup|graphs|prepare|check|smoke|run|lookup|test|plan)
        (cd "$here" && sha256sum --strict --quiet -c upstream.sha256) ;;
esac
if [[ "${1:-}" == verify ]]; then echo MANDO_LLM_SOURCES_OK; exit 0; fi
if [[ ! -f "$here/../../../common/inputs.py" ]]; then
    echo 'Shared benchmark files missing. Use checkout.paths or run export from the source checkout.' >&2
    exit 2
fi
cd "$here/../../../.."
case "${1:-}" in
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
