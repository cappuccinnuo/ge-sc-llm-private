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

probe() {
    local category=$1 max_workers=$2 candidate workers batch dir label log start elapsed
    local probe_args=()
    local candidates=("3 0" "2 0" "3 16" "2 16" "1 0" "1 16" "1 4" "1 1")
    for candidate in "${candidates[@]}"; do
        read -r workers batch <<< "$candidate"
        if ((workers > max_workers)); then continue; fi
        label="workers${workers}-batch${batch}"
        dir=$(mktemp -d "$work/probe-$label-XXXXXX")
        ln -s ../graphs-B2R "$dir/graphs-B2R"
        ln -s ../semgraph "$dir/semgraph"
        log="$out/logs/$(basename "$dir").log"
        echo "Testing $workers worker(s), batch-files $batch. Starting with $category V3, then all 105 two-epoch graph/fold checks. Log: $log"
        start=$SECONDS
        probe_args=("${common[@]}" "${protocol[@]}" --work "$dir" --epochs 2 --repeat 5
                    --seed 1 --capacity-only --workers "$workers" --batch-files "$batch")
        # Test the largest graph first; the second call reuses those five completed folds.
        if { gpu python -u -m semgraph train "${probe_args[@]}" --variants V3 --categories "$category" &&
             gpu python -u -m semgraph train "${probe_args[@]}" --variants V3 P V0 --categories "${categories[@]}"; } 2>&1 | tee "$log"; then
            "$py" -m semgraph.b2r_line probes --work "$dir" --batch-files "$batch" --workers "$workers"
            elapsed=$((SECONDS-start))
            "$py" - "$category" "$workers" "$batch" "$elapsed" "$out" "$commit" <<'PY'
import sys
from pathlib import Path
from mandohgt.b2r_folds import digest
from semgraph.b2r_line import read, write
cat, workers, batch, seconds, out, commit = sys.argv[1:]
write(Path(out)/"selection.json", dict(category=cat, workers=int(workers), batch_files=int(batch),
      probe_epochs=2, probe_folds=5, elapsed_seconds=int(seconds), commit=commit,
      preflight_sha256=digest(read(Path(out)/"preflight.json"))))
PY
            echo "Selected $workers worker(s), batch-files $batch, completed in ${elapsed}s."
            return
        fi
        tail -n 16 "$log"
        if ! grep -Eiq 'out of memory|OutOfMemoryError|cudaErrorMemoryAllocation|CUDA_ERROR_OUT_OF_MEMORY|CUBLAS_STATUS_ALLOC_FAILED|Cannot allocate memory|std::bad_alloc' "$log"; then
            echo "Probe failed. Full diagnostic: $log" >&2
            return 1
        fi
    done
    echo "No tested configuration fits. Diagnostics: $out/logs." >&2
    return 1
}

accept() {
    local category marker largest py max_workers=${B2R_MAX_WORKERS:-3}
    case "$max_workers" in 1|2|3) ;; *) echo "B2R_MAX_WORKERS must be 1, 2 or 3." >&2; return 2 ;; esac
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
    "$py" - "$work" <<'PY'
import sys
from pathlib import Path
from mandohgt import dataset_b, sources
dataset_b.fetch(dataset="B2R")
sources.fetch_compilers(Path(sys.argv[1]).resolve(), "B2R")
PY
    for category in "${categories[@]}"; do
        marker="$out/graphs/$category.commit"
        if [[ -s $marker && $(cat "$marker") == "$commit" ]] &&
                "$py" -m semgraph.b2r_line check --category "$category"; then
            echo "$category already verified."
            continue
        fi
        echo "Building and verifying $category line graphs."
        "$py" -m semgraph.b2r_line build --work "$work" --category "$category" --processes "${BUILD_PROCESSES:-4}"
        "$py" -m semgraph.b2r_line verify --category "$category"
        echo "$commit" > "$marker.tmp" && mv "$marker.tmp" "$marker"
    done
    if [[ -s $out/selection.json && -s $out/preflight.json && $(selection commit) == "$commit" ]] &&
            gpu python -m semgraph.b2r_line runtime && (( $(selection workers) <= max_workers )); then
        echo "Using the recorded GPU setting."
    else
        largest=$("$py" -m semgraph.b2r_line largest)
        probe "$largest" "$max_workers"
    fi
    "$py" -c 'from semgraph.b2r_line import OUT, verify_selection; verify_selection(OUT)'
    echo "$commit" > "$out/accepted_commit.tmp" && mv "$out/accepted_commit.tmp" "$out/accepted_commit"
    echo "Seven line categories accepted. Ready for final."
}

selection() {
    python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$out/selection.json" "$1"
}

need_accept() {
    if [[ ! -s $out/accepted_commit || $(cat "$out/accepted_commit") != "$commit" ||
            ! -s $out/selection.json || $(selection commit) != "$commit" ]]; then
        echo "Run bash docker/semgraph-b2r-line.sh accept at this commit first." >&2
        return 1
    fi
}

final() {
    need_accept
    local batch workers seed
    workers=$(selection workers)
    batch=$(selection batch_files)
    gpu python -m semgraph.b2r_line ready
    for seed in 1 2; do
        echo "Training seed $seed: V0/V3/P, seven categories, five folds."
        gpu python -u -m semgraph train --work "$work" "${common[@]}" "${protocol[@]}" \
            --variants V3 P V0 --epochs 50 --seed "$seed" --repeat 5 --batch-files "$batch" --workers "$workers"
    done
    gpu python -m semgraph.b2r_line report --batch-files "$batch"
    echo "All 210 fits are complete. See $out/summary.csv."
}

publish() (
    need_accept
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
        git -C "$tmp" commit -q -m "results: 210 paired B2R line fits on RTX 5080"
        git -C "$tmp" push origin "HEAD:refs/heads/$branch"
    fi
    echo "Results available on $branch"
)

"$stage"
