#!/usr/bin/env bash
# Closed B2R evaluation. test ends after the vector report. Graph fits require a separate command.
set -euo pipefail
umask 077
mode=${1:-check}
[[ $# -le 1 && $mode =~ ^(replay|check|models|bench|vectors|test|train|report)$ ]] || {
    echo 'Usage: bash docker/stage2_n3f.sh [replay|check|models|bench|vectors|test|train|report]' >&2; exit 2; }
base=${BASE:-original}
[[ $base =~ ^(original|normalized)$ ]] || { echo 'BASE must be original or normalized.' >&2; exit 2; }
test_flags=()
if [[ ( $mode == test || $mode == train ) && ${CACHE_ONLY:-0} == 1 ]]; then
    test_flags+=(--cache-only)
fi
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
B2R_HOME=$(cd "$B2R_HOME" && pwd -P)
checkout=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
normalized=$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090
original=$B2R_HOME/semgraph-stage2-n2-original-v1
work=${N3F_WORK:-$B2R_HOME/semgraph-stage2-n3f}
[[ -x $B2R_HOME/train/bin/python ]] || { echo "Missing $B2R_HOME/train/bin/python" >&2; exit 1; }
mkdir -p "$work"
work=$(cd "$work" && pwd -P)
exec 9>>"$work/.lock"
flock -n 9 || { echo 'Another N3F process is using this directory.' >&2; exit 1; }

# Both score types need the corresponding inner table, outer table and result manifest.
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
results=results/b2r-stage2-n2-original-8ee9eae06444c007
predictions=${N3F_PREDICTIONS:-$original/auto/fits/$base}
if [[ $mode != models && $mode != report ]]; then
    if [[ -n ${N3F_PREDICTIONS:-} ]]; then
        complete "$predictions" || { echo "Incomplete N3F_PREDICTIONS: $predictions" >&2; exit 1; }
    elif ! complete "$predictions"; then
        cache=$work/archives/$pin-$base
        predictions=$cache/fits/$base
        if ! complete "$predictions"; then
            if (( ${#test_flags[@]} )); then
                echo "CACHE_ONLY=1 requires complete local predictions for $base. Check N3F_PREDICTIONS." >&2
                exit 1
            fi
            echo "N3F_ARCHIVE_FETCH $pin $base"
            mkdir -p "$work/archives"
            tmp=$(mktemp -d "$work/archives/partial.XXXXXXXX")
            trap 'rm -rf -- "$tmp"' EXIT
            git clone -q --filter=blob:none --depth=1 --no-checkout --single-branch --branch "$results" \
                https://github.com/cappuccinnuo/ge-sc-llm-private.git "$tmp/repo"
            if [[ $(git -C "$tmp/repo" rev-parse HEAD) != "$pin" ]]; then
                git -C "$tmp/repo" fetch --filter=blob:none --depth=1 origin "$pin"
            fi
            git -C "$tmp/repo" sparse-checkout set --no-cone --stdin <<PATTERNS
/fits/$base/C-nofile/*/fold-*/nodes.csv.gz
/fits/$base/C-nofile/*/fold-*/inner_nodes.csv.gz
/fits/$base/C/*/fold-*/files.csv.gz
/fits/$base/C/*/fold-*/inner_files.csv.gz
/fits/$base/*/*/fold-*/result.json
PATTERNS
            git -C "$tmp/repo" checkout -q --detach "$pin"
            complete "$tmp/repo/fits/$base" || { echo 'Incomplete archive.' >&2; exit 1; }
            mkdir -p "$cache"
            [[ ! -e $cache/fits ]] || { echo "Incomplete previous archive at $cache/fits" >&2; exit 1; }
            mv "$tmp/repo/fits" "$cache/"
            rm -rf -- "$tmp"
            trap - EXIT
        fi
    fi
    predictions=$(cd "$predictions" && pwd -P)
fi

cd "$checkout"
source docker/b2r-autodl.sh
export PYTHONDONTWRITEBYTECODE=1 TOKENIZERS_PARALLELISM=false HF_HOME=${HF_HOME:-$B2R_HOME/huggingface}
export TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1
export PYTORCH_CUDA_ALLOC_CONF=${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMEXPR_NUM_THREADS=1
unset STAGE2_N3 STAGE2_TRAIN_PREFIX STAGE2_EXPANDED_EXPORT STAGE2_PROTOCOL_SHA256 STAGE2_FILE_REFERENCE
export STAGE2_ENGINE=joint-packed
if [[ -f .n3f-source ]]; then
    code=$(<.n3f-source)
    [[ $code =~ ^[a-f0-9]{40}$ ]] || { echo 'Invalid .n3f-source' >&2; exit 1; }
    code=api-${code:0:7}
else
    code=$(git rev-parse --short HEAD)
fi
echo "N3F_START mode=$mode code=$code base=$base work=$work"
gpu python -u -m semgraph.stage2.n3f.run "$mode" --normalized "$normalized" --original "$original" \
    --predictions "$predictions" --root "$work" --base "$base" --model "${MODEL:-7b}" --names "${NAMES:-aliased}" \
    --feature "${FEATURE:-question@0.75}" --dim "${DIM:-512}" --tasks "${TASKS:-line,contract}" \
    --arms "${ARMS:-base,edge,llm,gcb,shuffled}" --seeds "${SEEDS:-1,2,3}" --run "${RUN:-main}" \
    --batch "${BATCH:-256}" --workers "${WORKERS:-auto}" --gate "${GATE:-upstream}" --device "${DEVICE:-auto}" \
    "${test_flags[@]}"
