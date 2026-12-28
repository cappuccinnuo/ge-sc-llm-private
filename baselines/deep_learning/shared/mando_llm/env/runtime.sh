# Source from the repository root in both setup.sh and run.sh.
export MANDO_LLM_WORK="${MANDO_LLM_WORK:-$PWD/runs/mando_llm}"
mkdir -p "$MANDO_LLM_WORK"
MANDO_LLM_WORK="$(cd "$MANDO_LLM_WORK" && pwd -P)"
export MANDO_DATA_DIR="${MANDO_DATA_DIR:-$MANDO_LLM_WORK/data}"
python="${MANDO_LLM_PYTHON:-$MANDO_LLM_WORK/train-venv/bin/python}"
export PYTHONNOUSERSITE=1 PYTHONUTF8=1 PYTHONHASHSEED=1 DGLBACKEND=pytorch
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS="${MANDO_LLM_THREADS:-1}"
export NVIDIA_TF32_OVERRIDE=0 TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=0
export MPLBACKEND=Agg TOKENIZERS_PARALLELISM=false
# The original checkout contains a macOS library. Build from its vendored grammar.
export TREE_SITTER_LIB_DIR="$MANDO_LLM_WORK/grammar"
export TREE_SITTER_VENDOR_DIR="$PWD/mando/graphs/tree_sitter_codeviews/vendor"
if [[ "${DEVICE:-auto}" == cpu ]]; then export CUDA_VISIBLE_DEVICES=-1; fi

mando_llm_library_path() {
    local prefix lib
    if [[ -z "${MANDO_LLM_PYTHON:-}" ]]; then
        unset DGL_LIBRARY_PATH PYTHONPATH PYTHONHOME
        prefix="$MANDO_LLM_WORK/train-venv"
    elif [[ "$python" == */bin/python* ]]; then
        prefix="${python%/bin/python*}"
    else
        return 0
    fi
    for lib in "$prefix"/lib/python3.*/site-packages/nvidia/*/lib; do
        if [[ -d "$lib" ]]; then
            export LD_LIBRARY_PATH="$lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
        fi
    done
}
mando_llm_library_path
