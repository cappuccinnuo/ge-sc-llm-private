#!/usr/bin/env bash
# Optional read-only comparison. Training never imports the reference files.
set -euo pipefail
umask 077
pin=bd58475575858d8e238ac8c3ed3e1db5b5f7b256
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="${MRN_GCN_REFERENCE:-${MRN_GCN_WORK:?}/reference/$pin}"
list="$here/upstream.sha256"
[[ $# == 1 && ( "$1" == upstream || "$1" == verify-upstream ) ]] || exit 2
if [[ "$1" == upstream ]]; then
    mkdir -p "$root"
    tmp="$(mktemp "$root/.partial.XXXXXX")"
    trap 'rm -f -- "$tmp"' EXIT
    while read -r checksum path; do
        if [[ ! -e "$root/$path" && ! -L "$root/$path" ]]; then
            mkdir -p "$root/$(dirname "$path")"
            echo "MRN_REFERENCE_FETCH $path"
            curl --proto '=https' -fsSL --max-time 120 --retry 3 \
                "https://raw.githubusercontent.com/coder644/MRN-GCN/$pin/$path" -o "$tmp"
            [[ "$(sha256sum < "$tmp" | cut -d' ' -f1)" == "$checksum" ]] || exit 1
            ln "$tmp" "$root/$path"
            rm -- "$tmp"
            tmp="$(mktemp "$root/.partial.XXXXXX")"
        fi
    done < "$list"
fi
(cd "$root" && sha256sum --strict --quiet --check "$list")
echo "MRN_REFERENCE_OK $pin files=$(wc -l < "$list")"
