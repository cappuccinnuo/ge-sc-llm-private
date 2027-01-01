#!/usr/bin/env python3
"""Install the function-vector study beside n3f-trained, without Git. GitHub Contents read suffices.

Every file comes from the verified n3f-trained folder except the two in EXTRA. The token is read once on
standard input. Repeating the command only verifies the installation.
"""
import getpass
import hashlib
import os
from pathlib import Path
import sys
import tempfile

TRAINED_SHA256 = "c1f809da652c389a7c4eea5652da31b36e6b583ce231030622e40617e438aefe"
EXTRA = dict(line.split() for line in """\
semgraph/stage2/n3f_source.py d6a4d10f82501a347b3af4683d3838cade616936
docker/stage2_n3f_source.sh 04794101bd52b7b34c8bfba2a49af5f5e04cb2b8
""".splitlines())
RUN = r'''#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
python3 -IB ./verify.py --verify
export B2R_HOME=${B2R_HOME:-/root/autodl-tmp/b2r4090}
export HF_HOME=${HF_HOME:-/root/n3f-huggingface}
export HF_HUB_CACHE=${HF_HUB_CACHE:-$HF_HOME/hub}
export MODEL=7b BASE=original NAMES=aliased FEATURE=question@0.75 DIM=512
export BATCH=256 RUN=real-line-max LOCATE_OUT=main
export DEVICE=${DEVICE:-auto} WORKERS=${WORKERS:-auto} SEEDS=${SEEDS:-1} VERSIONS=${VERSIONS:-gcb,swapped,none}
task=${1:-}
[[ $# == 1 && $task =~ ^(check|train|report|run)$ ]] || {
    echo 'Usage: [SEEDS=1] [VERSIONS=gcb,swapped,none] bash run.sh check|train|report|run' >&2
    exit 2
}
exec 8>>.runner.lock
flock -n 8 || { echo "Already running. Check the logs in $PWD." >&2; exit 1; }
if [[ $task == check || $task == report ]]; then
    exec bash docker/stage2_n3f_source.sh "$task"
fi
log="$PWD/$task.log"
if [[ -s $log ]]; then mv "$log" "$log.$(date +%s).$$"; fi
nohup bash docker/stage2_n3f_source.sh "$task" </dev/null >"$log" 2>&1 &
pid=$!
echo "N3F_SOURCE_BACKGROUND pid=$pid log=$log"
exec 8>&-
tail --pid="$pid" -n 45 -F "$log"
wait "$pid"
'''


def trained(path):
    """The previous installer, after checking its bytes: its pin list and its download client."""
    if path.is_symlink() or not path.is_file():
        raise SystemExit(f"Missing {path}. Install n3f-trained first.")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != TRAINED_SHA256:
        raise SystemExit(f"Changed previous installer {path}")
    scope = {"__name__": "trained_api", "__file__": str(path)}
    exec(compile(data, str(path), "exec"), scope)
    return scope, data


def pins(folder, installer):
    old, data = trained(installer)
    api, context = old["context"](folder / "context_api.py")
    return dict(api["PINS"], **old["EXTRA"], **EXTRA), api, data, context


def verify(dest):
    want, api, _, _ = pins(dest, dest / "trained_api.py")
    for rel, sha in want.items():
        path = dest / rel
        if path.is_symlink() or not path.is_file() or api["git_blob"](path.read_bytes()) != sha:
            raise SystemExit(f"Missing or changed file {path}")
    for rel, expected in (("run.sh", RUN.encode()), ("verify.py", Path(__file__).read_bytes())):
        path = dest / rel
        if path.is_symlink() or not path.is_file() or path.read_bytes() != expected:
            raise SystemExit(f"Changed launcher {path}")
    print(f"N3F_SOURCE_API_VERIFIED files={len(want)} path={dest}", flush=True)


def install(root, token):
    root = root.resolve(strict=True)
    source, dest = root / "n3f-trained", root / "n3f-source"
    if dest.is_symlink():
        raise SystemExit(f"Refusing symlink {dest}")
    if dest.exists():
        verify(dest)
        return
    want, api, previous, context = pins(source, source / "verify.py")
    fetched = 0
    with tempfile.TemporaryDirectory(dir=root, prefix=".source-install-") as tmp:
        stage = Path(tmp) / "new"
        stage.mkdir()
        for rel, sha in want.items():
            old, target = source / rel, stage / rel
            data = old.read_bytes() if old.is_file() and not old.is_symlink() else None
            if data is None or api["git_blob"](data) != sha:
                if not token:
                    raise SystemExit(f"Missing token for {rel}")
                print("N3F_API_DOWNLOAD", rel, flush=True)
                data = api["download"](sha, token)
                fetched += 1
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (stage / "run.sh").write_text(RUN)
        (stage / "verify.py").write_bytes(Path(__file__).read_bytes())
        (stage / "trained_api.py").write_bytes(previous)
        (stage / "context_api.py").write_bytes(context)
        verify(stage)
        stage.rename(dest)
    print(f"N3F_SOURCE_INSTALLED path={dest} fetched={fetched} reused={len(want) - fetched}")


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["--verify"]:
        verify(Path(__file__).resolve().parent)
    elif len(sys.argv) == 1:
        key = getpass.getpass("GitHub token (Contents read): ") if sys.stdin.isatty() else sys.stdin.readline()
        install(Path(os.environ.get("N3F_PARENT", "/root/autodl-tmp")), key.strip())
    else:
        raise SystemExit("Expected no arguments or --verify")
