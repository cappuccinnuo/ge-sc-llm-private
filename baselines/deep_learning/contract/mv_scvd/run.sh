#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
env_dir="$PWD/baselines/envs/mv-scvd"
fail() { echo "MV-SCVD: $*" >&2; exit 2; }
[[ -f "$env_dir/setup.sh" && -f baselines/common/inputs.py ]] ||
    fail "Missing shared files. Use baselines/envs/mv-scvd/checkout.paths."
export PYTHONNOUSERSITE=1 PYTHONUTF8=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}" OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-$OMP_NUM_THREADS}" MPLBACKEND=Agg
export DEVICE="${DEVICE:-auto}" WORKERS="${WORKERS:-auto}"
[[ "$DEVICE" =~ ^(auto|cpu|cuda(:[0-9]+)?)$ ]] || fail "DEVICE must be auto, cpu, cuda or cuda:N."
[[ "$WORKERS" =~ ^(auto|[1-9][0-9]*)$ ]] || fail "WORKERS must be auto or a positive integer."
export MV_SCVD_WORK="$(realpath -m "${MV_SCVD_WORK:-$PWD/runs/mv_scvd}")"
export MANDO_DATA_DIR="$(realpath -m "${MANDO_DATA_DIR:-$MV_SCVD_WORK/data}")"
if [[ "${1:-}" == setup ]]; then
    shift
    exec bash "$env_dir/setup.sh" "$@"
fi
export MV_SCVD_PYTHON="${MV_SCVD_PYTHON:-$MV_SCVD_WORK/train-venv/bin/python}"
export MV_SCVD_REF_PYTHON="${MV_SCVD_REF_PYTHON:-$MV_SCVD_WORK/reference-venv/bin/python}"
py="$MV_SCVD_PYTHON"
if [[ "${1:-}" == prepare ]]; then py="$MV_SCVD_REF_PYTHON"; fi
[[ -x "$py" ]] || fail "Missing $py. Run bash $here/run.sh setup first."
export PATH="${py%/*}:$PATH"
if [[ "${1:-}" == test ]]; then
    tests=()
    for path in baselines/deep_learning/contract/mv_scvd/tests/test_*.py; do
        if [[ "$path" == */test_graphs.py ]]; then
            PATH="${MV_SCVD_REF_PYTHON%/*}:$PATH" "$MV_SCVD_REF_PYTHON" -m unittest -v "$path"
        else
            tests+=("$path")
        fi
    done
    exec "$py" -m unittest -v "${tests[@]}"
fi
exec "$py" -u -m baselines.deep_learning.contract.mv_scvd "$@"
