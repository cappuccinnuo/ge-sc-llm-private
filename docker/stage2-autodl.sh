#!/usr/bin/env bash
# SemGraph Stage 2 on AutoDL (docs/semgraph_stage2_plan.md, section "Runbook").
#
#   bash docker/stage2-autodl.sh extract         CPU only: cache strict parses, one worker by default
#   bash docker/stage2-autodl.sh stores          CPU only: build stores from completed extractions
#   bash docker/stage2-autodl.sh features        build env: strict parse + feature stores (N1, R, units), both levels
#   bash docker/stage2-autodl.sh models          train env: verify/download the pinned encoder and teacher
#                                              (first time: RESOLVE=1, then commit semgraph/stage2/models.lock.json)
#   bash docker/stage2-autodl.sh encode          train env: N2 vectors (ISOLATED=1 also encodes the isolated control)
#   bash docker/stage2-autodl.sh align           gate G0 between the line and file stores
#   bash docker/stage2-autodl.sh pilot           P0-P3 and the no-graph row, DoS and arithmetic, inner thresholds
#   POLICY=orig|bal bash docker/stage2-autodl.sh main       A-node, A-file, B, C on seven categories
#   POLICY=orig|bal bash docker/stage2-autodl.sh controls   B-noN1, B-Rshuf, C-node, C-nofile, C-filepos, C-isolated
#   POLICY=orig|bal bash docker/stage2-autodl.sh readouts   C-mean, C-max (pooling on the same nodes)
#   (main, controls, readouts and teacher also train the inner models for thresholds; INNER=0 skips them)
#   bash docker/stage2-autodl.sh teacher-data STEP   teacher data on the file-level work folder, STEP one of
#                                              prepare rules generate ctx targets audit-sample audit-score probes
#                                              (generate: LIMIT=N first requests, NAMES=original for the renaming check;
#                                              TEACHER_CATEGORIES, default arithmetic denial_of_service front_running)
#   POLICY=orig|bal bash docker/stage2-autodl.sh teacher    teacher arms (TEACHER_DIAG=1 adds the intersection arms)
#   bash docker/stage2-autodl.sh report pilot|main|controls|teacher   (the prespecified contrasts, metrics.CONTRASTS)
#
#   bash docker/stage2-autodl.sh check-build     optional CPU dependency diagnostic
#   bash docker/stage2-autodl.sh check-gpu       optional FP32 and DGL diagnostic
#
# Graph work folders are Stage 1's (STAGE2_WORK_LINE, STAGE2_WORK_CONTRACT); results go to STAGE2_OUT.
# DEVICE=auto selects a visible GPU. DEVICE=cuda:N pins a logical index. DEVICE=cpu is explicit.
# BATCH controls training file count. STAGE2_BUILD_JOBS controls extraction workers.
# STAGE2_TRAIN_PREFIX selects a training environment. Otherwise use B2R_HOME/train or active Python.
set -euo pipefail
cd "$(dirname "$0")/.."
# The original data directory may keep its old name on any GPU.
if [[ -z ${B2R_HOME:-} ]]; then
    if [[ -d ../build/bin || -d ../semgraph-stage1/data ]]; then
        B2R_HOME="$(cd .. && pwd -P)"
    elif [[ ! -d /root/autodl-tmp/b2r4090 ]]; then
        B2R_HOME=$PWD
    fi
fi
source docker/b2r-autodl.sh
autodl_train=${STAGE2_TRAIN_PREFIX:-$autodl_train}
# Resolve both levels from one root. Explicit settings always win.
line=${STAGE2_WORK_LINE:-data/mandohgt-b2r-stage1-line}
contract=${STAGE2_WORK_CONTRACT:-data/mandohgt-b2r-stage1-contract-4090}
if [[ -z ${STAGE2_WORK_LINE:-} && -z ${STAGE2_WORK_CONTRACT:-} ]]; then
    for base in data "$autodl_root/semgraph-stage1/data"; do
        [[ -d $base/mandohgt-b2r-stage1-line ]] || continue
        for suffix in -4090 ""; do
            [[ -d $base/mandohgt-b2r-stage1-contract$suffix ]] || continue
            line="$base/mandohgt-b2r-stage1-line"
            contract="$base/mandohgt-b2r-stage1-contract$suffix"
            break 2
        done
    done
fi
out=${STAGE2_OUT:-runs/stage2}
device=${DEVICE:-auto}
batch=${BATCH:-16}
all="access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls"
read -r -a categories <<< "${CATEGORIES:-$all}"
pilot=(denial_of_service arithmetic)
# the calibrated comparison (an inner model per fold chooses thresholds on training data) runs
# with every arm unless INNER=0 (it doubles the fits; proposal section 8)
inner=(--inner-threshold)
[[ ${INNER:-1} == 0 ]] && inner=()
step=${1:-}

need_policy() {
    case ${POLICY:-} in
        orig|bal) ;;
        *) echo "Set POLICY=orig or POLICY=bal: the node-loss weighting of the main arms is fixed before they run." >&2
           exit 2 ;;
    esac
}

