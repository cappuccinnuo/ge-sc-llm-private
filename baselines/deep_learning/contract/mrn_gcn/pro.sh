#!/usr/bin/env bash
# Run in a committed checkout or as a standalone launcher pinned to a Git revision.
set -euo pipefail
umask 077
method=baselines/deep_learning/contract/mrn_gcn
url=https://github.com/cappuccinnuo/ge-sc-llm-private.git
base="$HOME"
if [[ -d /root/autodl-tmp ]]; then base=/root/autodl-tmp; fi
home="$(realpath -m "${MRN_GCN_HOME:-$base/mrn-gcn-only}")"
self="$(realpath "$0")"
action="${1:-start}"
rev="${2:-}"
fail() { printf 'MRN_GCN_ERROR %s\n' "$*" >&2; exit 2; }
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
[[ "$home" != / ]] || fail 'Use a dedicated MRN_GCN_HOME.'
previous=("$(realpath -m "${MV_SCVD_PREVIOUS:-/root/autodl-tmp/mv-scvd-only/work}")"
          "$(realpath -m "${SS_GLAN_PREVIOUS:-/root/autodl-tmp/ss-glan-only/work}")"
          "$(realpath -m "${MANDO_PREVIOUS:-/root/autodl-tmp/mando-only/work}")")
for old in "${previous[@]}"; do
    [[ "$home" != "$old" && "$(realpath -m "$home/work")" != "$old" ]] ||
        fail 'Select an MRN_GCN_HOME separate from the previous baseline work roots.'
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
            echo "MRN_GCN_STARTED pid=$! log=$log"
            exit 0
        fi ;;
    _run) [[ /proc/$$/fd/9 -ef "$home/lock" ]] || fail 'Use start.' ;;
    *) fail 'Usage: bash pro.sh [start|status|run|probe] [commit]' ;;
esac

trap 'rc=$?; if ((rc)); then echo "MRN_GCN_STOPPED exit=$rc at $(date -Is)"; fi' EXIT
echo "MRN_GCN_START $(date -Is) pid=$$"
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV
export GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export MRN_GCN_WORK="$home/work" DEVICE="${DEVICE:-auto}" WORKERS="${WORKERS:-auto}"
export PIP_CACHE_DIR="${PIP_CACHE_DIR:-$home/pip-cache}" MRN_GCN_PARALLEL="${MRN_GCN_PARALLEL:-auto}"
if [[ -d /root/autodl-tmp ]]; then export MRN_GCN_INDEX="${MRN_GCN_INDEX:-cn}"; fi
export TMPDIR="$home/tmp" OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS="$OMP_NUM_THREADS"
mkdir -p "$TMPDIR" "$MRN_GCN_WORK"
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
    echo "MRN_GCN_CHECKOUT $rev"
    if [[ ! -d "$repo/.git" ]]; then
        [[ ! -e "$repo" ]] || fail "Unexpected file at $repo"
        stage="$(mktemp -d "$TMPDIR/checkout-XXXXXX")"
        git init -q "$stage"
        git -C "$stage" remote add origin "$url"
        git -C "$stage" config http.version HTTP/1.1
        retry_git -C "$stage" fetch --progress --depth 1 --filter=blob:none --no-tags origin "$rev"
        paths="$(retry_git -C "$stage" show "$rev:baselines/envs/mrn-gcn/checkout.paths")"
        printf '%s\n' "$paths" >"$stage/.git/mrn.paths"
        git -C "$stage" sparse-checkout init --no-cone
        git -C "$stage" sparse-checkout set --no-cone --stdin <"$stage/.git/mrn.paths"
        retry_git -C "$stage" checkout --progress --detach "$rev"
        mv "$stage" "$repo"
    fi
    cmp -s "$self" "$repo/$method/pro.sh" || fail 'Launcher differs from the selected commit.'
    printf '%s\n' "$rev" > "$home/revision.new"
    mv "$home/revision.new" "$home/revision"
fi
cd "$repo"
[[ "$(git rev-parse HEAD)" == "$rev" ]] || fail "Checkout revision mismatch."
git diff --quiet HEAD -- || fail "Uncommitted changes in checkout."
echo "MRN_GCN_REV $rev"
launch() { echo "MRN_GCN_STAGE $(date -Is) $*"; bash "$method/run.sh" "$@"; }
launch setup
echo "MRN_GCN_CONFIG device=$DEVICE workers=$WORKERS parallel=$MRN_GCN_PARALLEL"
launch test
launch plan
if [[ "$action" == probe ]]; then
    echo "MRN_GCN_PROBE_OK"
    exit 0
fi

# Reuse verified source and compiler inputs only. Do not mutate sibling workspaces.
python="${MRN_GCN_PYTHON:-$MRN_GCN_WORK/train-venv/bin/python}"
shopt -s nullglob
best=0
for old in "${previous[@]}"; do
    if [[ -z "${SOLC_DIR:-}" ]]; then
        compilers=("$old"/solc/solc-*)
        if (( ${#compilers[@]} > best )); then
            best=${#compilers[@]}
            store="$old/solc"
        fi
    fi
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
        export MANDO_DATA_DIR="$old/data" MRN_GCN_FETCH=0
        echo "MRN_GCN_REUSE $MANDO_DATA_DIR"
    fi
done
if (( best )); then export SOLC_DIR="$store"; fi
echo "MRN_GCN_SOURCES data=${MANDO_DATA_DIR:-$MRN_GCN_WORK/data} solc=${SOLC_DIR:-$MRN_GCN_WORK/solc}"
launch prepare
launch smoke --dataset A --category access_control
launch run --parallel "$MRN_GCN_PARALLEL"
launch check
launch export
echo "MRN_GCN_ALL_DONE $(date -Is)"
