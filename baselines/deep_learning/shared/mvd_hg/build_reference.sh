#!/usr/bin/env bash
# Isolated CPU-only V0 geometry. No DGL, torch, GPU or author training checkout.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
case "${1:-}" in
  A|B2R) ;;
  *) echo "Usage: bash build_reference.sh A|B2R [category ...]" >&2; exit 2 ;;
esac
export MVD_WORK="${MVD_WORK:-$PWD/runs/mvd_hg}"
mkdir -p "$MVD_WORK"
export MVD_WORK="$(cd "$MVD_WORK" && pwd)"
export MANDO_DATA_DIR="$(realpath -m "${MANDO_DATA_DIR:-$MVD_WORK/data}")"
export PYTHONNOUSERSITE=1 PYTHONHASHSEED=0 PYTHONUTF8=1
if [[ -z "${MVD_REF_PYTHON:-}" ]]; then
    command -v uv >/dev/null || { echo 'Install uv or set MVD_REF_PYTHON to a prepared interpreter.' >&2; exit 1; }
    env_dir="$MVD_WORK/reference-venv"
    MVD_REF_PYTHON="$env_dir/bin/python"
    if [[ ! -x "$MVD_REF_PYTHON" ]]; then
        uv venv --python 3.8 "$env_dir"
    fi
    packages=(setuptools==69.5.1 wheel==0.45.1 numpy==1.24.4 scipy==1.10.1
              scikit-learn==1.3.2 networkx==2.6.3)
    if [[ -z "${MVD_V0_WORK:-}" ]]; then
        packages+=(tqdm==4.67.1 slither-analyzer==0.8.0 crytic-compile==0.2.0
                   solc-select==0.2.0 py-solc==3.2.0 pysha3==1.0.2)
    fi
    uv pip install --python "$MVD_REF_PYTHON" "${packages[@]}"
fi
exec "$MVD_REF_PYTHON" -m baselines.deep_learning.shared.mvd_hg.export_reference "$@"
