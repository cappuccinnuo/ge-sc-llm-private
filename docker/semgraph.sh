#!/usr/bin/env bash
# MANDO-HGT + semgraph on the RTX 5080: graphs built on the host (Slither 0.8.0, Python 3.8),
# training in the image (docker/run.sh). Run on the host, from the semgraph worktree:
#
#   bash docker/semgraph.sh accept     # G1-G4: image check, graph build, G2 graphs, G3 model, G4 batching
#   G5_MARGIN=<points> bash docker/semgraph.sh g5   # V0 on the 5080 equal to the 3050's results (its results branch)
#   bash docker/semgraph.sh final      # G6, then V0 V3 P x REPEATS (10) on WORKERS (4), reports, tests
#   bash docker/semgraph.sh supplement # V2 (line level) and contract level with trained HGT layers
#   bash docker/semgraph.sh publish <name>   # push runs/semgraph-5080 and the run results to a results branch
#
# Steps and gates: docker/README.md, section 7. Every stage stops at its first failure and
# appends to runs/semgraph-5080/<stage>.log. Rerunning a stage resumes training where it
# stopped; graphs are rebuilt each time (same content; semgraph reuses its cached facts).
# g5 runs only after accept passed, final only after g5 passed. For the long stages: run
# inside tmux, or
#   nohup bash docker/semgraph.sh final >/dev/null 2>&1 &   (then: tail -f runs/semgraph-5080/final.log)
#
# Settings (environment):
#   BUILD_PYTHON  interpreter of the build environment (default: .venv-mandohgt, else the conda
#                 env mandohgt, else one is created with mandohgt/env/setup.sh)
#   RESULTS_3050  the 3050's results branch for g5 (default: the newest results/semgraph-dev-3050-*)
#   G5_MARGIN     required for g5: the largest 5080-3050 difference in buggy F1 points that counts
#                 as the same result (90% intervals of the mean difference must lie within it)
#   WORKERS       training processes sharing the GPU (default: the number final chose its batch
#                 size with, else 4; mandohgt/schedule.py). G6 first checks that they give
#                 sequential training's results
#   SUPPLEMENT_REPEATS  repeats per category in supplement (default 6)
#   REPEATS       repeats per category in final (default 10). Raising it later and rerunning
#                 final keeps the repeats already trained and adds the rest
#   BATCH         --batch-files for final (default: 0, one batch per graph, if a 2-epoch run on the
#                 largest set of each level fits in GPU memory; else 16)
#   DEVICE        training device (default cuda:0); CONTAINER: how to run a command in the image
#                 (default docker/run.sh)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
STAGE="${1:-}"
case "$STAGE" in accept|g5|final|supplement|publish) ;; *) sed -n '2,9p' "$0"; exit 2 ;; esac
OUT=runs/semgraph-5080
mkdir -p "$OUT/.done"
exec > >(tee -a "$OUT/$STAGE.log") 2>&1
echo; echo "##### $STAGE $(date -Is) at $(git rev-parse --short HEAD)"
read -r -a IMAGE <<< "${CONTAINER:-docker/run.sh}"
DEVICE="${DEVICE:-cuda:0}"
L="--labels category"

step() {          # step <name> <command...>
    local name="$1" start=$SECONDS
    shift
    echo; echo "=== $name"
    "$@"
    echo "--- $name: $((SECONDS - start)) s"
}

# What an acceptance covers: the code that builds, trains and compares (not the docs).
# The code the gates validate: what builds the graphs and trains. Not this driver: editing a
# later stage (e.g. REPEATS) does not change what accept and g5 checked.
CODE=(mandohgt semgraph docker tests/mandohgt tests/semgraph requirements.txt ':(exclude)*.md'
      ':(exclude)docker/semgraph.sh')

passed() {        # passed <marker>: record the commit the stage passed at
    git rev-parse HEAD > "$OUT/.done/$1"
}

done_with() {     # done_with <marker>: it passed on this code
    [ -f "$OUT/.done/$1" ] && [ -n "$(cat "$OUT/.done/$1")" ] && git diff --quiet "$(cat "$OUT/.done/$1")" -- "${CODE[@]}"
}

