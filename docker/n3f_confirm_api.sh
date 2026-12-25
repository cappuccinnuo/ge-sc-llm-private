#!/usr/bin/env bash
# Add the confirmation entry points to the verified Git-free installation.
set +x
set -euo pipefail
umask 077
rev=96c9acfc4689d4a44f992bb05be47504e0133320
old=2cafb28c4bb721fad6e6adca1cda90c1d0af4d63
base=$(cd "${AUTODL_TMP:-/root/autodl-tmp}" && pwd -P)
dir=$base/n3f-max-2cafb28
self=$(realpath -- "${BASH_SOURCE[0]}")
mode=${1:-help}
fail() { echo "$*" >&2; exit 1; }
unset n3f_api_token
[[ $# == 1 && $mode =~ ^(install|all|trained-lines|contract-seeds|verify|upload)$ ]] ||
    fail 'Usage: bash docker/n3f_confirm_api.sh install|all|trained-lines|contract-seeds|verify|upload'

pins() {
    cat <<'BLOBS'
31cc1c5b938f49f91a89c53576790778ab29207a b8586b4ed47309e11db1795602fb145dd5ce9d8b6de6a422e16387cbacf7bc27 semgraph/stage2/n3f_confirm.py
22a14ffd3e7bff2d38b7bff897a87e5110d84012 6ec25f44825af16ab3cfc314ee3d4b0d45ec9404194f8a14f6412cea3e800b6a docker/stage2_n3f_confirm.sh
6a50be6a31aef792e309919496a4a6d9a4e20d69 4116f43dcdfb3d01aaee9a6afb20de660b3b0805d8bdc138302bbec16ff9afd0 docker/export_n3f_confirm.py
BLOBS
}

cd "$dir"
[[ $PWD == "$(pwd -P)" && -f .n3f-source && $(<.n3f-source) == "$old" ]] ||
    fail "Expected the original API installation at $dir"
exec 8>>.runner.lock
flock -n 8 || fail 'A job is already running in this installation. Check the logs.'
printf '%s  run.sh\n' 3b08fb6a39925470ee82f5c2bda22552efe9036754bd579564ef1df2a30bca57 |
    sha256sum -c --status - || fail 'Unexpected original run.sh'
awk 'length($1)==40 && length($2)==64 && NF==3 {print $2 "  " $3; n++} END {if(n!=28) exit 1}' run.sh |
    sha256sum --quiet -c -
verify() {
    pins | awk '{print $2 "  " $3}' | sha256sum --quiet -c -
    cmp -s -- "$self" docker/n3f_confirm_api.sh || fail 'Runner differs from the installed version'
}

if [[ $mode == install ]]; then
    [[ ! -t 0 ]] || fail 'Pass the download token through a private pipe.'
    IFS= read -r n3f_api_token
    [[ -n $n3f_api_token ]] || fail 'Empty token'
    api=https://api.github.com/repos/cappuccinnuo/ge-sc-llm-private/git/blobs
    stage=$(mktemp -d "$dir/.confirm.XXXXXXXX")
    trap 'rm -rf -- "$stage"' EXIT
    for path in docker/n3f_confirm_api.sh $(pins | awk '{print $3}'); do
        [[ $(realpath -m -- "$path") == "$dir/$path" ]] || fail "Linked path: $path"
        [[ ! -e $path || -f $path ]] || fail "Unexpected destination: $path"
    done
    if [[ -f docker/n3f_confirm_api.sh ]]; then
        cmp -s -- "$self" docker/n3f_confirm_api.sh || fail 'A different confirmation launcher already exists'
    fi
    while read -r blob sum path; do
        if [[ -f $path ]]; then
            printf '%s  %s\n' "$sum" "$path" | sha256sum -c --status - || fail "Different file already exists: $path"
            continue
        fi
        echo "N3F_API_GET $path"
        printf 'Authorization: Bearer %s\n' "$n3f_api_token" |
            curl -q --http1.1 -fsS --retry 3 --retry-all-errors --connect-timeout 10 --max-time 90 \
                -H @- -H 'Accept: application/vnd.github.raw+json' "$api/$blob" -o "$stage/$blob"
        printf '%s  %s\n' "$sum" "$stage/$blob" | sha256sum -c --status - || fail "SHA256 mismatch: $path"
    done < <(pins)
    unset n3f_api_token
    while read -r blob sum path; do
        if [[ ! -e $path ]]; then mv -T -- "$stage/$blob" "$path"; fi
    done < <(pins)
    if [[ ! -e docker/n3f_confirm_api.sh ]]; then
        install -m 700 "$self" "$stage/runner"
        mv -T -- "$stage/runner" docker/n3f_confirm_api.sh
    fi
    verify
    echo "N3F_CONFIRM_INSTALL_VERIFIED code=$rev dir=$dir"
    exit 0
fi

verify
export AUTODL_TMP=$base B2R_HOME=$base/b2r4090
export N3F_WORK=$B2R_HOME/semgraph-stage2-n3f
export MODEL=7b BASE=original NAMES=aliased DEVICE=auto FEATURE=question@0.75 DIM=512
export ARMS=base,edge,llm,gcb,shuffled SEEDS=1,2,3 WORKERS=${WORKERS:-auto} BATCH=256
export RUN=real-line-max CACHE_ONLY=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
py=$B2R_HOME/train/bin/python
[[ -x $py ]] || fail "Missing $py"
if [[ $mode == verify ]]; then exec "$py" -IB docker/export_n3f_confirm.py; fi

log=$base/n3f-confirm.log
if [[ $mode == upload ]]; then
    log=$base/n3f-confirm-upload.log
    echo 'Public confirmation includes 14 NPZ score files and 140 fits with file names, identifiers and locations.'
    IFS= read -rsp 'GitHub token (Contents write, empty cancels): ' n3f_api_token </dev/tty
    echo
    [[ -n $n3f_api_token ]] || fail 'Upload cancelled'
    printf '%s\n' "$n3f_api_token" |
        nohup "$py" -IB docker/export_n3f_confirm.py --publish-api --token-stdin >"$log" 2>&1 &
    pid=$!
    unset n3f_api_token
else
    modes=("$mode")
    if [[ $mode == all ]]; then modes=(trained-lines contract-seeds); fi
    nohup bash -euc '
        for task in "$@"; do
            bash docker/stage2_n3f_confirm.sh "$task"
        done
        echo N3F_CONFIRM_RUN_DONE
    ' n3f-confirm "${modes[@]}" >"$log" 2>&1 </dev/null &
    pid=$!
fi
echo "N3F_BACKGROUND pid=$pid log=$log"
exec 8>&-
tail --pid="$pid" -n 30 -F "$log" || true
wait "$pid"
if [[ $mode == upload ]]; then
    grep '^N3F_CONFIRM_UPLOAD_VERIFIED' "$log"
else
    grep -E '^N3F_CONFIRM_(DONE|RUN_DONE)' "$log"
fi
