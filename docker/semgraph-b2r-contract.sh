#!/usr/bin/env bash
# B2R contract experiment with a Docker (5080) or AutoDL (4090) runtime.
set -euo pipefail
cd "$(dirname "$0")/.."
profile=5080
if [[ ${1:-} == --4090 ]]; then
    profile=4090
    shift
elif [[ $(git branch --show-current) == train/b2r-contract-4090 ]]; then
    profile=4090
fi
stage=${1:-}
case "$stage" in check|accept|final|publish) ;; *)
    echo "Usage: bash docker/semgraph-b2r-contract.sh [--4090] {check|accept|final|publish}" >&2
    exit 2
esac
source docker/semgraph-b2r-common.sh
work=$(experiment_field "contract.work.$profile")
out=$(experiment_field contract.out)
out=${out/\{profile\}/$profile}
paths=()
if [[ $profile == 4090 ]]; then
    paths=(--work "$work" --out "$out")
fi
module=semgraph.b2r_contract
mkdir -p "$work" "$out/logs" "$out/graphs"
exec 9>"$work/.stage.lock"
flock -n 9 || { echo "A B2R contract stage is already active." >&2; exit 1; }
commit=$(git rev-parse HEAD)
git diff --quiet HEAD -- mandohgt semgraph hcg docker || { echo "Commit pipeline changes before running." >&2; exit 1; }
export PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
exec > >(tee -a "$out/logs/$stage.log") 2>&1
echo "B2R contract RTX $profile $stage ($experiment experiment) at $commit, $(date -Is)"
if [[ $profile == 4090 ]]; then
    source docker/b2r-autodl.sh
else
    gpu() { bash docker/run.sh env PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 SEMGRAPH_EXPERIMENT="$experiment" "$@"; }
fi
settings=()
if [[ -n ${WORKERS:-} ]]; then
    [[ $WORKERS =~ ^[1-9][0-9]*$ ]] || { echo "WORKERS must be a positive integer"; exit 2; }
    settings+=(--workers "$WORKERS")
fi
if [[ -n ${BATCH:-} ]]; then
    [[ $BATCH =~ ^(0|[1-9][0-9]*)$ ]] || { echo "BATCH must be a nonnegative file count"; exit 2; }
    settings+=(--batch-files "$BATCH")
fi
[[ ${REPEATS:-1} == 1 ]] || { echo "This experiment uses one training seed and five folds."; exit 2; }

check() {
    if [[ $profile == 4090 ]]; then
        py=build_cpu
        check_autodl
        return
    fi
    if ! py=$(host_python); then
        [[ -z ${BUILD_PYTHON:-} ]] || { echo "BUILD_PYTHON requires Python 3.8 and slither-analyzer 0.8.0"; return 1; }
        bash mandohgt/env/setup.sh cpu "$work/build-env"
        py=$(host_python)
    fi
    export PATH="$(dirname "$py"):$PATH"
    "$py" -c 'from mandohgt.sources import vendored_code_matches as check; assert not check(), "vendored build code differs"'
    gpu python docker/check_env.py --hgt-only
}

accept() {
    local py c marker fetched=0
    check
    # A fresh worktree can read the already-pinned source checkouts from the line run.
    local sibling="$PWD/../semgraph-b2r-line/data"
    if [[ -z ${MANDO_DATA_DIR:-} && -d $sibling/LLMAV ]] && "$py" - "$sibling" <<'PYCACHE'
import sys
from mandohgt import dataset_b
from hcg.sources import repos
repos.verify(sys.argv[1], dataset_b.REPOSITORIES + ("LLMAV",))
PYCACHE
    then
        export MANDO_DATA_DIR="$sibling"
    fi
    "$py" -m "$module" folds "${paths[@]}"
    for c in access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls; do
        marker="$out/graphs/$c.commit"
        if [[ -s $marker && $(<"$marker") == "$commit" ]] && "$py" -m "$module" check "${paths[@]}" --category "$c"; then
            echo "$c reuses its verified $(experiment_field contract.variants) contract graphs."
            continue
        fi
        if ((fetched == 0)); then
            "$py" - "$work" "$sibling/mandohgt-b2r-line-kfold5/solc" <<'PY'
import shutil
import sys
from pathlib import Path
from mandohgt import config, dataset_b, sources
dataset_b.fetch(dataset="B2R")
work = Path(sys.argv[1]).resolve()
store = sources.solc_dir(work)
store.mkdir(parents=True, exist_ok=True)
for version in config.compilers("B2R"):
    name = "solc-" + version
    cached = Path(sys.argv[2]) / name
    if cached.is_file() and not (store / name).exists():
        shutil.copyfile(cached, store / name)
sources.fetch_compilers(work, "B2R")  # checks every binary against its pinned digest
PY
            fetched=1
        fi
        "$py" -m "$module" build "${paths[@]}" --category "$c" --processes "${BUILD_PROCESSES:-4}"
        printf '%s\n' "$commit" > "$marker.tmp"
        mv "$marker.tmp" "$marker"
    done
    gpu python -u -m "$module" benchmark "${paths[@]}" --commit "$commit" "${settings[@]}"
    printf '%s\n' "$commit" > "$out/accepted_commit.tmp"
    mv "$out/accepted_commit.tmp" "$out/accepted_commit"
    echo "Acceptance complete. Selected configuration and all probe outcomes: $out/selection.json"
}

need_accept() {
    [[ -s $out/accepted_commit && $(<"$out/accepted_commit") == "$commit" ]] || {
        echo "First run bash docker/semgraph-b2r-contract.sh accept at this commit."; return 1;
    }
}

final() {
    need_accept
    if ((${#settings[@]})); then
        gpu python -u -m "$module" benchmark "${paths[@]}" --commit "$commit" "${settings[@]}"
    fi
    gpu python -u -m "$module" final "${paths[@]}" --commit "$commit"
    echo "70/70 verified. See $out/summary.csv and $out/fold_metrics.csv."
}

publish() {
    need_accept
    publish_b2r_results contract "$module" "${paths[@]}" --commit "$commit"
}

"$stage"
