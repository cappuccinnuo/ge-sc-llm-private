#!/usr/bin/env bash
# MANDO-HGT + semgraph on the RTX 5080: graphs built on the host (Slither 0.8.0, Python 3.8),
# training in the image (docker/run.sh). Run on the host, from the semgraph worktree:
#
#   bash docker/semgraph.sh accept     # G1-G4: image check, graph build, G2 graphs, G3 model, G4 batching
#   G5_MARGIN=<points> bash docker/semgraph.sh g5   # V0 on the 5080 equal to the 3050's results (its results branch)
#   bash docker/semgraph.sh final      # G6, then V0 V3 P x REPEATS (10) on WORKERS (4), reports, tests
#   bash docker/semgraph.sh supplement [line|contract]  # V2 (line level); contract level with trained HGT layers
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
#   LINE_REPEATS  supplement line: V2 repeats per category (default 10)
#   CONTRACT_REPEATS  supplement contract: repeats per category (default 6)
#   CONTRACT_WORKERS, CONTRACT_BATCH  supplement contract: candidate workers (default 2) and a fixed
#                 batch setting (default: measured, see contract_configuration)
#   REPEATS       repeats per category in final (default 10). Raising it later and rerunning
#                 final keeps the repeats already trained and adds the rest
#   BATCH         --batch-files for final (default: 0, one batch per graph, if a 2-epoch run on the
#                 largest set of each level fits in GPU memory; else 16)
#   DEVICE        training device (default cuda:0); CONTAINER: how to run a command in the image
#                 (default docker/run.sh)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
STAGE="${1:-}"
case "$STAGE" in accept|g5|final|supplement|publish) ;; *) sed -n '2,10p' "$0"; exit 2 ;; esac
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
    # Analyses added after the final runs (docs/history/training_changes_2026-12-02.md, 14-15).
    #   bash docker/semgraph.sh supplement [line|contract]   (default: both, line first)
    # line:     V2, the standard dependence layer, at line level: the plan's central test is V3
    #           vs V2. final's batch setting and worker count; paired with final's V3 and P runs
    #           by repeat (compare --repeats LINE_REPEATS).
    # contract: V0, V3 and P at contract level with differentiable pooling, so that the HGT
    #           layers train (the released classifier trains only its last layer). Secondary
    #           analysis; the released classifier stays the baseline. Workers and batch setting
    #           come from a measured configuration test (contract_configuration).
    # Training skips every repeat already present, so rerunning recomputes only reports.
    need final final
    local part="${2:-all}"
    case "$part" in all|line|contract) ;; *) echo "supplement [line|contract]" >&2; exit 2 ;; esac
    if [ "$part" != contract ]; then supplement_line; fi
    if [ "$part" != line ]; then supplement_contract; fi
    echo; echo "supplement ($part): done; results in $OUT"
}

positive() {      # positive <name> <value>
    case "$2" in ''|*[!0-9]*|0) echo "$1 must be a positive integer" >&2; exit 2 ;; esac
}

supplement_line() {
    local workers="${WORKERS:-$(default_workers)}" repeats="${LINE_REPEATS:-10}" batch
    positive WORKERS "$workers"; positive LINE_REPEATS "$repeats"
    batch=$(cat "$OUT/batch_files")         # final's: V2 must use V3's setting to pair with it
    if [ "$batch" = 0 ] && [ "$workers" != "$(default_workers)" ]; then
        echo "final trains one batch per graph within one of $(default_workers) workers' memory; run with WORKERS=$(default_workers)" >&2
        exit 2
    fi
    parallel_check "$workers"
    # shellcheck disable=SC2086
    step "V2, line level, $repeats repeats, $workers workers" "${IMAGE[@]}" python -m semgraph train $L \
        --variants V2 --levels node --repeat "$repeats" --batch-files "$batch" --workers "$workers" --device "$DEVICE"
    # shellcheck disable=SC2086
    step "report: line level with V2" "${IMAGE[@]}" python -m semgraph report $L --levels node \
        --batch-files "$batch" --variants V2 V3 P V0 --json "$OUT/supplement_report_node.json"
    # shellcheck disable=SC2086
    step "V3 and P vs V2 (line level, repeats 0-$((repeats - 1)))" "${IMAGE[@]}" python -m semgraph compare $L \
        --levels node --batch-files "$batch" --baseline V2 --variants V3 P --repeats "$repeats" \
        --json "$OUT/supplement_compare_V2.json"
    passed supplement-line
}

