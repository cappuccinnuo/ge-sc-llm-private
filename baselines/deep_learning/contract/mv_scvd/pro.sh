#!/usr/bin/env bash
# Run in a committed checkout or as a standalone launcher pinned to a Git revision.
set -euo pipefail
umask 077
method=baselines/deep_learning/contract/mv_scvd
url=https://github.com/cappuccinnuo/ge-sc-llm-private.git
home="$(realpath -m "${MV_SCVD_HOME:-/root/autodl-tmp/mv-scvd-only}")"
self="$(realpath "$0")"
action="${1:-start}"
rev="${2:-}"
fail() { printf 'MV_SCVD_ERROR %s\n' "$*" >&2; exit 2; }
retry_git() {
    local delay
    for delay in 3 9; do
        git "$@" && return 0
        printf 'Retrying Git in %s seconds.\n' "$delay" >&2
        sleep "$delay"
    done
    git "$@"
}
[[ $# -le 2 && ( -z "$rev" || "$rev" =~ ^[0-9a-f]{40}$ ) ]] || fail 'Expected an action and optional 40-digit commit.'
[[ "$home" != / ]] || fail 'Use a dedicated MV_SCVD_HOME.'
previous=("$(realpath -m "${SS_GLAN_PREVIOUS:-/root/autodl-tmp/ss-glan-only/work}")"
          "$(realpath -m "${MANDO_PREVIOUS:-/root/autodl-tmp/mando-only/work}")")
for old in "${previous[@]}"; do
    [[ "$home" != "$old" && "$(realpath -m "$home/work")" != "$old" ]] ||
        fail 'Select an MV_SCVD_HOME separate from the previous baseline work roots.'
done
log="$home/train.log"
case "$action" in
    status)
        if [[ ! -e "$home/lock" ]] || flock -n "$home/lock" true; then echo "Launcher idle"; else echo "Launcher active"; fi
        if [[ -e "$log" ]]; then tail -n 25 "$log"; fi
        exit 0 ;;
    start|probe|run)
        mkdir -p "$home"
        exec 9>>"$home/lock"
        flock -n 9 || fail "A launcher already owns $home. Check $log."
        if [[ "$action" == start ]]; then
            nohup bash "$self" _run "$rev" >>"$log" 2>&1 </dev/null &
            echo "MV_SCVD_STARTED pid=$! log=$log"
            exit 0
        fi ;;
    _run) [[ /proc/$$/fd/9 -ef "$home/lock" ]] || fail 'Use start.' ;;
    *) fail 'Usage: bash pro.sh [start|status|run|probe] [commit]' ;;
esac

trap 'rc=$?; if ((rc)); then echo "MV_SCVD_STOPPED exit=$rc at $(date -Is)"; fi' EXIT
echo "MV_SCVD_START $(date -Is) pid=$$"
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV CONDA_PREFIX
export GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export MV_SCVD_WORK="$home/work" DEVICE="${DEVICE:-auto}" WORKERS="${WORKERS:-auto}"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$home/uv-cache}" UV_PYTHON_INSTALL_DIR="${UV_PYTHON_INSTALL_DIR:-$home/uv-python}"
export TMPDIR="$home/tmp" OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS="$OMP_NUM_THREADS"
mkdir -p "$TMPDIR" "$MV_SCVD_WORK"
if [[ "$self" == */"$method"/pro.sh ]]; then
    repo="${self%/"$method"/pro.sh}"
    if [[ -z "$rev" ]]; then rev="$(git -C "$repo" rev-parse HEAD)"; fi
