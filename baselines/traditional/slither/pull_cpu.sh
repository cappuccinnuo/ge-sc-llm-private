#!/usr/bin/env bash
# Upgrade the existing 9c700a1 Slither-only CPU checkout. Run from its repo root.
set -euo pipefail
umask 077
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
base="$HOME/slither-cpu-40b8ffb"
old=9c700a110f6f18c30aad8483a7e9d8156a8265b2
rev=$1
py=baselines/.venv-slither/bin/python
[[ "$rev" =~ ^[0-9a-f]{40}$ && "$PWD" -ef "$base/repo" && -d .git && -x "$py" ]] ||
    fail "Use the existing Slither CPU repository and a full Git commit ID."
exec 9>"$base/lock"
flock -n 9 || fail "A Slither run is active."
[[ $(git config --get remote.origin.url) == https://github.com/cappuccinnuo/ge-sc-llm-private.git ]] ||
    fail "Unexpected Git origin."
[[ $(git config --bool core.sparseCheckout) == true &&
   $(git config --bool core.sparseCheckoutCone) == false &&
   $(git config --bool remote.origin.promisor) == true ]] || fail "Expected the CPU sparse checkout."
if git symbolic-ref -q HEAD >/dev/null; then fail "Expected a detached checkout."; fi
head=$(git rev-parse HEAD)
marker=$(<.git/slither-cpu)
[[ ( "$head" == "$old" || "$head" == "$rev" ) &&
   ( "$marker" == "$old" || "$marker" == "$rev" ) &&
   $(git rev-parse "$rev^") == "$old" ]] || fail "Unexpected Slither revision."
git diff --quiet --no-ext-diff HEAD -- || fail "Tracked changes found. Nothing was reset."
for path in baselines/traditional/slither/upstream baselines/envs/tool-slither; do
    [[ $(git rev-parse "$old:$path") == $(git rev-parse "$rev:$path") ]] ||
        fail "Changed environment dependency: $path"
done
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONNOUSERSITE=1
unset PYTHONHOME PYTHONPATH
git_cpu() { git -c http.version=HTTP/1.1 "$@"; }
if [[ "$head" == "$old" ]]; then
    # Preserve even ignored files from the optional pre-release local mirror.
    if [[ -e baselines/datasets/A || -L baselines/datasets/A ]]; then
        backup=$(mktemp -d "$base/dataset-backup.XXXXXXXX")
        mv -- baselines/datasets/A "$backup/A"
        printf 'Previous local Dataset A saved in %s/A\n' "$backup"
    fi
    git_cpu checkout --no-overwrite-ignore --detach "$rev"
fi
# Replace only the old A patterns. Keep the user's other sparse selections.
patterns=$(git sparse-checkout list)
{
    sed -E \
        -e '\|^/experiments/ge-sc-data/source_code/[^/]+/source_files/$|d' \
        -e '\|^/data/upstream_mando_llm/graph_detection/\*_graph_labels\.json$|d' \
        -e '\@^/tests/hcg/reference/public_endpoints_verified_v1/\*/(annotations_original|manifest)\.json$@d' \
        <<<"$patterns"
    cat <<'PATHS'
/baselines/.gitignore
/baselines/common/a_splits.csv
/baselines/datasets/.gitattributes
/baselines/datasets/README.md
/baselines/datasets/verify_a.py
/baselines/datasets/A/
/hcg/datasets/__init__.py
/hcg/datasets/registry.py
PATHS
} | awk '!seen[$0]++' | git_cpu sparse-checkout set --no-cone --stdin
git_cpu sparse-checkout reapply
"$py" -B -m baselines.traditional.slither.verify
"$py" -B -m baselines.datasets.verify_a
printf '%s\n' "$rev" > .git/slither-cpu.tmp
mv .git/slither-cpu.tmp .git/slither-cpu

# Only update the exact previously distributed launcher. Keep user edits intact.
launcher="$HOME/slither_update.sh"
digest=4e0f2458127ced659f283dc0bc5b3cf40b7472d53d81a0379fdaa88048b1cba0
if [[ -f "$launcher" && ! -L "$launcher" && $(sha256sum < "$launcher") == "$digest  -" ]]; then
    backup=$(mktemp -d "$base/launcher-backup.XXXXXXXX")
    cp -p -- "$launcher" "$backup/slither_update.sh"
    sed -e "s/^pin=$old\$/pin=$rev/" \
        -e '/^\/data\/upstream_mando_llm\/graph_detection\//,/^\/tests\/hcg\/reference\/.*\/manifest\.json$/c\/baselines/datasets/A/' \
        -e 's|/experiments/ge-sc-data/source_code/%s/source_files/|/baselines/datasets/A/%s/|' \
        "$backup/slither_update.sh" > "$backup/updated.sh"
    bash -n "$backup/updated.sh"
    grep -Fxq "pin=$rev" "$backup/updated.sh"
    grep -Fxq '/baselines/datasets/A/' "$backup/updated.sh"
    chmod --reference="$launcher" "$backup/updated.sh"
    mv -- "$backup/updated.sh" "$launcher"
    printf 'Previous launcher saved in %s/slither_update.sh\n' "$backup"
elif ! grep -Fxq "pin=$rev" "$launcher" 2>/dev/null; then
    echo 'Custom or missing launcher left untouched. Use the repository CLI described in the Slither README.'
fi
printf 'SLITHER_A_OK revision=%.7s environment=reused\n' "$rev"
