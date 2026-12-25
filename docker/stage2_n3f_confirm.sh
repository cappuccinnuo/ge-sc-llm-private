#!/usr/bin/env bash
# Follow-ups to a finished N3F study. See docs/stage2_n3f_confirm.md.
set -euo pipefail
umask 077
mode=${1:-}
[[ $# -eq 1 && $mode =~ ^(trained-lines|contract-seeds)$ ]] || {
    echo 'Usage: bash docker/stage2_n3f_confirm.sh trained-lines|contract-seeds' >&2; exit 2; }
base=${BASE:-original}
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
normalized=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
original=$B2R_HOME/semgraph-stage2-n2-original-v1
work=${N3F_WORK:-$B2R_HOME/semgraph-stage2-n3f}
[[ -d $work/test ]] || { echo "No finished N3F test in $work. Set N3F_WORK." >&2; exit 1; }
work=$(cd "$work" && pwd -P)
exec 9>>"$work/.lock"
flock -n 9 || { echo 'Another N3F process is using this directory.' >&2; exit 1; }
# Same archive and selection order as stage2_n3f.sh. Never download missing files.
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
if [[ $mode == contract-seeds ]]; then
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
fi
cd "$checkout"
source docker/b2r-autodl.sh
export PYTHONDONTWRITEBYTECODE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1
export PYTORCH_CUDA_ALLOC_CONF=${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMEXPR_NUM_THREADS=1
unset STAGE2_N3 STAGE2_TRAIN_PREFIX STAGE2_EXPANDED_EXPORT STAGE2_PROTOCOL_SHA256 STAGE2_FILE_REFERENCE
export STAGE2_ENGINE=joint-packed
echo "N3F_CONFIRM_START mode=$mode base=$base work=$work"
gpu python -u -m semgraph.stage2.n3f_confirm "$mode" --normalized "$normalized" --original "$original" \
    --predictions "${predictions:-none}" --root "$work" --base "$base" --model "${MODEL:-7b}" \
    --names "${NAMES:-aliased}" --feature "${FEATURE:-question@0.75}" --dim "${DIM:-512}" \
    --arms "${ARMS:-base,edge,llm,gcb,shuffled}" --seeds "${SEEDS:-1,2,3}" --run "${RUN:-real-line-max}" \
    --batch "${BATCH:-256}" --device "${DEVICE:-auto}" --workers "${WORKERS:-auto}"