need() {          # need <marker> <stage>: a later stage runs only after the earlier one passed, on this code
    [ -f "$OUT/.done/$1" ] || { echo "run 'bash docker/semgraph.sh $2' first (it has not passed yet)" >&2; exit 1; }
    local at
    at=$(cat "$OUT/.done/$1")
    if [ -z "$at" ] || ! git diff --quiet "$at" -- "${CODE[@]}"; then
        echo "the code changed since '$2' passed (at ${at:-an unknown commit}): run 'bash docker/semgraph.sh $2' again" >&2
        exit 1
    fi
}

build_python() {
    if [ -n "${BUILD_PYTHON:-}" ]; then echo "$BUILD_PYTHON"; return; fi
    if [ -x .venv-mandohgt/bin/python ]; then echo "$PWD/.venv-mandohgt/bin/python"; return; fi
    if command -v conda >/dev/null; then
        local prefix
        prefix=$(conda env list | awk '$1 == "mandohgt" {print $NF}')
        if [ -n "$prefix" ]; then echo "$prefix/bin/python"; return; fi
    fi
    return 1
}

make_build_env() {
    if ! dpkg -s libgraphviz-dev >/dev/null 2>&1; then
        echo "the build environment needs the graphviz headers: sudo apt-get install -y build-essential libgraphviz-dev" >&2
        exit 1
    fi
    if command -v conda >/dev/null && conda env list | awk '{print $1}' | grep -qx mando; then
        bash mandohgt/env/setup.sh mando             # clone MANDO-LLM's env (unchanged) to mandohgt
    elif command -v uv >/dev/null; then
        bash mandohgt/env/setup.sh cpu               # new Python 3.8 venv in .venv-mandohgt
    else
        echo "no conda env 'mando' and no uv: install uv (pip install uv) or set BUILD_PYTHON" >&2
        exit 1
    fi
}

accept() {
    step "G1: image, GPU and DGL kernels" "${IMAGE[@]}" python docker/check_env.py
    local py
    py=$(build_python) || { step "build environment" make_build_env; py=$(build_python); }
    step "build environment: $py" "$py" -c "import slither, sys; print(sys.version.split()[0])"
    step "fetch sources and compilers" "$py" -m mandohgt fetch
    # shellcheck disable=SC2086
    step "MANDO-HGT graphs (V0)" "$py" -m mandohgt build $L
    # shellcheck disable=SC2086
    step "semgraph variants" "$py" -m semgraph build $L
    # shellcheck disable=SC2086
    step "build audit" "$py" -m semgraph audit $L
    step "G2: trained graphs equal the reference build" "$py" -m semgraph crosscheck graphs
    step "unit tests in the image" "${IMAGE[@]}" python -m pytest -q tests/mandohgt tests/semgraph
    step "G3: outputs and gradients on the GPU" "${IMAGE[@]}" python -m semgraph crosscheck compare --device "$DEVICE"
    # shellcheck disable=SC2086
    step "G4: batched equals whole-graph training on the GPU" "${IMAGE[@]}" python -m semgraph check-batching $L \
        --categories reentrancy --variants V0 V3 --levels node --batch-files 16 --device "$DEVICE"
    passed accept
    echo; echo "accept: G1-G4 passed"
}

g5() {
    need accept accept
    [ -n "${G5_MARGIN:-}" ] || { echo "set G5_MARGIN: the largest 5080-3050 difference in buggy F1 points that counts as the same result (docker/README.md, section 7)" >&2; exit 2; }
    echo "G5 margin: +-$G5_MARGIN buggy F1"
    local branch="${RESULTS_3050:-}"
    if [ -z "$branch" ]; then
        branch=$(git ls-remote --heads origin 'results/semgraph-dev-3050-*' | awk '{print $2}' | sed 's|refs/heads/||' | sort | tail -1)
    fi
    [ -n "$branch" ] || { echo "no results/semgraph-dev-3050-* branch on origin yet (set RESULTS_3050)" >&2; exit 1; }
    git fetch -q origin "$branch"
    if [ -e data/results-3050/.git ]; then
        git -C data/results-3050 checkout -q --detach FETCH_HEAD
    else
        git worktree add --detach data/results-3050 FETCH_HEAD
    fi
    echo "3050 results: $branch at $(git -C data/results-3050 rev-parse --short HEAD)"
    # shellcheck disable=SC2086
    step "V0, 5 repeats, the 3050's settings" "${IMAGE[@]}" python -m semgraph train $L --variants V0 --repeat 5 \
        --batch-files 16 --device "$DEVICE"
    # shellcheck disable=SC2086
    step "paired comparison with the 3050" "${IMAGE[@]}" python -m semgraph compare $L --batch-files 16 \
        --baseline V0 --variants V0 --baseline-work data/results-3050/data/mandohgt --json "$OUT/g5_compare.json"
    step "G5 verdict: equal to the 3050 within +-$G5_MARGIN buggy F1" "${IMAGE[@]}" python -m semgraph equivalence \
        --json "$OUT/g5_compare.json" --margin "$G5_MARGIN" --repeats 5 --require-gpu
    passed g5
    echo; echo "g5: passed"
}

