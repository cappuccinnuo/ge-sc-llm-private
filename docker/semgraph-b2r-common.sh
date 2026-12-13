#!/usr/bin/env bash
# Shared host environment and isolated results publication for the B2R launchers.

faithful() {
    "$1" -c 'import slither, sys; from importlib.metadata import version; sys.exit(sys.version_info[:2] != (3, 8) or version("slither-analyzer") != "0.8.0")' >/dev/null 2>&1
}

host_python() {
    if [[ -n ${BUILD_PYTHON:-} ]]; then faithful "$BUILD_PYTHON" && command -v "$BUILD_PYTHON"; return; fi
    local py prefix
    for py in "$PWD/$work/build-env/bin/python" "$PWD/.venv-mandohgt/bin/python" "$PWD/../semgraph/.venv-mandohgt/bin/python" \
              "$PWD/../semgraph-b2r-line/.venv-mandohgt/bin/python" \
              "$PWD/../semgraph-b2r-line/data/mandohgt-b2r-line-kfold5/build-env/bin/python"; do
        if [[ -x $py ]] && faithful "$py"; then echo "$py"; return; fi
    done
    if command -v conda >/dev/null; then
        prefix=$(conda env list | awk '$1=="mandohgt" {print $NF}')
        if [[ -n $prefix && -x $prefix/bin/python ]] && faithful "$prefix/bin/python"; then echo "$prefix/bin/python"; return; fi
    fi
    return 1
}

publish_b2r_results() (
    local level=$1 module=$2
    shift 2
    local tmp branch digest existing staging device=5080
    if [[ $level == contract && $out == runs/b2r-contract-4090 ]]; then
        device=4090
    fi
    # Stage only portable evidence for this protocol. Raw graphs and the probe run trees stay local.
    tmp=$(mktemp -d "${TMPDIR:-/tmp}/b2r-${level}-publish-XXXXXX")
    local bundle="$work/bundles"
    mkdir -p "$bundle"
    staging=$(mktemp -d "$bundle/bundle-XXXXXX")
    cleanup() {
        if [[ -f $tmp/.git ]]; then git worktree remove --force "$tmp"; else rmdir "$tmp"; fi
        rm -rf -- "$staging"
    }
    trap cleanup EXIT
    # Docker can write into the checkout, while the Git worktree lives outside its mount.
    gpu python -m "$module" bundle --dest "$staging" "$@"
    git worktree add --quiet --detach "$tmp" "$commit"
    cp -R "$staging/." "$tmp/"
    git -C "$tmp" add --sparse -f "$work/runs" "$work/splits/B2R/file_kfold5" "$out"
    digest=$(git -C "$tmp" write-tree)
    branch="results/b2r-${level}-${device}-${commit:0:8}-${digest:0:10}"
    existing=$(git ls-remote origin "refs/heads/$branch")
    if [[ -n $existing ]]; then
        git -C "$tmp" fetch --quiet origin "refs/heads/$branch"
        [[ $(git -C "$tmp" rev-parse 'FETCH_HEAD^{tree}') == "$digest" ]] || { echo "Conflicting results branch $branch" >&2; return 1; }
    else
        git -C "$tmp" commit -q -m "results: five-fold B2R $level evaluation on RTX $device"
        git -C "$tmp" push origin "HEAD:refs/heads/$branch"
    fi
    echo "Results available on $branch"
)
