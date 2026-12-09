#!/usr/bin/env bash
# B2R line-level training on the RTX 5080. See docs/history/training_changes_b2r_line_kfold5.md.
set -euo pipefail
cd "$(dirname "$0")/.."
stage=${1:-}
case "$stage" in accept|final|publish) ;; *) echo "Usage: bash docker/semgraph-b2r-line.sh {accept|final|publish}" >&2; exit 2 ;; esac
work=data/mandohgt-b2r-line-kfold5
out=runs/b2r-line-5080
mkdir -p "$work" "$out/logs"
exec 9>"$work/.stage.lock"
flock -n 9 || { echo "Another B2R stage is active in this checkout." >&2; exit 1; }
commit=$(git rev-parse HEAD)
# Freeze the actual code and corpus used. Generated data in this checkout are git-ignored.
git diff --quiet HEAD -- mandohgt semgraph hcg docker || { echo "Commit the local pipeline changes before running." >&2; exit 1; }
export PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
exec > >(tee -a "$out/logs/$stage.log") 2>&1
echo "B2R $stage at $commit, $(date -Is)"
categories=(access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls)
common=(--dataset B2R --labels category --levels node)
protocol=(--split file_kfold5 --device cuda:0)
gpu() { bash docker/run.sh env PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 "$@"; }

faithful() {
    "$1" -c 'import slither, sys; from importlib.metadata import version; sys.exit(sys.version_info[:2] != (3, 8) or version("slither-analyzer") != "0.8.0")' >/dev/null 2>&1
}

host_python() {
    if [[ -n ${BUILD_PYTHON:-} ]]; then faithful "$BUILD_PYTHON" && command -v "$BUILD_PYTHON"; return; fi
    local py prefix
    for py in "$PWD/$work/build-env/bin/python" "$PWD/.venv-mandohgt/bin/python" "$PWD/../semgraph/.venv-mandohgt/bin/python"; do
        if [[ -x $py ]] && faithful "$py"; then echo "$py"; return; fi
    done
    if command -v conda >/dev/null; then
        prefix=$(conda env list | awk '$1=="mandohgt" {print $NF}')
        if [[ -n $prefix && -x $prefix/bin/python ]] && faithful "$prefix/bin/python"; then echo "$prefix/bin/python"; return; fi
    fi
    return 1
}

# WORKERS and BATCH follow the Dataset A launcher. Zero files means one batch for the fold.
validate_settings() {
    if [[ -n ${WORKERS:-} && ! $WORKERS =~ ^[1-9][0-9]*$ ]]; then
        echo "WORKERS must be a positive integer." >&2; return 2
    fi
    if [[ -n ${BATCH:-} && ! $BATCH =~ ^(0|[1-9][0-9]*)$ ]]; then
        echo "BATCH must be zero or a positive number of files." >&2; return 2
    fi
    if [[ -z ${WORKERS:-} && -n ${B2R_MAX_WORKERS:-} && ! $B2R_MAX_WORKERS =~ ^[1-9][0-9]*$ ]]; then
        echo "B2R_MAX_WORKERS must be a positive integer." >&2; return 2
    fi
}

selection() {
    python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$out/selection.json" "$1"
}