largest_sets() {   # "<line-level category> <contract-level category>" with the most V3 nodes
    "$1" - <<'PY'
import json, sys
sys.path.insert(0, ".")
from mandohgt import config
root = config.WORK / "semgraph" / "A" / "category" / "V3" / "experiments" / "ge-sc-data" / "source_code"
best = []
for level, subset in (("node", config.node_level_set), ("contract", config.contract_level_set)):
    nodes = {c: json.loads((root / c / subset(c, "A") / "manifest.json").read_text())["graphs"]["cfg_cg"]["nodes"]
             for c in config.CATEGORIES}
    best.append(max(nodes, key=nodes.get))
print(*best)
PY
}

parallel_check() {   # parallel_check <workers>: G6, once per code version and worker count
    local workers="$1"
    if [ "$workers" -gt 1 ] && ! done_with "parallel-$workers"; then
        # G6: the parallel schedule gives sequential training's results on this machine. V0, line
        # level, reentrancy, 4 repeats at 16 files per batch, against G5's own sequential runs.
        rm -rf "data/parallel-check-$workers"
        # shellcheck disable=SC2086
        step "G6: $workers parallel workers give sequential training's results" "${IMAGE[@]}" \
            python -m semgraph check-parallel $L --variants V0 --levels node --categories reentrancy \
            --repeat 4 --batch-files 16 --workers "$workers" --scratch "data/parallel-check-$workers" --device "$DEVICE"
        passed "parallel-$workers"
    fi
}

default_workers() {   # the worker count final chose its batch size with, else 4
    cat "$OUT/fit_workers" 2>/dev/null || echo 4
}

final() {
    need g5 g5
    local workers="${WORKERS:-$(default_workers)}" repeats="${REPEATS:-10}"
    case "$workers" in ''|*[!0-9]*|0) echo "WORKERS must be a positive integer" >&2; exit 2 ;; esac
    case "$repeats" in ''|*[!0-9]*|0) echo "REPEATS must be a positive integer" >&2; exit 2 ;; esac
    parallel_check "$workers"
    local batch="${BATCH:-}"
    if [ -z "$batch" ] && [ -f "$OUT/batch_files" ] && [ "$(cat "$OUT/fit_workers" 2>/dev/null)" = "$workers" ]; then
        batch=$(cat "$OUT/batch_files")
    fi
    if [ -z "$batch" ]; then
        # one batch per graph if V3 on the largest set of each level fits in one worker's share
        # of the GPU memory (mandohgt/schedule.py); else batches of 16 files
        local py node_set contract_set fits=1 before
        before=$(cat "$OUT/batch_files" 2>/dev/null || true)
        py=$(build_python)
        read -r node_set contract_set <<< "$(largest_sets "$py")"
        echo; echo "=== one batch per graph: V3, 2 epochs, on the largest sets ($node_set, $contract_set), in one of $workers workers' memory"
        # shellcheck disable=SC2086
        "${IMAGE[@]}" python -m semgraph train $L --variants V3 --levels node --categories "$node_set" \
            --epochs 2 --repeat 1 --batch-files 0 --workers "$workers" --device "$DEVICE" > "$OUT/fit_node.log" 2>&1 || fits=0
        # shellcheck disable=SC2086
        "${IMAGE[@]}" python -m semgraph train $L --variants V3 --levels contract --categories "$contract_set" \
            --epochs 2 --repeat 1 --batch-files 0 --workers "$workers" --device "$DEVICE" > "$OUT/fit_contract.log" 2>&1 || fits=0
        grep -h "repeat 0" "$OUT/fit_node.log" "$OUT/fit_contract.log" || true
        if [ "$fits" = 1 ]; then batch=0; else batch=16; echo "one batch did not fit (see $OUT/fit_*.log)"; fi
        echo "$batch" > "$OUT/batch_files"
        echo "$workers" > "$OUT/fit_workers"
        echo "chosen: --batch-files $batch for every variant (batched and whole-graph training are equal: G4)"
        if [ -n "$before" ] && [ "$before" != "$batch" ]; then
            echo "note: earlier final runs used --batch-files $before; they are kept but not part of these results"
        fi
    fi
    # shellcheck disable=SC2086
    step "V3 P V0, $repeats repeats, both levels, $workers workers" "${IMAGE[@]}" python -m semgraph train $L \
        --variants V3 P V0 --repeat "$repeats" --batch-files "$batch" --workers "$workers" --device "$DEVICE"
    # shellcheck disable=SC2086
    step "report" "${IMAGE[@]}" python -m semgraph report $L --batch-files "$batch" --variants V0 V3 P \
        --json "$OUT/final_report.json"
    # shellcheck disable=SC2086
    step "V3 vs P (primary)" "${IMAGE[@]}" python -m semgraph compare $L --batch-files "$batch" \
        --baseline P --variants V3 --json "$OUT/final_compare_P.json"
    # shellcheck disable=SC2086
    step "V3 vs V0" "${IMAGE[@]}" python -m semgraph compare $L --batch-files "$batch" \
        --baseline V0 --variants V3 --json "$OUT/final_compare_V0.json"
    passed final
    echo; echo "final: done; results in $OUT"
}