else
    if [[ -z "$rev" && -e "$home/revision" ]]; then rev="$(cat "$home/revision")"; fi
    if [[ -z "$rev" ]]; then
        rev="$(retry_git -c http.version=HTTP/1.1 ls-remote "$url" refs/heads/baselines | cut -f1)"
    fi
    [[ "$rev" =~ ^[0-9a-f]{40}$ ]] || fail 'Could not resolve baselines revision.'
    repo="$home/repo-$rev"
    if [[ ! -d "$repo/.git" ]]; then
        [[ ! -e "$repo" ]] || fail "Unexpected file at $repo"
        stage="$(mktemp -d "$TMPDIR/checkout-XXXXXX")"
        git init -q "$stage"
        git -C "$stage" remote add origin "$url"
        git -C "$stage" config http.version HTTP/1.1
        retry_git -C "$stage" fetch -q --depth 1 --filter=blob:none --no-tags origin "$rev"
        paths="$(retry_git -C "$stage" show "$rev:baselines/envs/mv-scvd/checkout.paths")"
        printf '%s\n' "$paths" >"$stage/.git/mv.paths"
        git -C "$stage" sparse-checkout init --no-cone
        git -C "$stage" sparse-checkout set --no-cone --stdin <"$stage/.git/mv.paths"
        retry_git -C "$stage" checkout -q --detach "$rev"
        mv "$stage" "$repo"
    fi
    cmp -s "$self" "$repo/$method/pro.sh" || fail 'Launcher differs from the selected commit.'
    printf '%s\n' "$rev" > "$home/revision"
fi
cd "$repo"
[[ "$(git rev-parse HEAD)" == "$rev" ]] || fail "Checkout revision mismatch."
git diff --quiet HEAD -- || fail "Uncommitted changes in checkout."
echo "MV_SCVD_REV $rev"
launch() { bash "$method/run.sh" "$@"; }
launch setup
options=(--protocol "${MV_SCVD_PROTOCOL:-primary}" --gradient "${MV_SCVD_GRADIENT:-both}"
         --train-policy "${MV_SCVD_TRAIN_POLICY:-shared}")
echo "MV_SCVD_CONFIG device=$DEVICE workers=$WORKERS parallel=${MV_SCVD_PARALLEL:-auto} ${options[*]}"
for ds in A B2R; do launch plan "$ds" "${options[@]}"; done

# Reuse verified source and compiler inputs only. Do not mutate sibling workspaces.
python="${MV_SCVD_PYTHON:-$MV_SCVD_WORK/train-venv/bin/python}"
for old in "${previous[@]}"; do
    if [[ -z "${SOLC_DIR:-}" && -d "$old/solc" ]]; then export SOLC_DIR="$old/solc"; fi
    if [[ -z "${MANDO_DATA_DIR:-}" && -d "$old/data" ]] && "$python" - "$old/data" <<'PY'
import sys
from pathlib import Path
from hcg.sources import repos
from mandohgt import dataset_b
for name in (*dataset_b.REPOSITORIES, "LLMAV"):
    root = Path(sys.argv[1]) / name
    _, sha, paths = repos.REPOSITORIES[name]
    if repos.head(root) != sha or any(not (root / p).exists() for p in paths or ()):
        sys.exit(1)
PY
    then
        export MANDO_DATA_DIR="$old/data" MV_SCVD_FETCH=0
        echo "MV_SCVD_REUSE $MANDO_DATA_DIR"
    fi
done
if [[ "$action" == probe ]]; then
    launch prepare A --category access_control --limit-per-class 10
    launch test
    launch check A --category access_control --limit-per-class 10
    launch smoke A --category access_control --limit-per-class 10 "${options[@]}"
    echo "MV_SCVD_PROBE_OK"
    exit 0
fi
for ds in A B2R; do
    launch prepare "$ds"
    launch check "$ds"
    if [[ "$ds" == A ]]; then
        launch test
        launch smoke A --category access_control "${options[@]}"
    fi
done
for ds in A B2R; do
    launch run "$ds" "${options[@]}"
    launch export "$ds" "${options[@]}" | tee "$home/export-$ds.log"
    archive="$(sed -n 's/^MV_EXPORT \(.*\) folds [0-9][0-9]* sha256 .*$/\1/p' "$home/export-$ds.log")"
    [[ -s "$archive" ]] || fail "Missing $ds prediction archive"
    launch verify "$archive"
done
echo "MV_SCVD_ALL_DONE $(date -Is)"
