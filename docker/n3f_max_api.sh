#!/usr/bin/env bash
# Pinned AutoDL installer and runner for the saved B2R vectors. No Git operations.
set +x
set -euo pipefail
umask 077
rev=2cafb28c4bb721fad6e6adca1cda90c1d0af4d63
base=$(cd "${AUTODL_TMP:-/root/autodl-tmp}" && pwd -P)
dir=$base/n3f-max-${rev:0:7}
self=$(realpath -- "${BASH_SOURCE[0]}")
mode=${1:-help}
fail() { echo "$*" >&2; exit 1; }
unset n3f_api_token
[[ $# == 1 && $mode =~ ^(install|test|train|report|verify|upload)$ ]] ||
    fail 'Usage: bash run.sh install|test|train|report|verify|upload'

# These files come from the pinned experiment and its matching export helper.
# Reuse a local file only when its SHA-256 agrees. No checkout of missing sparse paths.
pins() {
    cat <<'BLOBS'
5bc7d2f86d179aafae894f0265318441f22f3efa 8d4f43bf0abe9016498b71e2a1ade38ecdac0079c1f2b07d10f3f4db9f2ee5d0 docker/stage2_n3f.sh
d03b2ab6c6963f13a157a6561f986446b035ca16 b0c89a9cf4193224e4df0fc4cef57470fa2df4902e339b46b70c4226b2bb2355 semgraph/stage2/n3f/run.py
3b2d474f46f61f0a5f427b34a7467e45a83a5a51 f0de187db85179711d902998d1578fd0d3393da3f11a78ff7343ec90e6a354aa semgraph/stage2/n3f/vector_test.py
3d3ff801b568ccc1db3d1f0642d6c54fe85890df cd52cb79c0c02547ca72e1afdf8f8b078e230c38f2bb846bc1d79d3918603591 semgraph/stage2/n3f/real.py
0f50d5d983a90881e55fcfd74d9588fede0195f8 167c6b845f03c4fde1f20b43409ab4f2f2b1356a657e53f05f49d770301235d0 docker/export_n3f_real_results.py
d75575ae5733aba8befd1b34c22f694e41df7db4 43569ab3c59344c2a80be1f30b07d283a2b817c5eae46c0eece4b0899c95b25a docker/b2r-autodl.sh
6cc1f4de459b1edc295aac6843c5e531297d3453 88890b9d614d48d8dfbd53278626983c0537a81554ae6afea735903a0c2b038c semgraph/stage2/n3f/__init__.py
0d105e4676763c1307d772facb7e13687bf3ad96 b6c93d63fe517b82961572508c30095f320c4174bcc8a6e0b15f377997449c25 semgraph/stage2/n3f/inputs.py
ab5eb63e0df8caa0b3628950ec51d2d0912cf8d0 20cd00af30e22ba16bac8be238e4897541cb75436de0fd67b4b00de2faea5f8a semgraph/stage2/n3f/graph.py
6c81d5b723d8562c49ea73b9bd09b6fed7eb0c61 64e6a26323dafd84b2d5397cde15262e561f5a6a0bfc0c19e9d3ea94b8d21787 semgraph/stage2/n3f/reader.py
5c74ac4b324b3ac4f609c83c9966bdb242e90e1c 4be9af46a4883dd50bf155e3cb33ce2e7f29f8abfc5850a64f107caf04045837 semgraph/stage2/n3f/scoring.py
38875129089dc53b84eddc9300868f8eb366986e 25d5693d126d6aa812158e8936e21c26741b11ecffbef3179f07392e2cec7c7e semgraph/stage2/n3f/report.py
076eb750c075fb8a5af1912b45048e7939904c4e 905ea8effcc525830222e295ea519ac0283b9004ec6f36da188085d13187f36f mandohgt/upstream/sco_models/utils.py
27e1a6fc880a5eb55421d7d6c73db48c84fb2580 cfbc89b5845693c0bfac16bf22568ea591fc25629b7f59b790177b69d3c2aecb mandohgt/b2r_folds.py
39dcc7ac83bf4d7e322dc24d1b00018b0e4083ab 831926284fd255d47075abe545238ec24db413dec168d7bdec480ea9693d16d9 mandohgt/config.py
afbf767103620ec5621d07ce777635497f7a4681 a170572b2f5580014531340a1a394156155113582feaec0e1ea1d0577e48dc66 semgraph/stage2/features.py
be8cadeaa6c5e8dc1700785b7f384fb0189992c4 d327f6e88d9fa8406f1ad99246f5a30d6419d54bca259cc3082ac4a983a4a0eb semgraph/stage2/data.py
a857ccb1725fd2ae8cf6103d256cd5796e1ced46 39b0e7b27f88df2d058c7db81e21a263ca88c0ff5fcc8c20b81e0a521fe395cc semgraph/stage2/edges.py
ae9bd0869fc7d224d85df6dd5f3377ff39554d85 31c194d2de3a14ca5fc672623918d464b04c880656cd574452321aa813e8c24b semgraph/stage2/device.py
c5b80d45b9b655fd4eb7e02c3d88516e16d6016c 69bdf55ff5bc662ea3862317deca05f1af2da765a0fe2d3faa0f4541508d1e56 semgraph/stage2/local.py
fac790f3879bd1dae699a0b99af14f228af633fa ecfaeb76f6087d256ee9b6b44588ee92f5d6fd5eb05c9fdbf849459ba480874f semgraph/stage2/losses.py
2c5809384286eca3ec460b2d5afde04aea62ffec 1d1b10439763ccff539c2ddc5ecb94c3a030356edb10273af27ccf92487334e3 semgraph/stage2/model.py
8e6aed48d30fd7823dc8264587fb383dc43509b1 b9add1936b818780c7ce76a4c3b20f3b63a5126c23506b67be679744b904352d semgraph/stage2/packed.py
9f33d99e9824368b2237b2600355d4c316f436e7 9b4da0904bd28e3379a84ecf419f4486fb121d6ff1a622a9f6171253a9cf41bb semgraph/stage2/train.py
8a6a883a404fb59005907d7bf2b319c1471900af dc2ac32fffdacbf27e8d00963b5cdf02f8b8fde7fd34b4520fbd0b1e142817b6 semgraph/stage2/n3_auto.py
2e18e7427927edabc7e868cf32376b265a6410fc 734a5adc6f6bf59bbf5eda01bd9c545ce08285e5193c1ddff3a0cb42512a649d semgraph/stage2/pilot_auto.py
e0dc22ad4c8dc5f868d530e07eca99d1ef0e13be c1f2c5feedec0612caa5ea0e8533f937317214d32946712f67bebe440ffa8f9f hcg/datasets/dataset_b2r.json
616b488042e8b9ee01e9f523a36354bbdbdc988b 9ca8d22e4df6bdd8c77cda0bff7b59ea45520c074beae6ac1ff1cfe6816ac582 hcg/datasets/dataset_b2r_compiled.json
BLOBS
}

verify_files() (
    cd "$1"
    [[ -f .n3f-source && $(<.n3f-source) == "$rev" ]] || fail "Different experiment in $1"
    pins | awk '{print $2 "  " $3}' | sha256sum --quiet -c -
    cmp -s "$self" run.sh || fail "Different runner in $1"
)

if [[ $mode == install ]]; then
    [[ ! -t 0 ]] || fail 'Pass the download token through a private pipe.'
    IFS= read -r n3f_api_token
    [[ -n $n3f_api_token ]] || fail 'Empty token.'
    if [[ -e $dir ]]; then
        verify_files "$dir"
        echo "N3F_INSTALL_VERIFIED $dir (reused)"
        exit 0
    fi
    stage=$(mktemp -d "$base/.n3f-max.XXXXXXXX")
    trap 'rm -rf -- "$stage"' EXIT
    for name in docker semgraph mandohgt hcg; do
        [[ -d $base/n3f/$name && ! -L $base/n3f/$name ]] || fail "Missing $base/n3f/$name"
        cp -a -- "$base/n3f/$name" "$stage/"
    done
    cd "$stage"
    api=https://api.github.com/repos/cappuccinnuo/ge-sc-llm-private/git/blobs
    while read -r blob sum path; do
        [[ $(realpath -m -- "$path") == "$stage/$path" ]] || fail "Linked path: $path"
        if [[ -f $path ]] && printf '%s  %s\n' "$sum" "$path" | sha256sum -c --status -; then
            continue
        fi
        echo "N3F_API_GET $path"
        mkdir -p -- "$(dirname "$path")"
        printf 'Authorization: Bearer %s\n' "$n3f_api_token" |
            curl -q --http1.1 -fsS --retry 3 --retry-all-errors --connect-timeout 10 --max-time 90 \
                -H @- -H 'Accept: application/vnd.github.raw+json' "$api/$blob" -o .api-response
        printf '%s  .api-response\n' "$sum" | sha256sum -c --status - || fail "SHA256 mismatch: $path"
        mv -fT -- .api-response "$path"
    done < <(pins)
    unset n3f_api_token
    printf '%s\n' "$rev" >.n3f-source
    install -m 700 -- "$self" run.sh
    verify_files "$stage"
    cd "$base"
    mv -T -- "$stage" "$dir"
    trap - EXIT
    echo "N3F_INSTALL_VERIFIED $dir"
    exit 0
fi

verify_files "$dir"
cd "$dir"
export AUTODL_TMP=$base B2R_HOME=$base/b2r4090
export N3F_WORK=$B2R_HOME/semgraph-stage2-n3f
export MODEL=7b BASE=original NAMES=aliased DEVICE=auto FEATURE=question@0.75 DIM=512
export ARMS=base,edge,llm,gcb,shuffled SEEDS=1,2,3 WORKERS=auto BATCH=256
export RUN=real-line-max TASKS=line GATE=real
py=$B2R_HOME/train/bin/python
[[ -x $py ]] || fail "Missing $py"
case $mode in
    report) exec env CACHE_ONLY=0 bash docker/stage2_n3f.sh report ;;
    verify) exec "$py" -IB docker/export_n3f_real_results.py ;;
