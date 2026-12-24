#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
shared=baselines/traditional/shared
# Upgrade a sparse clone that originally selected only this adapter.
if [[ ${1:-prepare} == prepare && ! -f "$shared/launch.sh" &&
      $(git config --bool core.sparseCheckout || true) == true &&
      $(git config --bool core.sparseCheckoutCone || true) == false ]]; then
    git -c http.version=HTTP/1.1 sparse-checkout add "/$shared/"
fi
[[ -f "$shared/launch.sh" ]] || { echo "Include the shared directory and run prepare." >&2; exit 1; }
exec bash "$shared/launch.sh" smartcheck "$@"
