#!/usr/bin/env bash
# Each adapter has a thin run.sh entry point. Only prepare can expand a checkout.
set -euo pipefail
umask 077
fail() { printf 'ERROR %s\n' "$*" >&2; exit 1; }
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
tool=${1:-}
case "$tool" in slither|smartcheck|mythril|securify) shift ;; *) fail 'Choose slither, smartcheck, mythril or securify.' ;; esac
action=${1:-prepare}
mode=${2:-all}
ds=${DATASET:-A}
adapter=baselines/traditional/$tool
shared=baselines/traditional/shared
case "$action" in
    -h|--help)
        echo "DATASET=A bash $adapter/run.sh prepare"
        echo "DATASET=A bash $adapter/run.sh {plan|run} [all|strict|mando|mando_typed]"
        echo "Datasets: A (default), B, B2R. Both tasks, file_kfold5."
        if [[ $tool == securify ]]; then
            echo "bash $adapter/run.sh replay [--verify | --mirror DIRECTORY]"
        fi
        exit 0 ;;
    prepare|plan|run) ;;
    *) fail "See bash $adapter/run.sh --help" ;;
esac
case "$ds" in A|B|B2R) ;; *) fail 'DATASET must be A, B or B2R.' ;; esac
case "$mode" in all|strict|mando|mando_typed) ;; *) fail 'Unknown mode.' ;; esac
[[ $# -le 2 && ( "$action" != prepare || "$mode" == all ) ]] || fail 'Use prepare without a mode.'
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || fail 'Use Linux x86-64 or Ubuntu on WSL2.'
workers=${WORKERS:-1}
[[ "$workers" =~ ^[1-9][0-9]*$ ]] || fail 'WORKERS must be a positive integer.'
if [[ "$tool" == slither && "$workers" != 1 ]]; then fail 'The Slither runner is serial. Use WORKERS=1.'; fi
export PATH="$HOME/.local/bin:$PATH"
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE PYTHONSAFEPATH VIRTUAL_ENV
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 TMPDIR=/tmp
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
root="$PWD/baselines/.work/$tool-${ds,,}"
export MANDOHGT_WORK="$root/tools"
mkdir -p "$root/logs" "$root/results"
exec 8>"$PWD/baselines/.work/$tool.launch.lock"
flock -n 8 || fail "This checkout is already running $tool."
exec 9>"$root/lock"
flock -n 9 || fail "A job is already running in $root."
stamp=$(date +%Y%m%d-%H%M%S)-$$
log="$root/logs/$ds-$action-$mode-$stamp.log"
echo "Log $log"
exec > >(tee -a "$log" 8>&- 9>&-) 2>&1
echo "${tool^^}_$ds action=$action revision=$(git rev-parse HEAD) mode=$mode"

# Keep existing paths. Never prune a user's selection or change a full clone.
if [[ $action == prepare && $(git config --bool core.sparseCheckout || true) == true ]]; then
    if [[ $(git config --bool core.sparseCheckoutCone || true) == true ]]; then
        [[ -f baselines/envs/tool-cfg/host.sh && -f "$adapter/runner.py" && -f hcg/compiled/check.py ]] ||
            fail 'Use a non-cone checkout as documented in the adapter README.'
    else
        if [[ $ds == A ]]; then
            paths=$(cat "$adapter/A.paths")
        else
            paths=$(cat "$shared/compiled.paths" "$shared/$ds.paths"
                    printf '/%s/\n/baselines/envs/tool-%s/\n' "$adapter" "$tool")
        fi
        selected=$(git sparse-checkout list)
        missing=$(awk 'NR == FNR {seen[$0]=1; next} !seen[$0]++' <(printf '%s\n' "$selected") - <<<"$paths")
        if [[ -n "$missing" ]]; then
            echo "Fetching the $tool and $ds paths in one Git selection"
            git -c http.version=HTTP/1.1 sparse-checkout add --stdin <<<"$missing"
        fi
    fi
fi
host="$PWD/baselines/.venv-$tool/bin/python"
if [[ $tool == mythril ]]; then
    old="$HOME/mythril-only-0.24.8"
    if [[ -z ${MYTHRIL_NATIVE_PYTHON:-} && ${MYTHRIL_REUSE_NATIVE:-1} == 1 &&
          ! -x baselines/.venv-mythril-native/bin/python && -x "$old/.venv/bin/python" ]]; then
        export MYTHRIL_NATIVE_PYTHON="$old/.venv/bin/python"
    fi
    if [[ -z ${SOLC_DIR:-} && -d "$old/solc" ]]; then export SOLC_DIR="$old/solc"; fi
    if ! command -v uv >/dev/null && [[ -x "$old/bootstrap/bin/uv" ]]; then
        export PATH="$old/bootstrap/bin:$PATH"
    fi
fi
args=(--dataset "$ds" --task both --protocol file_kfold5 --work "$root/results")
if [[ -n ${DATA_ROOT:-} ]]; then args+=(--data-root "$DATA_ROOT"); fi
if [[ $tool != slither ]]; then args+=(--workers "$workers"); fi
if [[ $tool == mythril ]]; then args+=(--timeout 300); fi
if [[ $action == prepare ]]; then
    for cmd in git python3 gcc make; do
        command -v "$cmd" >/dev/null || fail 'Install git, python3-venv, ca-certificates and build-essential.'
    done
    setup="baselines/envs/tool-$tool/setup.sh"
    if [[ $tool == mythril ]]; then
        python3 -B -m baselines.traditional.mythril.compilers_a --dataset "$ds"
        bash "$setup" --local-compilers
    else
        bash "$setup"
        python3 -B -m baselines.traditional.shared.solc_batch --dataset "$ds"
    fi
    args+=(--prepare-only)
    if [[ $ds != A && -z ${DATA_ROOT:-} ]]; then args+=(--fetch); fi
elif [[ $action == plan ]]; then
    args+=(--plan)
fi
[[ -x "$host" ]] || fail "Run bash $adapter/run.sh prepare first."
if [[ $ds == A ]]; then "$host" -B -m baselines.datasets.verify_a; fi
cli=("$host" -B -u -m "baselines.traditional.$tool")
if [[ $tool == mythril ]]; then
    if [[ $mode == all ]]; then args+=(--all-modes); else args+=(--mode "$mode"); fi
    if [[ $action == run ]]; then args+=(--summary "$root/results/$ds-$mode-$stamp.csv"); fi
    "${cli[@]}" "${args[@]}"
elif [[ $action == prepare ]]; then
    # The untyped mode covers all seven subsets and the full CFG population.
    "${cli[@]}" "${args[@]}" --mode mando
else
    modes=("$mode")
    if [[ $mode == all ]]; then modes=(strict mando mando_typed); fi
    failed=()
    for selected in "${modes[@]}"; do
        echo "${tool^^} $action $selected"
        "${cli[@]}" "${args[@]}" --mode "$selected" || failed+=("$selected")
    done
    if ((${#failed[@]})); then fail "Inspect $log for incomplete or failed modes: ${failed[*]}"; fi
fi
if [[ $action == prepare ]]; then
    echo "${tool^^}_${ds}_READY modes=3 tasks=2 categories=7 folds=5"
fi
