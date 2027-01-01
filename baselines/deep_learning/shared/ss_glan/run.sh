#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
(cd "$here" && sha256sum --strict --quiet -c upstream.sha256 -c assets.sha256)
if [[ "${1:-}" == verify ]]; then
    echo SS_GLAN_SOURCES_OK
    exit 0
fi
export SS_GLAN_WORK="$(realpath -m "${SS_GLAN_WORK:-$PWD/runs/ss_glan}")"
export MANDO_DATA_DIR="$(realpath -m "${MANDO_DATA_DIR:-$SS_GLAN_WORK/data}")"
export PYTHONNOUSERSITE=1 PYTHONUTF8=1 PYTHONHASHSEED=0 TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}" OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
python="${SS_GLAN_PYTHON:-$SS_GLAN_WORK/train-venv/bin/python}"
ref="${SS_GLAN_REF_PYTHON:-$SS_GLAN_WORK/reference-venv/bin/python}"
if [[ "${1:-}" == setup ]]; then
    shift
    exec bash "$here/setup.sh" "$@"
fi
[[ -x "$python" ]] || { echo "Run bash $here/run.sh setup first." >&2; exit 2; }
if [[ "${1:-}" == test ]]; then
    "$python" -m unittest discover -s "$here" -p 'test_*.py' -v
    exec "$ref" -m unittest -v baselines.deep_learning.shared.ss_glan.test_structures
fi
exec "$python" -u -m baselines.deep_learning.shared.ss_glan "$@"