esac

# A disconnect can stop the log viewer. The worker continues under nohup.
exec 8>>"$dir/.runner.lock"
flock -n 8 || fail 'A job is still running. Check the n3f-max logs.'
log=$base/n3f-max-$mode.log
if [[ $mode == upload ]]; then
    echo 'Public test export includes all seven score files with names, identifiers and source locations.'
    IFS= read -rsp 'GitHub token (Contents write, empty cancels): ' n3f_api_token </dev/tty
    echo
    [[ -n $n3f_api_token ]] || fail 'Upload cancelled.'
    printf '%s\n' "$n3f_api_token" |
        nohup "$py" -IB docker/export_n3f_real_results.py --publish-api --token-stdin >"$log" 2>&1 &
    pid=$!
    unset n3f_api_token
else
    # The test always covers both tasks. Only the separate graph run is line-only.
    if [[ $mode == test ]]; then export TASKS=line,contract GATE=upstream; fi
    nohup env CACHE_ONLY=1 bash docker/stage2_n3f.sh "$mode" >"$log" 2>&1 </dev/null &
    pid=$!
fi
echo "N3F_BACKGROUND pid=$pid log=$log"
tail --pid="$pid" -n 30 -F "$log" 8>&- || true
wait "$pid"
if [[ $mode == test ]]; then
    grep -E '^N3F_(TRAIN_STORES|TEST_DONE)' "$log"
fi
