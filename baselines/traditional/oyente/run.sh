#!/usr/bin/env bash
# Score evidence from a registered benchmark. No native detector dependencies.
set -euo pipefail
umask 077
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
action=${1:-prepare}
mode=${2:-all}
ds=${DATASET:-A}
here=baselines/traditional/oyente
fail() { echo "$*" >&2; exit 1; }
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE PYTHONSAFEPATH VIRTUAL_ENV
export PYTHONNOUSERSITE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case "$action" in
    replay) shift; exec python3 -B -S -m baselines.traditional.oyente.mando2022 "$@" ;;
    prepare|plan|run|check) ;;
    -h|--help)
        echo "bash $here/run.sh {prepare|check|replay}"
        echo "bash $here/run.sh {plan|run} [all|strict|mando|mando_typed]"
        echo "A defaults to archived evidence. Set OBSERVATIONS for saved A, B or B2R results."
        exit 0 ;;
    *) fail "Use prepare, plan, run, check or replay." ;;
esac
case "$ds" in A|B|B2R) ;; *) fail "Choose A, B or B2R." ;; esac
case "$mode" in all|strict|mando|mando_typed) ;; *) fail "Unknown mode." ;; esac
[[ $# -le 2 ]] || fail "Unexpected argument."
mkdir -p baselines/.work
exec 8>baselines/.work/oyente.lock
flock -n 8 || fail "Another Oyente evaluation uses this checkout."
if [[ "$action" == prepare ]]; then
    if [[ $(git config --bool core.sparseCheckout || true) == true &&
          $(git config --bool core.sparseCheckoutCone || true) == false ]]; then
        paths=("$here/A.paths")
        if [[ "$ds" != A ]]; then paths+=("$here/compiled.paths"); fi
        selected=$(git sparse-checkout list)
        missing=$(awk 'NR == FNR {seen[$0]=1; next} !seen[$0]++' <(printf '%s\n' "$selected") "${paths[@]}")
        if [[ -n "$missing" ]]; then git sparse-checkout add --stdin <<<"$missing"; fi
    fi
    bash baselines/envs/tool-oyente/setup.sh
fi
host=${OYENTE_PYTHON:-baselines/.venv-oyente/bin/python}
[[ -x "$host" ]] || fail "Run bash $here/run.sh prepare first."
if [[ "$action" == check ]]; then
    exec "$host" -B -m unittest -v baselines.tests.test_oyente baselines.tests.test_oyente_replay
fi
args=(--dataset "$ds" --mode "$mode" --task both)
if [[ -n ${OBSERVATIONS:-} ]]; then args+=(--observations "$OBSERVATIONS"); fi
if [[ "$action" == plan || ( "$action" == prepare && "$ds" != A && -z ${OBSERVATIONS:-} ) ]]; then
    args+=(--plan)
elif [[ "$action" == prepare ]]; then
    args+=(--prepare-only)
fi
echo "OYENTE_OFFLINE dataset=$ds action=$action revision=$(git rev-parse HEAD 2>/dev/null || echo source-copy)"
exec "$host" -B -m baselines.traditional.oyente "${args[@]}"
