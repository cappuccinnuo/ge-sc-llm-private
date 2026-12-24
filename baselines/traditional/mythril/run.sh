#!/usr/bin/env bash
# Dataset A on Linux x86-64 or WSL2. Only prepare may fetch anything.
set -euo pipefail
umask 077
usage() {
    cat <<'HELP'
bash baselines/traditional/mythril/run.sh prepare
bash baselines/traditional/mythril/run.sh plan
WORKERS=2 bash baselines/traditional/mythril/run.sh run
An optional second argument selects all (default), strict, mando or mando_typed.
Both tasks use the registered A inputs and file_kfold5 throughout.
HELP
}
fail() { printf 'ERROR %s\n' "$*" >&2; exit 1; }
action=${1:-prepare}
mode=${2:-all}
case "$action" in
    -h|--help) usage; exit 0 ;;
    prepare) [[ "$mode" == all ]] || fail 'Preparation checks all three modes.' ;;
    plan|run) ;;
    *) usage >&2; exit 2 ;;
esac
[[ $# -le 2 ]] || { usage >&2; exit 2; }
case "$mode" in all|strict|mando|mando_typed) ;; *) usage >&2; exit 2 ;; esac
workers=${WORKERS:-1}
[[ "$workers" =~ ^[1-9][0-9]*$ ]] || fail 'WORKERS must be a positive integer.'
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || fail 'Use x86-64 Linux or Ubuntu on WSL2.'
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
adapter=baselines/traditional/mythril
root="$PWD/baselines/.work/mythril-a"
export PATH="$HOME/.local/bin:$PATH"
unset PYTHONPATH PYTHONHOME PYTHONOPTIMIZE PYTHONSAFEPATH VIRTUAL_ENV
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 TMPDIR=/tmp
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export MANDOHGT_WORK="$root/tools"
mkdir -p "$root/logs" "$root/results"
exec 9>"$root/lock"
flock -n 9 || fail "An A job is already running in $root"
stamp=$(date +%Y%m%d-%H%M%S)-$$
log="$root/logs/A-$action-$mode-$stamp.log"
echo "Log $log"
exec > >(tee -a "$log" 9>&-) 2>&1
echo "MYTHRIL_A action=$action revision=$(git rev-parse HEAD) mode=$mode"

# A dedicated sparse clone starts with this directory alone. Keep any paths
# already selected by the user. Full checkouts need no changes.
if [[ "$action" == prepare && $(git config --bool core.sparseCheckout || true) == true ]]; then
    if [[ $(git config --bool core.sparseCheckoutCone || true) == true ]]; then
        [[ -f baselines/datasets/verify_a.py && -f mandohgt/config.py && -f hcg/compiled/check.py ]] ||
            fail 'This sparse checkout uses cone mode. Use the dedicated A clone in the README.'
    else
        selected=$(git sparse-checkout list)
        missing=$(awk 'NR == FNR {seen[$0]=1; next} !seen[$0]' <(printf '%s\n' "$selected") "$adapter/A.paths")
        if [[ -n "$missing" ]]; then
            git -c http.version=HTTP/1.1 sparse-checkout add --stdin <<<"$missing"
        fi
    fi
fi
host="$PWD/baselines/.venv-mythril/bin/python"
old="$HOME/mythril-only-0.24.8"
if [[ -z ${MYTHRIL_NATIVE_PYTHON:-} && ${MYTHRIL_REUSE_NATIVE:-1} == 1 &&
      ! -x baselines/.venv-mythril-native/bin/python && -x "$old/.venv/bin/python" ]]; then
    export MYTHRIL_NATIVE_PYTHON="$old/.venv/bin/python"
fi
if [[ "$action" == prepare ]]; then
    for cmd in git python3 gcc make; do
        command -v "$cmd" >/dev/null || fail 'Install git, python3-venv, ca-certificates and build-essential.'
    done
    if ! command -v uv >/dev/null && [[ -x "$old/bootstrap/bin/uv" ]]; then
        export PATH="$old/bootstrap/bin:$PATH"
    fi
    python3 -B -m baselines.traditional.mythril.compilers_a
    bash baselines/envs/tool-mythril/setup.sh --local-compilers
fi
[[ -x "$host" ]] || fail "Run bash $adapter/run.sh prepare first."
"$host" -B -m baselines.datasets.verify_a
args=(--dataset A --task both --protocol file_kfold5 --work "$root/results" --workers "$workers" --timeout 300)
if [[ "$mode" == all ]]; then args+=(--all-modes); else args+=(--mode "$mode"); fi
case "$action" in
    prepare) args+=(--prepare-only) ;;
    plan) args+=(--plan) ;;
    run) args+=(--summary "$root/results/A-$mode-$stamp.csv") ;;
esac
"$host" -B -u -m baselines.traditional.mythril "${args[@]}"
if [[ "$action" == prepare ]]; then
    echo 'MYTHRIL_A_READY modes=3 tasks=2 categories=7 folds=5'
fi
