#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../../.."
export MVD_WORK="${MVD_WORK:-$PWD/runs/mvd_hg}"
mkdir -p "$MVD_WORK"
MVD_WORK="$(cd "$MVD_WORK" && pwd)"
export MANDO_DATA_DIR="${MANDO_DATA_DIR:-$MVD_WORK/data}"
export PYTHONNOUSERSITE=1 PYTHONUTF8=1 PYTHONHASHSEED=1
export OMP_NUM_THREADS="${MVD_THREADS:-1}" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
env_dir="$MVD_WORK/train-venv"
python="${MVD_PYTHON:-$env_dir/bin/python}"
module=baselines.deep_learning.shared.mvd_hg

install_training() {
    if [[ -z "${MVD_PYTHON:-}" ]]; then
        command -v uv >/dev/null || { echo 'Install uv first or set MVD_PYTHON.' >&2; exit 1; }
        if [[ ! -x "$python" ]]; then
            uv venv --python 3.12 "$env_dir"
        fi
        local wheel="${TORCH_WHEEL:-auto}"
        if [[ "$wheel" == auto ]]; then
            wheel=cpu
            if [[ "${DEVICE:-auto}" != cpu ]] && nvidia-smi -L >/dev/null 2>&1; then wheel=cu128; fi
        fi
        case "$wheel" in cpu|cu128) ;; *) echo 'TORCH_WHEEL must be cpu, cu128 or auto' >&2; exit 2;; esac
        uv pip install --python "$python" --torch-backend "$wheel" \
            "torch==2.8.0+$wheel" -r "$here/requirements.txt"
    fi
    "$python" -c 'import torch, torch_geometric, gensim, sklearn; print("Training environment", torch.__version__, torch_geometric.__version__, gensim.__version__, sklearn.__version__)'
}

fetch_upstream() {
    local pin root expected name tmp
    pin="$("$python" -c "from $module.upstream import REVISION; print(REVISION)")"
    root="$MVD_WORK/upstream"
    while read -r expected name; do
        if [[ -f "$root/$name" ]]; then
            echo "$expected  $root/$name" | sha256sum -c - >/dev/null || {
                echo "Unexpected upstream file $root/$name. Left unchanged." >&2
                exit 1
            }
            continue
        fi
        mkdir -p "$root/$(dirname "$name")"
        tmp="$(mktemp "$root/$name.XXXXXX")"
        curl -fsSL --proto '=https' --retry 3 --max-time 120 \
            "https://raw.githubusercontent.com/Astronaut-diode/MVD-HG/$pin/$name" -o "$tmp"
        echo "$expected  $tmp" | sha256sum -c - >/dev/null
        mv "$tmp" "$root/$name"
    done < "$here/upstream.sha256"
    (cd "$root"; sha256sum -c "$here/upstream.sha256")
}

action="${1:-help}"
shift || true
case "$action" in
    setup)
        install_training
        fetch_upstream
        ;;
    prepare)
        [[ "$#" == 1 && ( "$1" == A || "$1" == B2R ) ]] || { echo 'prepare requires A or B2R' >&2; exit 2; }
        "$python" -m "$module" graphs "$1"
        MVD_FETCH=0 bash "$here/build_reference.sh" "$1"
        "$python" -m "$module" check "$1"
        ;;
    reference) exec bash "$here/build_reference.sh" "$@" ;;
    test) exec "$python" -m unittest discover -s "$here" -p 'test_*.py' -v ;;
    plan|graphs|check|run|smoke) exec "$python" -m "$module" "$action" "$@" ;;
    *) echo "Usage: bash $here/run.sh setup|test|plan|prepare|graphs|reference|check|smoke|run [A|B2R] [options]" >&2; exit 2 ;;
esac
