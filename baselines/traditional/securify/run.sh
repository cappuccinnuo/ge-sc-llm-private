#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
shared=baselines/traditional/shared
# The archived replay only needs this adapter, the shared masks and Python.
if [[ ${1:-} == replay ]]; then
    shift
    if [[ ! -f "$shared/mando2022.json" || ! -f "$shared/mando2022.py" ]]; then
        echo "Include /$shared/ for replay." >&2
        exit 1
    fi
    unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE PYTHONSAFEPATH
    export PYTHONNOUSERSITE=1
    exec python3 -B -S -m baselines.traditional.securify.mando2022 "$@"
fi
# Upgrade a sparse clone that originally selected only this adapter.
if [[ ${1:-prepare} == prepare && ! -f "$shared/launch.sh" &&
      $(git config --bool core.sparseCheckout || true) == true &&
      $(git config --bool core.sparseCheckoutCone || true) == false ]]; then
    git -c http.version=HTTP/1.1 sparse-checkout add "/$shared/"
fi
[[ -f "$shared/launch.sh" ]] || { echo "Include the shared directory and run prepare." >&2; exit 1; }
exec bash "$shared/launch.sh" securify "$@"
