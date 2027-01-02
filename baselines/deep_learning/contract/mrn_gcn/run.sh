#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
fail() { echo "MRN_GCN_ERROR $*" >&2; exit 2; }
[[ -f baselines/envs/mrn-gcn/setup.sh && -f baselines/common/inputs.py ]] ||
    fail "Missing files. Use baselines/envs/mrn-gcn/checkout.paths."
unset PYTHONPATH PYTHONHOME
export PYTHONNOUSERSITE=1 PYTHONUTF8=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}" OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS="$OMP_NUM_THREADS"
export DEVICE="${DEVICE:-auto}" WORKERS="${WORKERS:-auto}" MRN_GCN_PARALLEL="${MRN_GCN_PARALLEL:-auto}"
[[ "$DEVICE" =~ ^(auto|cpu|cuda(:[0-9]+)?)$ ]] || fail "Use DEVICE=auto, cpu, cuda or cuda:N."
for value in "$WORKERS" "$MRN_GCN_PARALLEL"; do
    [[ "$value" =~ ^(auto|[1-9][0-9]*)$ ]] || fail "Use auto or a positive worker count."
done
export MRN_GCN_WORK="$(realpath -m "${MRN_GCN_WORK:-$PWD/runs/mrn_gcn}")"
export MANDO_DATA_DIR="$(realpath -m "${MANDO_DATA_DIR:-$MRN_GCN_WORK/data}")"
[[ "$MRN_GCN_WORK" != / ]] || fail "Use a dedicated MRN_GCN_WORK directory."
if [[ "${1:-}" == upstream || "${1:-}" == verify-upstream ]]; then
    exec bash "$here/reference.sh" "$@"
fi
if [[ "${1:-}" == setup ]]; then
    shift
    exec bash baselines/envs/mrn-gcn/setup.sh "$@"
fi
export MRN_GCN_PYTHON="${MRN_GCN_PYTHON:-$MRN_GCN_WORK/train-venv/bin/python}"
[[ "$MRN_GCN_PYTHON" == /* && -x "$MRN_GCN_PYTHON" ]] ||
    fail "Run bash $here/run.sh setup or provide an absolute MRN_GCN_PYTHON path."
export PATH="${MRN_GCN_PYTHON%/*}:$PATH"
if [[ "${1:-}" == audit ]]; then
    [[ $# == 1 ]] || fail 'Expected audit without arguments, after preparing both datasets.'
    exec "$MRN_GCN_PYTHON" -u -m baselines.deep_learning.contract.mrn_gcn.checks.overlap
fi
if [[ "${1:-}" == test ]]; then
    [[ $# == 1 ]] || fail 'Expected test without arguments.'
    # Keep simulated OOM messages out of successful training logs.
    exec "$MRN_GCN_PYTHON" -m unittest discover -v -b -s "$here/tests"
fi
exec "$MRN_GCN_PYTHON" -u -m baselines.deep_learning.contract.mrn_gcn "$@"