select_gpu_setting() {
    local saved_workers="" workers batch dir log
    if [[ -s $out/selection.json ]]; then
        saved_workers=$(selection workers 2>/dev/null) || saved_workers=""
    fi
    [[ $saved_workers =~ ^[1-9][0-9]*$ ]] || saved_workers=""
    workers=${WORKERS:-${saved_workers:-4}}
    if [[ -z ${WORKERS:-} && -n ${B2R_MAX_WORKERS:-} ]] && ((workers > B2R_MAX_WORKERS)); then
        workers=$B2R_MAX_WORKERS
    fi
    if [[ -s $out/preflight.json && $saved_workers == "$workers" && $(selection commit) == "$commit" &&
            ( -z ${BATCH:-} || $(selection batch_files) == "$BATCH" ) ]] &&
            gpu python -m semgraph.b2r_line runtime; then
        echo "Using accepted WORKERS=$workers BATCH=$(selection batch_files)."
        return 0
    fi

    local batches=(0 16)
    if [[ -n ${BATCH:-} ]]; then batches=("$BATCH"); fi
    for batch in "${batches[@]}"; do
        dir=$(mktemp -d "$work/probe-workers$workers-batch$batch-XXXXXX")
        ln -s ../graphs-B2R "$dir/graphs-B2R"
        ln -s ../semgraph "$dir/semgraph"
        log="$out/logs/$(basename "$dir").log"
        if gpu python -u -m semgraph.b2r_line sample --work "$dir" --out "$out" --commit "$commit" \
                --workers "$workers" --batch-files "$batch" 2>&1 | tee "$log"; then
            return 0
        fi
        if [[ -n ${BATCH:-} || $batch == 16 ]] ||
                ! grep -Eiq 'out of memory|OutOfMemoryError|cudaErrorMemoryAllocation|CUDA_ERROR_OUT_OF_MEMORY|CUBLAS_STATUS_ALLOC_FAILED|Cannot allocate memory|std::bad_alloc' "$log"; then
            echo "Capacity probe failed for WORKERS=$workers BATCH=$batch. See $log." >&2
            return 1
        fi
        echo "Whole-fold allocation failed. Testing BATCH=16 with the same $workers worker(s)."
    done
}

reuse_graphs() {
    local py=$1 category=$2 marker=$3 previous
    [[ -s $marker ]] || return 1
    previous=$(cat "$marker")
    if [[ $previous != "$commit" ]]; then
        # This driver and the verification CLI can change independently of the graph builders.
        git diff --quiet "$previous" "$commit" -- hcg mandohgt semgraph ':(exclude)semgraph/b2r_line.py' || return 1
    fi
    "$py" -m semgraph.b2r_line check --category "$category" || return 1
    if [[ $previous != "$commit" ]]; then
        "$py" -m semgraph.b2r_line verify --category "$category" || return 1
    fi
}

accept() {
    local category marker py fetched=0
    if ! py=$(host_python); then
        if [[ -n ${BUILD_PYTHON:-} ]]; then echo "BUILD_PYTHON must provide Python 3.8 and slither-analyzer 0.8.0." >&2; return 1; fi
        bash mandohgt/env/setup.sh cpu "$work/build-env"
        py=$(host_python)
    fi
    # When a sibling venv is reused, solc-select and its wrappers must be on the host PATH too.
    export PATH="$(dirname "$py"):$PATH"
    "$py" - <<'PY'
import sys, slither
from importlib.metadata import version
if sys.version_info[:2] != (3, 8) or version("slither-analyzer") != "0.8.0":
    raise SystemExit("The B2R graph build uses Python 3.8 and slither-analyzer 0.8.0")
from mandohgt.sources import vendored_code_matches
if vendored_code_matches():
    raise SystemExit("Vendored graph/training code differs from its pinned source")
PY
    gpu python docker/check_env.py --hgt-only
    "$py" -m semgraph.b2r_line folds
    for category in "${categories[@]}"; do
        marker="$out/graphs/$category.commit"
        if reuse_graphs "$py" "$category" "$marker"; then
            echo "$category reuses its verified graphs."
        else
            if ((fetched == 0)); then
                "$py" - "$work" <<'PYFETCH'
import sys
from pathlib import Path
from mandohgt import dataset_b, sources
dataset_b.fetch(dataset="B2R")
sources.fetch_compilers(Path(sys.argv[1]).resolve(), "B2R")
PYFETCH
                fetched=1
            fi
            echo "Building and verifying $category line graphs."
            "$py" -m semgraph.b2r_line build --work "$work" --category "$category" --processes "${BUILD_PROCESSES:-4}"
            "$py" -m semgraph.b2r_line verify --category "$category"
        fi
        echo "$commit" > "$marker.tmp" && mv "$marker.tmp" "$marker"
    done
    if [[ -n ${WORKERS:-} || -n ${BATCH:-} || -n ${B2R_MAX_WORKERS:-} ]]; then
        select_gpu_setting
    fi
    echo "$commit" > "$out/accepted_commit.tmp" && mv "$out/accepted_commit.tmp" "$out/accepted_commit"
    echo "Seven line categories accepted. Ready for final."
}

