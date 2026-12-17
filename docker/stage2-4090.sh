#!/usr/bin/env bash
# SemGraph Stage 2 on the AutoDL RTX 4090 runtime (docs/semgraph_stage2_plan.md, section "Runbook").
#
#   bash docker/stage2-4090.sh features        build env: strict parse + feature stores (N1, R, units), both levels
#   bash docker/stage2-4090.sh models          train env: verify/download the pinned encoder and teacher
#                                              (first time: RESOLVE=1, then commit semgraph/stage2/models.lock.json)
#   bash docker/stage2-4090.sh encode          train env: N2 vectors (ISOLATED=1 also encodes the isolated control)
#   bash docker/stage2-4090.sh align           gate G0 between the line and file stores
#   bash docker/stage2-4090.sh pilot           P0-P3 and the no-graph row, DoS and arithmetic, inner thresholds
#   POLICY=orig|bal bash docker/stage2-4090.sh main       A-node, A-file, B, C on seven categories
#   POLICY=orig|bal bash docker/stage2-4090.sh controls   B-noN1, B-Rshuf, C-node, C-nofile, C-filepos, C-isolated
#   POLICY=orig|bal bash docker/stage2-4090.sh readouts   C-mean, C-max (pooling on the same nodes)
#   (main, controls, readouts and teacher also train the inner models for thresholds; INNER=0 skips them)
#   bash docker/stage2-4090.sh teacher-data STEP   teacher data on the file-level work folder, STEP one of
#                                              prepare rules generate ctx targets audit-sample audit-score probes
#                                              (generate: LIMIT=N first requests, NAMES=original for the renaming check;
#                                              TEACHER_CATEGORIES, default arithmetic denial_of_service front_running)
#   POLICY=orig|bal bash docker/stage2-4090.sh teacher    teacher arms (TEACHER_DIAG=1 adds the intersection arms)
#   bash docker/stage2-4090.sh report pilot|main|controls|teacher   (the prespecified contrasts, metrics.CONTRASTS)
#
# Graph work folders are Stage 1's (STAGE2_WORK_LINE, STAGE2_WORK_CONTRACT); results go to STAGE2_OUT.
# CATEGORIES overrides the category list, DEVICE the GPU, BATCH the file batch size.
set -euo pipefail
cd "$(dirname "$0")/.."
source docker/b2r-autodl.sh
line=${STAGE2_WORK_LINE:-data/mandohgt-b2r-stage1-line}
contract=${STAGE2_WORK_CONTRACT:-data/mandohgt-b2r-stage1-contract-4090}
out=${STAGE2_OUT:-runs/stage2}
device=${DEVICE:-cuda:0}
batch=${BATCH:-16}
all="access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls"
read -r -a categories <<< "${CATEGORIES:-$all}"
pilot=(denial_of_service arithmetic)
# the calibrated comparison (an inner model per fold chooses thresholds on training data) runs
# with every arm unless INNER=0 (it doubles the fits; proposal section 8)
inner=(--inner-threshold)
[[ ${INNER:-1} == 0 ]] && inner=()
step=${1:-}
mkdir -p "$out"

need_policy() {
    case ${POLICY:-} in
        orig|bal) ;;
        *) echo "Set POLICY=orig or POLICY=bal: the node-loss weighting of the main arms is fixed before they run." >&2
           exit 2 ;;
    esac
}

need_transformers() {
    gpu python -c 'import transformers' 2>/dev/null || {
        echo "The training environment lacks transformers: $autodl_root/train/bin/python -m pip install" \
             "transformers==4.46.3 tokenizers==0.20.3" >&2
        exit 2
    }
}

train() {
    gpu python -u -m semgraph.stage2 train --work-line "$line" --work-contract "$contract" --out "$out/$1" \
        --device "$device" --batch-files "$batch" "${@:2}"
}

case "$step" in
    features)
        check_autodl
        for w in "$line:node" "$contract:contract"; do
            build_cpu -u -m semgraph.stage2 extract --work "${w%%:*}" --levels "${w##*:}" --categories "${categories[@]}"
            build_cpu -u -m semgraph.stage2 features --work "${w%%:*}" --levels "${w##*:}" --categories "${categories[@]}"
        done ;;
    models)
        need_transformers
        if [[ ${RESOLVE:-0} == 1 ]]; then
            gpu python -u -m semgraph.stage2 models --resolve
        else
            gpu python -u -m semgraph.stage2 models
        fi ;;
    encode)
        need_transformers
        modes=(context)
        [[ ${ISOLATED:-0} == 1 ]] && modes+=(isolated)
        for mode in "${modes[@]}"; do
            gpu python -u -m semgraph.stage2 encode --work "$line" --levels node --mode "$mode" --device "$device" \
                --categories "${categories[@]}"
            gpu python -u -m semgraph.stage2 encode --work "$contract" --levels contract --mode "$mode" \
                --device "$device" --categories "${categories[@]}"
        done ;;
    align)
        gpu python -u -m semgraph.stage2 align --work-line "$line" --work-contract "$contract" \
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
        if [[ $sub == generate ]]; then
            gpu python -c 'import llama_cpp' 2>/dev/null || {
                echo "The training environment lacks llama-cpp-python (CUDA build): CMAKE_ARGS=\"-DGGML_CUDA=on\"" \
                     "$autodl_root/train/bin/python -m pip install llama-cpp-python==0.3.19" >&2
                exit 2
            }
        fi
        [[ $sub == ctx ]] && need_transformers
        gpu python -u -m semgraph.stage2 teacher "$sub" --work "$contract" --device "$device" \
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
        gpu python -u -m semgraph.stage2 report --out "$out/$dir" --arms "${arms[@]}" --contrasts "$which" \
            --categories "${cats[@]}" --write "$out/$dir/report-$which" ;;
    *)
        awk 'NR > 1 && /^#/ {print} /^set -euo/ {exit}' "$0" >&2
        exit 2 ;;
esac