supplement() {
    # Two analyses added after the final runs (docs/history/training_changes_2026-12-02.md, 14):
    # V2, the standard dependence layer, at line level: the plan's central test is V3 vs V2, and
    #   P (V2 plus randomly wired failure edges) cannot stand in for it if random edges hurt.
    #   Paired with final's V3 and P runs by repeat (same splits and seeds), repeats 0..n-1.
    # Contract level with differentiable pooling (V0, V3, P): the released classifier trains
    #   only its last layer, so its contract-level runs cannot show what a trained graph model
    #   gains. This is a secondary analysis; the released classifier stays the baseline.
    need final final
    local workers="${WORKERS:-$(default_workers)}" repeats="${SUPPLEMENT_REPEATS:-6}"
    case "$workers" in ''|*[!0-9]*|0) echo "WORKERS must be a positive integer" >&2; exit 2 ;; esac
    case "$repeats" in ''|*[!0-9]*|0) echo "SUPPLEMENT_REPEATS must be a positive integer" >&2; exit 2 ;; esac
    local batch dbatch=""
    batch=$(cat "$OUT/batch_files")         # final's: V2 must use V3's setting to pair with it
    if [ "$batch" = 0 ] && [ "$workers" != "$(default_workers)" ]; then
        echo "final trains one batch per graph within one of $(default_workers) workers' memory; run supplement with that many (WORKERS=$(default_workers))" >&2
        exit 2
    fi
    parallel_check "$workers"
    if [ -f "$OUT/batch_files_differentiable" ] && [ "$(cat "$OUT/fit_workers_differentiable" 2>/dev/null)" = "$workers" ]; then
        dbatch=$(cat "$OUT/batch_files_differentiable")
    fi
    if [ -z "$dbatch" ]; then
        # backpropagating through the HGT layers needs more memory: one batch per graph if V3 on
        # the largest contract-level set fits in one worker's share, else batches of 16 files
        local py node_set contract_set b
        py=$(build_python)
        read -r node_set contract_set <<< "$(largest_sets "$py")"
        for b in 0 16; do
            echo; echo "=== differentiable pooling, --batch-files $b: V3, 2 epochs, $contract_set, in one of $workers workers' memory"
            # shellcheck disable=SC2086
            if "${IMAGE[@]}" python -m semgraph train $L --variants V3 --levels contract --categories "$contract_set" \
                --pooling differentiable --epochs 2 --repeat 1 --batch-files "$b" --workers "$workers" \
                --device "$DEVICE" > "$OUT/fit_differentiable_$b.log" 2>&1; then
                grep -h "repeat 0" "$OUT/fit_differentiable_$b.log" || true
                dbatch=$b
                break
            fi
            echo "does not fit (see $OUT/fit_differentiable_$b.log)"
        done
        [ -n "$dbatch" ] || { echo "differentiable pooling does not fit in one of $workers workers' memory even in batches of 16 files: run with fewer WORKERS" >&2; exit 1; }
        echo "$dbatch" > "$OUT/batch_files_differentiable"
        echo "$workers" > "$OUT/fit_workers_differentiable"
        echo "chosen for differentiable pooling: --batch-files $dbatch (batched and whole-graph training are equal: G4)"
    fi
    # shellcheck disable=SC2086
    step "V2, line level, $repeats repeats, $workers workers" "${IMAGE[@]}" python -m semgraph train $L \
        --variants V2 --levels node --repeat "$repeats" --batch-files "$batch" --workers "$workers" --device "$DEVICE"
    # shellcheck disable=SC2086
    step "V3 P V0, contract level, differentiable pooling, $repeats repeats, $workers workers" "${IMAGE[@]}" \
        python -m semgraph train $L --variants V3 P V0 --levels contract --pooling differentiable \
        --repeat "$repeats" --batch-files "$dbatch" --workers "$workers" --device "$DEVICE"
    # shellcheck disable=SC2086
    step "report: line level with V2" "${IMAGE[@]}" python -m semgraph report $L --levels node \
        --batch-files "$batch" --variants V2 V3 P V0 --json "$OUT/supplement_report_node.json"
    # shellcheck disable=SC2086
    step "V3 and P vs V2 (line level, repeats 0-$((repeats - 1)))" "${IMAGE[@]}" python -m semgraph compare $L \
        --levels node --batch-files "$batch" --baseline V2 --variants V3 P --repeats "$repeats" \
        --json "$OUT/supplement_compare_V2.json"
    # shellcheck disable=SC2086
    step "report: contract level, differentiable pooling" "${IMAGE[@]}" python -m semgraph report $L \
        --levels contract --pooling differentiable --batch-files "$dbatch" --variants V0 V3 P \
        --json "$OUT/supplement_report_differentiable.json"
    # shellcheck disable=SC2086
    step "V3 vs P (contract level, differentiable pooling)" "${IMAGE[@]}" python -m semgraph compare $L \
        --levels contract --pooling differentiable --batch-files "$dbatch" --baseline P --variants V3 \
        --json "$OUT/supplement_compare_differentiable_P.json"
    # shellcheck disable=SC2086
    step "V3 vs V0 (contract level, differentiable pooling)" "${IMAGE[@]}" python -m semgraph compare $L \
        --levels contract --pooling differentiable --batch-files "$dbatch" --baseline V0 --variants V3 \
        --json "$OUT/supplement_compare_differentiable_V0.json"
    passed supplement
    echo; echo "supplement: done; results in $OUT"
}