# The receiver may have only the CPU build prefix and a ready-to-use image Python.
runtime() {
    if [[ -x $autodl_train/bin/python ]]; then
        gpu python -u -m semgraph.stage2 "$@"
    elif [[ -n ${STAGE2_TRAIN_PREFIX:-} ]]; then
        echo "No interpreter at $autodl_train/bin/python" >&2
        return 2
    else
        NVIDIA_TF32_OVERRIDE=0 TORCH_ALLOW_TF32_CUBLAS_OVERRIDE=0 python -u -m semgraph.stage2 "$@"
    fi
}

build_level() {
    local work=$1 level=$2
    if [[ $step != stores ]]; then
        build_cpu -u -m semgraph.stage2 extract --work "$work" --levels "$level" \
            --processes "$jobs" --categories "${categories[@]}"
    fi
    if [[ $step != extract ]]; then
        build_cpu -u -m semgraph.stage2 features --work "$work" --levels "$level" --categories "${categories[@]}"
    fi
}

train() {
    mkdir -p "$out"
    runtime train --work-line "$line" --work-contract "$contract" --out "$out/$1" \
        --device "$device" --batch-files "$batch" "${@:2}"
}

case "$step" in
    check-build) check_autodl_build ;;
    check-gpu) runtime device --device "$device" ;;
    extract|stores|features)
        jobs=${STAGE2_BUILD_JOBS:-1}
        [[ $jobs =~ ^[1-9][0-9]*$ ]] || { echo "STAGE2_BUILD_JOBS must be a positive integer" >&2; exit 2; }
        [[ -x $autodl_root/build/bin/python ]] || { echo "Missing CPU environment under $autodl_root/build" >&2; exit 2; }
        export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
        build_level "$line" node
        build_level "$contract" contract
        echo "Stage 2 $step completed for node and contract" ;;
    models)
        if [[ ${RESOLVE:-0} == 1 ]]; then
            runtime models --resolve
        else
            runtime models
        fi ;;
    encode)
        modes=(context)
        [[ ${ISOLATED:-0} == 1 ]] && modes+=(isolated)
        for mode in "${modes[@]}"; do
            runtime encode --work "$line" --levels node --mode "$mode" --device "$device" \
                --categories "${categories[@]}"
            runtime encode --work "$contract" --levels contract --mode "$mode" \
                --device "$device" --categories "${categories[@]}"
        done ;;
    align)
        mkdir -p "$out"
        runtime align --work-line "$line" --work-contract "$contract" \
            --out "$out/align.json" --categories "${categories[@]}" ;;
    pilot)
        train pilot --arms P0 P1 P2 P3 P1-local --categories "${pilot[@]}" --inner-threshold ;;
    main)
        need_policy
        train "main-$POLICY" --arms A-node A-file B C --categories "${categories[@]}" --policy "$POLICY" "${inner[@]}" ;;
    controls)
        need_policy
        train "main-$POLICY" --arms B-noN1 B-Rshuf C-node C-nofile C-filepos C-isolated --categories "${categories[@]}" \
            --policy "$POLICY" "${inner[@]}" ;;
    readouts)
        need_policy
        train "main-$POLICY" --arms C-mean C-max --categories "${categories[@]}" --policy "$POLICY" "${inner[@]}" ;;
    teacher-data)
        sub=${2:?teacher-data prepare|rules|generate|ctx|targets|audit-sample|audit-score|probes}
        read -r -a tcats <<< "${TEACHER_CATEGORIES:-arithmetic denial_of_service front_running}"
        extra=()
        [[ -n ${LIMIT:-} ]] && extra+=(--limit "$LIMIT")
        [[ -n ${NAMES:-} ]] && extra+=(--names "$NAMES")
        runtime teacher "$sub" --work "$contract" --device "$device" \
            --categories "${tcats[@]}" "${extra[@]}" ;;
    teacher)
        need_policy
        arms=(E-LLM E-shuf E-ctx E-rule E-cov E-cov-shuf)
        [[ ${TEACHER_DIAG:-0} == 1 ]] && arms+=(E-rule-x E-LLM-x)
        train "main-$POLICY" --arms "${arms[@]}" --categories "${categories[@]}" --policy "$POLICY" "${inner[@]}" ;;
    report)
        which=${2:?report pilot|main|controls|teacher}
        case "$which" in
            pilot) dir=pilot; arms=(P0 P1 P2 P3 P1-local); cats=("${pilot[@]}") ;;
            main) need_policy; dir=main-$POLICY; arms=(A-node A-file B C); cats=("${categories[@]}") ;;
            controls) need_policy; dir=main-$POLICY
                      arms=(C B B-noN1 B-Rshuf C-node C-nofile C-filepos C-isolated C-mean C-max)
                      cats=("${categories[@]}") ;;
            teacher) need_policy; dir=main-$POLICY
                     arms=(A-node A-file C E-LLM E-shuf E-ctx E-rule E-cov E-cov-shuf E-rule-x E-LLM-x)
                     cats=("${categories[@]}") ;;
            *) echo "report pilot|main|controls|teacher" >&2; exit 2 ;;
        esac
        # contrasts whose arms have not run are listed as skipped
        runtime report --out "$out/$dir" --arms "${arms[@]}" --contrasts "$which" \
            --categories "${cats[@]}" --write "$out/$dir/report-$which" ;;
    *)
        awk 'NR > 1 && /^#/ {print} /^set -euo/ {exit}' "$0" >&2
        exit 2 ;;
esac
