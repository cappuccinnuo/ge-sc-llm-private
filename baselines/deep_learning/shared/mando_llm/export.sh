#!/usr/bin/env bash
# Export the method and its exact shared benchmark inputs from one commit.
set -euo pipefail
if [[ $# != 1 || -z "$1" ]]; then
    echo 'Usage: bash run.sh export NEW_DIRECTORY' >&2
    exit 2
fi
out="$1"
[[ "$out" == /* ]] || out="$PWD/$out"
if [[ -e "$out" || -L "$out" ]]; then
    echo "Destination already exists: $out" >&2
    exit 2
fi
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$here/../../../.."
method=baselines/deep_learning/shared/mando_llm
[[ -d .git || -f .git ]] || { echo 'Export from a Git checkout of the baselines branch.' >&2; exit 2; }
# The paths selected by the recommended sparse checkout are already local.
export GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=
revision="$(git rev-parse --verify HEAD)"
manifest="$(git show "$revision:$method/checkout.paths")"
paths=()
while IFS= read -r path; do
    [[ "$path" == /* && "$path" != / ]] || { echo "Invalid export path: $path" >&2; exit 2; }
    paths+=("${path#/}")
done <<< "$manifest"

parent="$(dirname "$out")"
mkdir -p -- "$parent"
tmp="$(mktemp -d "$parent/.mando-llm.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/source"
# A partial clone can try to preload unrelated blobs when archive builds
# its own attribute index. Use the sparse index and read attributes from
# the selected revision. Keep the path list and offline guard in effect.
GIT_ATTR_SOURCE="$revision" git archive --worktree-attributes --format=tar \
    "$revision" -- "${paths[@]}" | tar -xf - -C "$tmp/source"
bash "$tmp/source/$method/run.sh" verify
printf '%s\n' "$revision" > "$tmp/REVISION"
cat > "$tmp/run.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
base="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
export MANDO_LLM_WORK="${MANDO_LLM_WORK:-$base/runs/mando_llm}"
exec bash "$base/source/baselines/deep_learning/shared/mando_llm/run.sh" "$@"
SH
chmod +x "$tmp/run.sh"
mv -Tn -- "$tmp" "$out"
[[ ! -d "$tmp" ]] || { echo "Could not publish $out" >&2; exit 2; }
trap - EXIT
printf 'MANDO_LLM_EXPORT_OK %s %s\n' "$revision" "$out"
