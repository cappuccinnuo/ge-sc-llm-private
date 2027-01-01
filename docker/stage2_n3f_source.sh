#!/usr/bin/env bash
# Same attention network, other function vectors: is Qwen worth it? See docs/stage2_n3f_source.md.
set -euo pipefail
umask 077
mode=${1:-}
[[ $# -eq 1 && $mode =~ ^(check|train|report|run)$ ]] || {
    echo 'Usage: [SEEDS=1] [VERSIONS=gcb,swapped,none] bash docker/stage2_n3f_source.sh check|train|report|run' >&2; exit 2; }
base=${BASE:-original}
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
normalized=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
original=$B2R_HOME/semgraph-stage2-n2-original-v1
work=${N3F_WORK:-$B2R_HOME/semgraph-stage2-n3f}
[[ -d $work/vectors ]] || { echo "No finished N3F vectors in $work. Set N3F_WORK." >&2; exit 1; }
work=$(cd "$work" && pwd -P)
exec 9>>"$work/.lock"
flock -n 9 || { echo 'Another N3F process is using this directory.' >&2; exit 1; }
# Same archive and selection order as stage2_n3f.sh. Never download a missing archive.
complete() {
    local arm table category k
    for arm in C C-nofile; do
        if [[ $arm == C ]]; then table=files; else table=nodes; fi
        for category in access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls; do
            for k in {0..4}; do
                local d=$1/$arm/$category/fold-$k
                [[ -s $d/result.json && -s $d/$table.csv.gz && -s $d/inner_$table.csv.gz ]] || return 1
            done
        done
    done
}
pin=4924e5206daac22fcadab04e609be220f8c7cf5f
predictions=${N3F_PREDICTIONS:-}
if [[ -z $predictions ]]; then
    for d in "$original/auto/fits/$base" "$work/archives/$pin-$base/fits/$base"; do
        if complete "$d"; then predictions=$d; break; fi
    done
fi
if [[ -z $predictions ]] || ! complete "$predictions"; then
    echo 'Missing local C or C-nofile archive. Set N3F_PREDICTIONS to the complete fits directory.' >&2
    exit 1
fi
predictions=$(cd "$predictions" && pwd -P)
cd "$checkout"
source docker/b2r-autodl.sh
export PYTHONDONTWRITEBYTECODE=1 TOKENIZERS_PARALLELISM=false
if [[ -z ${HF_HOME:-} && -d /root/n3f-huggingface/hub ]]; then HF_HOME=/root/n3f-huggingface; fi
export HF_HOME=${HF_HOME:-$B2R_HOME/huggingface}
export HF_HUB_CACHE=${HF_HUB_CACHE:-$HF_HOME/hub}
export TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1
export PYTORCH_CUDA_ALLOC_CONF=${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMEXPR_NUM_THREADS=1
unset STAGE2_N3 STAGE2_TRAIN_PREFIX STAGE2_EXPANDED_EXPORT STAGE2_PROTOCOL_SHA256 STAGE2_FILE_REFERENCE
export STAGE2_ENGINE=joint-packed
echo "N3F_SOURCE_START mode=$mode seeds=${SEEDS:-1} versions=${VERSIONS:-gcb,swapped,none} base=$base work=$work workers=${WORKERS:-auto} batch=${BATCH:-256} offline=1"
gpu python -u -m semgraph.stage2.n3f_source "$mode" --normalized "$normalized" --original "$original" \
    --predictions "$predictions" --root "$work" --base "$base" --model "${MODEL:-7b}" \
    --names "${NAMES:-aliased}" --feature "${FEATURE:-question@0.75}" --dim "${DIM:-512}" \
    --run "${RUN:-real-line-max}" --locate-out "${LOCATE_OUT:-main}" --out "${OUT:-main}" \
    --seeds "${SEEDS:-1}" --versions "${VERSIONS:-gcb,swapped,none}" \
    --batch "${BATCH:-256}" --device "${DEVICE:-auto}" --workers "${WORKERS:-auto}"