contract_configuration() {
    # Prints "<workers> <batch-files>" for differentiable pooling at contract level: of the
    # candidates, the one that fits and trains the most runs per hour. Each candidate is
    # measured once: <workers> copies of V3 on the largest contract-level set, trained at the
    # same time for 2 epochs in a scratch work folder (data/stress), with the GPU's memory
    # sampled every second. The record (runs/semgraph-5080/fit/) is keyed by everything the
    # outcome depends on: level, pooling, set, workers, batch setting, each worker's memory
    # share and the code version; a record is reused only on an exact match.
    local candidates py node_set contract_set share code best="" best_rate=0 c w b key rec
    if [ -n "${CONTRACT_BATCH:-}" ]; then
        candidates="${CONTRACT_WORKERS:-2}:$CONTRACT_BATCH"
    else
        candidates="${CONTRACT_WORKERS:-2}:0 3:16"     # whole graphs on fewer workers, or batches on more
    fi
    py=$(build_python)
    read -r node_set contract_set <<< "$(largest_sets "$py")"
    share=$("${IMAGE[@]}" python -c "from mandohgt import schedule; print(schedule.MEMORY_SHARE)" | tail -1)
    code=$(git log -1 --format=%h -- "${CODE[@]}")
    [ -n "$contract_set" ] && [ -n "$share" ] && [ -n "$code" ] || { echo "configuration: could not read the largest set, memory share or code version" >&2; exit 1; }
    mkdir -p "$OUT/fit"
    for c in $candidates; do
        w=${c%%:*}; b=${c##*:}
        positive CONTRACT_WORKERS "$w"
        key="contract-differentiable-V3-$contract_set-w$w-b$b-share$share-$code"
        rec="$OUT/fit/$key.txt"
        if [ ! -f "$rec" ]; then
            stress_test "$w" "$b" "$contract_set" "$OUT/fit/$key" > "$rec.tmp" && mv "$rec.tmp" "$rec"
        fi
        echo "configuration $key: $(tr '\n' ' ' < "$rec")" >&2
        if grep -q "^status=fit" "$rec"; then
            local rate; rate=$(sed -n 's/^runs_per_hour=//p' "$rec")
            if awk -v a="$rate" -v b="$best_rate" 'BEGIN { exit !(a > b) }'; then best="$w $b"; best_rate=$rate; fi
        fi
    done
    [ -n "$best" ] || { echo "no candidate configuration fits ($candidates); see $OUT/fit/" >&2; exit 1; }
    echo "$best"
}

stress_test() {   # stress_test <workers> <batch-files> <set> <log prefix>: prints the record
    local w="$1" b="$2" set="$3" prefix="$4" sampler status=fit times
    rm -rf data/stress
    mkdir -p data/stress
    for d in graphs semgraph upstream solc splits; do ln -sfn "../mandohgt/$d" "data/stress/$d"; done
    nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits -l 1 > "$prefix.gpu.csv" &
    sampler=$!
    # shellcheck disable=SC2086
    "${IMAGE[@]}" python -m semgraph train $L --variants V3 --levels contract --categories "$set" \
        --pooling differentiable --epochs 2 --repeat "$w" --batch-files "$b" --workers "$w" \
        --device "$DEVICE" --work data/stress > "$prefix.log" 2>&1 || status=no-fit
    kill "$sampler" 2>/dev/null || true
    wait "$sampler" 2>/dev/null || true
    rm -rf data/stress
    times=$(sed -n 's/.*(\([0-9][0-9]*\)s train).*/\1/p' "$prefix.log")
    [ "$status" = fit ] && [ "$(echo "$times" | grep -c .)" = "$w" ] || status=no-fit
    echo "status=$status"
    echo "workers=$w"
    echo "batch_files=$b"
    echo "peak_gpu_memory_mib=$(cut -d, -f1 "$prefix.gpu.csv" | sort -n | tail -1)"
    echo "mean_gpu_utilization=$(awk -F, '{ s += $2; n++ } END { if (n) printf "%.0f", s / n }' "$prefix.gpu.csv")"
    if [ "$status" = fit ]; then
        # 2 epochs, all workers at once: runs per hour at 50 epochs = workers * 3600 / (seconds * 25)
        echo "seconds_per_2_epochs=$(echo "$times" | awk '{ s += $1 } END { printf "%.0f", s / NR }')"
        echo "runs_per_hour=$(echo "$times" | awk -v w="$w" '{ s += $1 } END { printf "%.1f", w * 3600 / (s / NR * 25) }')"
    fi
}

supplement_contract() {
    local repeats="${CONTRACT_REPEATS:-6}" conf w b
    positive CONTRACT_REPEATS "$repeats"
    echo; echo "=== contract level, differentiable pooling: configuration (largest set, measured)"
    conf=$(contract_configuration)          # an assignment, so that a failure stops the stage
    read -r w b <<< "$conf"
    echo "chosen: $w workers, --batch-files $b (batched and whole-graph training are equal: G4)"
    other_batch_results "$b"
    parallel_check "$w"
    # shellcheck disable=SC2086
    step "V3 P V0, contract level, differentiable pooling, $repeats repeats, $w workers" "${IMAGE[@]}" \
        python -m semgraph train $L --variants V3 P V0 --levels contract --pooling differentiable \
        --repeat "$repeats" --batch-files "$b" --workers "$w" --device "$DEVICE"
    # shellcheck disable=SC2086
    step "report: contract level, differentiable pooling" "${IMAGE[@]}" python -m semgraph report $L \
        --levels contract --pooling differentiable --batch-files "$b" --variants V0 V3 P \
        --json "$OUT/supplement_report_differentiable.json"
    # shellcheck disable=SC2086
    step "V3 vs P (contract level, differentiable pooling)" "${IMAGE[@]}" python -m semgraph compare $L \
        --levels contract --pooling differentiable --batch-files "$b" --baseline P --variants V3 \
        --repeats "$repeats" --json "$OUT/supplement_compare_differentiable_P.json"
    # shellcheck disable=SC2086
    step "V3 vs V0 (contract level, differentiable pooling)" "${IMAGE[@]}" python -m semgraph compare $L \
        --levels contract --pooling differentiable --batch-files "$b" --baseline V0 --variants V3 \
        --repeats "$repeats" --json "$OUT/supplement_compare_differentiable_V0.json"
    passed supplement-contract
}

other_batch_results() {   # say which 50-epoch differentiable results another batch setting holds
    python3 - "$1" <<'PY'
import json, sys
from pathlib import Path
chosen, found = int(sys.argv[1]), []
for run in sorted(Path("data/mandohgt/runs").glob("contract-*differentiable*")):
    cfg = json.loads((run / "run.json").read_text()).get("config", {}) if (run / "run.json").exists() else {}
    if cfg.get("epochs") != 50 or (cfg.get("batch_files") or 0) == chosen:
        continue
    n = sum(len(json.loads(p.read_text())) for p in run.rglob("test_report.json"))
    if n:
        found.append(f"{run.name} (--batch-files {cfg.get('batch_files') or 0}): {n} results")
for line in found:
    print("note: kept but not part of these results:", line)
PY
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
