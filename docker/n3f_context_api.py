#!/usr/bin/env python3
"""Install the pinned context study beside a previous AutoDL checkout, without Git.

Read the token once on standard input, never in argv, a remote URL or an environment
variable. The old checkout only supplies bytes that pass the pinned blob checks.
Re-run the installer to verify the installation. No request requires write access.
"""
import getpass
import hashlib
import http.client
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request

REPO = "cappuccinnuo/ge-sc-llm-private"
API = "https://api.github.com/repos/" + REPO + "/git/blobs/"
# Runtime inventory for the released context runner, including the original N3F code
# and two B2R manifests. Refresh the IDs with git hash-object on a release update.
PINS = dict(line.split() for line in """\
docker/b2r-autodl.sh d75575ae5733aba8befd1b34c22f694e41df7db4
docker/stage2_n3f_context.sh 4e0aaef147d9006b70b16fd8bd5c6d586f6fc759
hcg/__init__.py ba4f2bd65874d9dcd3f6633595684fcb5698fbfa
hcg/datasets/__init__.py d52812f351e763f08d134cb17445c223f1748059
hcg/datasets/dataset_b2r.json e0dc22ad4c8dc5f868d530e07eca99d1ef0e13be
hcg/datasets/dataset_b2r_compiled.json 616b488042e8b9ee01e9f523a36354bbdbdc988b
hcg/datasets/registry.py c0d0980417e8a9e34b44999b981e768d19985293
hcg/sources/__init__.py 0a0350ce5f31774c8cfc88f4670ac38b0243e6c0
hcg/sources/annotations.py a107042eaa4ce530417124c078313bff54858620
hcg/sources/english_paths.py 7b72718756a0b16eea450fa58cf65f61ec5c922e
hcg/sources/models.py 3cd0c1ec2c020785b758cbcd8475c6bfd50648a8
hcg/sources/repos.py db15e36605122079503cfb43178f8c1cc404f863
mandohgt/__init__.py 9b768de9788f1a262a8de34904f8ce7f2fab4b5c
mandohgt/b2r_folds.py 27e1a6fc880a5eb55421d7d6c73db48c84fb2580
mandohgt/batching.py 96be18dd620247b5fdb49612b130772baaf37356
mandohgt/compat.py 3ce870830f3755e86e41b413129ccb2ac45a7775
mandohgt/config.py 39dcc7ac83bf4d7e322dc24d1b00018b0e4083ab
mandohgt/schedule.py 047c3d8336bee6391d7e84b26e03bc14b064d356
mandohgt/splits.py 701c1fbb068c8b8cc93fafe25c382a83f2aa58b6
mandohgt/training.py 1a405f2d397fc88289bdb5efb5d0cc214414d29d
mandohgt/upstream/sco_models/utils.py 076eb750c075fb8a5af1912b45048e7939904c4e
semgraph/__init__.py e69de29bb2d1d6434b8b29ae775ad8c2e48c5391
semgraph/stage2/__init__.py 694ad86f986ce68e6c51aee710f530ede5030dda
semgraph/stage2/confirm_auto.py fa36afc9ec75517b8433b9179b7357f9ee38c09c
semgraph/stage2/confirm_checks.py df0285e84eb7dcb2e522cfa681eee93ca5b6e429
semgraph/stage2/confirm_metrics.py 3aca9ce0acf8f94d2c3e18112a8ceebe7918eba4
semgraph/stage2/control_auto.py f1e03ba3c07aacf942c3c22b20784257581a90bb
semgraph/stage2/data.py be8cadeaa6c5e8dc1700785b7f384fb0189992c4
semgraph/stage2/device.py ae9bd0869fc7d224d85df6dd5f3377ff39554d85
semgraph/stage2/edges.py a857ccb1725fd2ae8cf6103d256cd5796e1ced46
semgraph/stage2/features.py afbf767103620ec5621d07ce777635497f7a4681
semgraph/stage2/file_auto.py b267aa52d774e7080a4a71e768f447016d320893
semgraph/stage2/file_metrics.py 0ce84295f84e6695ccd47db57ad664bcc549a973
semgraph/stage2/followup_auto.py 67af041fd36967201df903b536684391d7e450e4
semgraph/stage2/joint_auto.py f0f97867beea06a5ed2c0ec0ebbc196531592356
semgraph/stage2/local.py c5b80d45b9b655fd4eb7e02c3d88516e16d6016c
semgraph/stage2/losses.py fac790f3879bd1dae699a0b99af14f228af633fa
semgraph/stage2/metrics.py 66b73a1e231096149ea3d6f1dfb6bb37a7bced12
semgraph/stage2/model.py 2c5809384286eca3ec460b2d5afde04aea62ffec
semgraph/stage2/n1.py 6157fd8ca8a7e08aad521ae0fbe36a13f080eceb
semgraph/stage2/n3_auto.py 8a6a883a404fb59005907d7bf2b319c1471900af
semgraph/stage2/n3_metrics.py 40bfae062ef85c6453c62fb3f1baaec451bd78a0
semgraph/stage2/n3_tuning.py 798ba3b7e9aaf7cbabbf825d4d4b1472aa52610e
semgraph/stage2/n3f/__init__.py 6cc1f4de459b1edc295aac6843c5e531297d3453
semgraph/stage2/n3f/graph.py ab5eb63e0df8caa0b3628950ec51d2d0912cf8d0
semgraph/stage2/n3f/inputs.py 0d105e4676763c1307d772facb7e13687bf3ad96
semgraph/stage2/n3f/reader.py 6c81d5b723d8562c49ea73b9bd09b6fed7eb0c61
semgraph/stage2/n3f/real.py 3d3ff801b568ccc1db3d1f0642d6c54fe85890df
semgraph/stage2/n3f/report.py 38875129089dc53b84eddc9300868f8eb366986e
semgraph/stage2/n3f/run.py d03b2ab6c6963f13a157a6561f986446b035ca16
semgraph/stage2/n3f/scoring.py 5c74ac4b324b3ac4f609c83c9966bdb242e90e1c
semgraph/stage2/n3f/vector_test.py 3b2d474f46f61f0a5f427b34a7467e45a83a5a51
semgraph/stage2/n3f_confirm.py 31cc1c5b938f49f91a89c53576790778ab29207a
semgraph/stage2/n3f_context.py 356e2b1c750b14b6ec1efc2f1dbbf6b4756bb591
semgraph/stage2/normalize.py 294e045bcd1d6e1c9bf7ee738f1e53c0f010302e
semgraph/stage2/packed.py 8e6aed48d30fd7823dc8264587fb383dc43509b1
semgraph/stage2/pilot_auto.py 2e18e7427927edabc7e868cf32376b265a6410fc
semgraph/stage2/protocol_file.json ce516fa0b24f2b57ccbbfab1b01fef84e0181efc
semgraph/stage2/protocol_n3.json 2ec6a0f420720fba5c86b59984f4fd6c0cd03c54
semgraph/stage2/rewire.py 73622939705eaec89fbfbf0055275a18ff05f2e0
semgraph/stage2/split_checks.py 6a26abc9d61d6b1ebc1f47e9acd3c6579bf0fee0
semgraph/stage2/teacher/__init__.py 13095f336788a76229d3f908f5eb3a7c408b43ff
semgraph/stage2/teacher/arms.py ee3dd7abaaa5ec8ea4afd353b1b5ad5b16db6a67
semgraph/stage2/teacher/audit.py 7a904c7daddcf2ad6176dae13787f0fdd525baa8
semgraph/stage2/teacher/candidates.py 4e52009e2058c67c9fe9823f2c705a571048b056
semgraph/stage2/teacher/llm.py 6e7198252385ed5234a0cb3861f80d5af98b04fb
semgraph/stage2/teacher/n3data.py 3d12f15acba55d53ab3de527e4c624f6e7ce4a11
semgraph/stage2/teacher/rules.py 7428eb5697af63100de4da07cec678e70b190394
semgraph/stage2/teacher/schema.py a6402de46ae650a6fc900e702113101fdb15ac0b
semgraph/stage2/teacher/targets.py bc828bd6ec001396882772f21ac100ca892ae4fb
semgraph/stage2/teacher/tuning.py ab30ffe5f03519f89227a6a561bc15b62f11b044
semgraph/stage2/train.py 9f33d99e9824368b2237b2600355d4c316f436e7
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
export BATCH=256 SEEDS=1,2,3 RUN=real-line-max
export DEVICE=${DEVICE:-auto} WORKERS=${WORKERS:-auto}
task=${1:-}
case "$task" in
    check) exec bash docker/stage2_n3f_context.sh check ;;
    bench|contracts|lines) ;;
    *) echo 'Usage: bash run.sh check|bench|contracts|lines' >&2; exit 2 ;;
esac
exec 8>.runner.lock
flock -n 8 || { echo "A context job is already running. Check the logs in $PWD." >&2; exit 1; }
log="$PWD/$task.log"
if [[ -s $log ]]; then mv "$log" "$log.$(date +%s).$$"; fi
nohup bash docker/stage2_n3f_context.sh "$task" </dev/null >"$log" 2>&1 &
pid=$!
echo "N3F_CONTEXT_BACKGROUND pid=$pid log=$log"
exec 8>&-
tail --pid="$pid" -n 35 -F "$log"
wait "$pid"
'''


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def git_blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def download(sha, token):
    opener = urllib.request.build_opener(NoRedirect)
    headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github.raw+json",
               "User-Agent": "b2r-context-installer"}
    for attempt in range(5):
        try:
            req = urllib.request.Request(API + sha, headers=headers)
            with opener.open(req, timeout=60) as reply:
                data = reply.read()
            if git_blob(data) != sha:
                raise ValueError("GitHub blob digest mismatch")
            return data
        except (OSError, http.client.HTTPException, ValueError) as exc:
            if isinstance(exc, urllib.error.HTTPError) and exc.code in (401, 403, 404):
                raise SystemExit(f"GitHub HTTP {exc.code}, check Contents read permission and API quota") from None
            if attempt == 4:
                raise SystemExit(f"Cannot verify GitHub blob {sha} ({type(exc).__name__})") from None
            print("N3F_API_RETRY", attempt + 1, sha, type(exc).__name__, flush=True)
            time.sleep(2 ** attempt)


def verify(dest):
    for rel, sha in PINS.items():
        p = dest / rel
        if not p.is_file() or p.is_symlink() or git_blob(p.read_bytes()) != sha:
            raise SystemExit(f"Missing or changed context file {p}")
    if (dest / "run.sh").read_text() != RUN:
        raise SystemExit("Changed context launcher")
    print(f"N3F_CONTEXT_API_VERIFIED files={len(PINS)} path={dest}", flush=True)


def install(root, sources, token):
    root = root.resolve(strict=True)
    dest = root / "n3f-context"
    if dest.exists():
        if dest.is_symlink() or not (dest / "verify.py").is_file() or (dest / "verify.py").read_bytes() != Path(__file__).read_bytes():
            raise SystemExit(f"Existing directory belongs to another version. No change made to {dest}.")
        verify(dest)
        return
    with tempfile.TemporaryDirectory(dir=root, prefix=".context-install-") as tmp:
        stage = Path(tmp) / "new"
        stage.mkdir()
        fetched = 0
        for rel, sha in PINS.items():
            target = stage / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            for base in sources:
                old = base / rel
                if old.is_file() and old.stat().st_size < 8 * 2**20:
                    data = old.read_bytes()
                    if git_blob(data) == sha:
                        break
            else:
                if not token:
                    raise SystemExit(f"No token for {rel}, installation cancelled")
                print("N3F_API_DOWNLOAD", rel, flush=True)
                data = download(sha, token)
                fetched += 1
            target.write_bytes(data)
        (stage / "run.sh").write_text(RUN)
        shutil.copyfile(__file__, stage / "verify.py")
        verify(stage)
        stage.rename(dest)
    print(f"N3F_CONTEXT_INSTALLED {dest} fetched={fetched} reused={len(PINS)-fetched}")


def main():
    os.umask(0o077)
    if sys.argv[1:] == ["--verify"]:
        verify(Path(__file__).resolve().parent)
        return
    if sys.argv[1:]:
        raise SystemExit("Expected no arguments or --verify")
    root = Path(os.environ.get("N3F_PARENT", "/root/autodl-tmp"))
    sources = [root / "n3f-max-2cafb28", root / "n3f-confirm-96c9acf", root / "n3f"]
    if os.environ.get("N3F_SOURCE"):
        sources.insert(0, Path(os.environ["N3F_SOURCE"]))
    token = getpass.getpass("GitHub token (read-only): ") if sys.stdin.isatty() else sys.stdin.readline().strip()
    install(root, sources, token)


if __name__ == "__main__":
    main()