publish() {
    local name="${2:-}"
    [ -n "$name" ] || { echo "usage: bash docker/semgraph.sh publish <name> (e.g. accept, g5, final)" >&2; exit 2; }
    local branch tmp
    branch="results/semgraph-$name-5080-$(date +%Y%m%d-%H%M)"
    tmp="data/publish-$name"
    git fetch -q origin semgraph
    git worktree add -B "$branch" "$tmp" origin/semgraph
    mkdir -p "$tmp/$OUT"
    cp "$OUT"/*.log "$OUT"/*.json "$tmp/$OUT"/ 2>/dev/null || true
    (cd data/mandohgt 2>/dev/null && find runs -path '*-fixed-*' \( -name run.json -o -name test_report.json \) \
        -print 2>/dev/null; find splits/A -type f -print 2>/dev/null) | while read -r f; do
        mkdir -p "$tmp/data/mandohgt/$(dirname "$f")"
        cp "data/mandohgt/$f" "$tmp/data/mandohgt/$f"
    done
    (
        cd "$tmp"
        git add -f "$OUT"
        if [ -d data/mandohgt ]; then git add -f data/mandohgt; fi
        git commit -q -m "results: semgraph $name on the RTX 5080 ($(date +%Y-%m-%d))"
        git push -u origin "$branch"
    )
    git worktree remove --force "$tmp"
    echo "pushed $branch"
}

"$STAGE" "$@"
