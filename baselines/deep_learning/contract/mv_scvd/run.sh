#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
env_dir="$PWD/baselines/envs/mv-scvd"
fail() { echo "MV-SCVD: $*" >&2; exit 2; }
# The reference source is optional and never imported by the training code.
if [[ "${1:-}" == upstream || "${1:-}" == verify-upstream ]]; then
    [[ $# == 1 ]] || fail "Usage: bash run.sh $1"
    path=baselines/deep_learning/contract/mv_scvd/upstream
    pin=2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb
    [[ "$(git rev-parse "HEAD:$path")" == "$pin" ]] || fail "Unexpected upstream gitlink."
    [[ ! -L "$path" ]] || fail "Refusing a symlink at $path."
    if [[ "$1" == upstream && ! -e "$path/.git" ]]; then
        git -c core.autocrlf=false -c http.version=HTTP/1.1 submodule update \
            --init --depth 1 --checkout -- "$path"
    fi
    [[ -e "$path/.git" ]] || fail "Missing upstream checkout. Run bash $here/run.sh upstream."
    [[ "$(git -C "$path" rev-parse HEAD)" == "$pin" ]] || fail "Unexpected upstream revision."
    (cd "$here" && sha256sum --check --strict --quiet upstream.sha256)
    echo "MV_SCVD_UPSTREAM_OK $pin files=$(wc -l < "$here/upstream.sha256")"
    exit 0
fi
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
