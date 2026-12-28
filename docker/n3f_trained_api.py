#!/usr/bin/env python3
"""Install the pinned training study alongside n3f-context. GitHub Contents read suffices."""
import getpass
import hashlib
import os
from pathlib import Path
import sys
import tempfile

CONTEXT_SHA256 = "ed9904ced27d73cd22dc2eac9894242c5ebefc9e8aa35858fbbd5a6477b35402"
EXTRA = dict(line.split() for line in """\
docker/stage2_n3f_locate.sh e65def37ebbf8e590f67fd46b1a36aabd2e5063e
semgraph/stage2/n3f_locate.py 0a4187e86f1dc9ac60c3235a9504e6b1ae48821e
semgraph/stage2/n3v2/__init__.py e69de29bb2d1d6434b8b29ae775ad8c2e48c5391
semgraph/stage2/n3v2/fit_tune.py 225d9d0ed0eb2f9d2c63af788a27ebccc2ee62a1
semgraph/stage2/n3f_trained_tune.py 91786ca9a9baef4ac5cd80a4f398a267806ce424
semgraph/stage2/n3f_qwen.py d0ec27876038ee639a56ab57f5b1a9f772c312cc
semgraph/stage2/n3f_trained.py ced4375f99cc633fa47120d7ad840c5bd5fc1780
docker/stage2_n3f_trained.sh eda75930642e264dbc847288bf002422789fe9ae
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
export DEVICE=${DEVICE:-auto} WORKERS=${WORKERS:-auto}
task=${1:-}
[[ $# == 1 && $task =~ ^(check|bench|confirm|gate|pilot|run|report)$ ]] || {
    echo 'Usage: bash run.sh check|bench|confirm|gate|pilot|run|report' >&2
    exit 2
}
exec 8>>.runner.lock
flock -n 8 || { echo "Already running. Check the logs in $PWD." >&2; exit 1; }
if [[ $task == check || $task == report ]]; then
    exec bash docker/stage2_n3f_trained.sh "$task"
fi
log="$PWD/$task.log"
if [[ -s $log ]]; then mv "$log" "$log.$(date +%s).$$"; fi
nohup bash docker/stage2_n3f_trained.sh "$task" </dev/null >"$log" 2>&1 &
pid=$!
echo "N3F_TRAINED_BACKGROUND pid=$pid log=$log"
exec 8>&-
tail --pid="$pid" -n 45 -F "$log"
wait "$pid"
'''


def context(path):
    """Re-use the previous pin list and retrying raw-blob client after checking its bytes."""
    if path.is_symlink() or not path.is_file():
        raise SystemExit(f"Missing original context installer {path}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != CONTEXT_SHA256:
        raise SystemExit(f"Changed original context installer {path}")
    scope = {"__name__": "context_api", "__file__": str(path)}
    exec(compile(data, str(path), "exec"), scope)
    return scope, data


def verify(dest):
    api, _ = context(dest / "context_api.py")
    pins = dict(api["PINS"], **EXTRA)
    for rel, sha in pins.items():
        path = dest / rel
        if path.is_symlink() or not path.is_file() or api["git_blob"](path.read_bytes()) != sha:
            raise SystemExit(f"Missing or changed training file {path}")
    for rel, expected in (("run.sh", RUN.encode()), ("verify.py", Path(__file__).read_bytes())):
        path = dest / rel
        if path.is_symlink() or not path.is_file() or path.read_bytes() != expected:
            raise SystemExit(f"Changed training launcher {path}")
    print(f"N3F_TRAINED_API_VERIFIED files={len(pins)} path={dest}", flush=True)


def install(root, token):
    root = root.resolve(strict=True)
    source, dest = root / "n3f-context", root / "n3f-trained"
    if dest.is_symlink():
        raise SystemExit(f"Refusing symlink {dest}")
    if dest.exists():
        verify(dest)
        return
    api, original = context(source / "verify.py")
    pins = dict(api["PINS"], **EXTRA)
    fetched = 0
    with tempfile.TemporaryDirectory(dir=root, prefix=".trained-install-") as tmp:
        stage = Path(tmp) / "new"
        stage.mkdir()
        for rel, sha in pins.items():
            old, target = source / rel, stage / rel
            data = old.read_bytes() if old.is_file() and not old.is_symlink() and old.stat().st_size < 8 * 2**20 else None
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
        (stage / "context_api.py").write_bytes(original)
        verify(stage)
        stage.rename(dest)
    print(f"N3F_TRAINED_INSTALLED path={dest} fetched={fetched} reused={len(pins) - fetched}")


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["--verify"]:
        verify(Path(__file__).resolve().parent)
    elif len(sys.argv) == 1:
        key = getpass.getpass("GitHub token (Contents read): ") if sys.stdin.isatty() else sys.stdin.readline()
        install(Path(os.environ.get("N3F_PARENT", "/root/autodl-tmp")), key.strip())
    else:
        raise SystemExit("Expected no arguments or --verify")