need_accept() {
    if [[ ! -s $out/accepted_commit || $(cat "$out/accepted_commit") != "$commit" ]]; then
        echo "Run bash docker/semgraph-b2r-line.sh accept at this commit first." >&2
        return 1
    fi
}

final() {
    need_accept
    local batch workers seed repeats=${REPEATS:-2}
    if [[ -z ${REPEATS:-} && -f $out/training_repeats ]]; then
        repeats=$(<"$out/training_repeats")
    fi
    case $repeats in
        1|2) ;;
        *) echo "REPEATS must be 1 or 2 training seeds. Each seed uses all five folds." >&2; return 2 ;;
    esac
    select_gpu_setting
    workers=$(selection workers)
    batch=$(selection batch_files)
    gpu python -m semgraph.b2r_line ready
    # Record the seed count for bare restarts, the report and a later publish.
    printf '%s\n' "$repeats" > "$out/training_repeats.tmp"
    mv "$out/training_repeats.tmp" "$out/training_repeats"
    for ((seed=1; seed<=repeats; seed++)); do
        echo "Training seed $seed on V0/V3/P, seven categories, five folds with WORKERS=$workers BATCH=$batch."
        gpu python -u -m semgraph train --work "$work" "${common[@]}" "${protocol[@]}" \
            --variants V3 P V0 --epochs 50 --seed "$seed" --repeat 5 --batch-files "$batch" --workers "$workers"
    done
    gpu python -m semgraph.b2r_line report --batch-files "$batch"
    echo "Completed all five folds for the requested training seeds. See $out/summary.csv."
}

publish() (
    need_accept
    if [[ ! -s $out/selection.json || $(selection commit) != "$commit" ]]; then
        echo "Run final with the training configuration for this commit before publishing." >&2
        return 1
    fi
    local tmp branch digest existing staging
    # Stage only portable evidence for this protocol. Raw graphs and the probe run trees stay local.
    tmp=$(mktemp -d "${TMPDIR:-/tmp}/b2r-line-publish-XXXXXX")
    local bundle="$work/bundles"
    mkdir -p "$bundle"
    staging=$(mktemp -d "$bundle/bundle-XXXXXX")
    cleanup() {
        if [[ -f $tmp/.git ]]; then git worktree remove --force "$tmp"; else rmdir "$tmp"; fi
        rm -rf -- "$staging"
    }
    trap cleanup EXIT
    # Docker can write into the checkout, while the Git worktree lives outside its mount.
    gpu python -m semgraph.b2r_line bundle --dest "$staging" --batch-files "$(selection batch_files)"
    git worktree add --quiet --detach "$tmp" "$commit"
    cp -R "$staging/." "$tmp/"
    git -C "$tmp" add --sparse -f "$work/runs" "$work/splits/B2R/file_kfold5" "$out"
    digest=$(git -C "$tmp" write-tree)
    branch="results/b2r-line-5080-${commit:0:8}-${digest:0:10}"
    existing=$(git ls-remote origin "refs/heads/$branch")
    if [[ -n $existing ]]; then
        git -C "$tmp" fetch --quiet origin "refs/heads/$branch"
        [[ $(git -C "$tmp" rev-parse 'FETCH_HEAD^{tree}') == "$digest" ]] || { echo "Conflicting results branch $branch" >&2; return 1; }
    else
        git -C "$tmp" commit -q -m "results: five-fold B2R line evaluation on RTX 5080"
        git -C "$tmp" push origin "HEAD:refs/heads/$branch"
    fi
    echo "Results available on $branch"
)

if [[ $stage != publish ]]; then validate_settings; fi
"$stage"
