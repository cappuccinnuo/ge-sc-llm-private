#!/usr/bin/env python3
"""Fetch a pinned Stage 2 runtime directly from GitHub, without an existing Git clone.

python -u stage2_raw.py             # download only
python -u stage2_raw.py --extract   # also run CPU extraction with the migrated build prefix
python -u stage2_raw.py --dgl       # only fetch and run the verified DGL installer

Re-run after an interruption to reuse verified files. The result is a versioned
source directory for running the experiments. Existing Git worktrees are left
alone. Run the same launcher there for later steps, e.g. bash docker/stage2-autodl.sh stores.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote

REPO = "cappuccinnuo/ge-sc-llm-private"
REV = "bdfc5c8201faa4cb9572005f2ca64e935c5f2f4a"
LAUNCHER = "docker/stage2-autodl.sh"
# The training venv is independent of the pinned CPU extraction checkout.
DGL_REV = "c290e11b1e6bb306c790c7b3a80c040fb2ebfca4"
DGL_BLOB = "e746ac3334a472506d8a210065d5cacae7bb8c6f"
DGL_SHA256 = "addf55762571c681c5b68119454b6f7bbb759cd070d02a2c3da051e2bce0a192"
DGL_PATH = "docker/stage2_dgl.py"

# SHA-256, mode and path of each runtime file at REV. No model or graph payloads.
FILES = """
43569ab3c59344c2a80be1f30b07d283a2b817c5eae46c0eece4b0899c95b25a 644 docker/b2r-autodl.sh
3f717144afe5aa6eb4557e5b644077831a320b0015a68e30d890870c1261f1b4 644 docker/check_env.py
ea6310a81c86ed6c046fe343617234b1eb1d06386d9262e4217744faa58c77b0 644 docker/stage2-4090.sh
ff5cf60eccd6b94fc179d0f1767261fb8d924801335f673faaf3462cecbd59cf 755 docker/stage2-autodl.sh
bf60bee754956d6860fa4685dccb1ccfbe7b63bd0f4b00e3c99f0677a309a478 644 hcg/__init__.py
3b5d25b0c8795ae95826a063ddc4548e879844ed775529c13966ada86ff17b35 644 hcg/compiled/__init__.py
ca5b22d92a8c0dda604c63ad969ef8c8bfbe17e697cadf1e53c2db7d83d1a9aa 644 hcg/compiled/build.py
9b59ecb802340fc8d93424b84ef0dde2f308f6ddb36635ba0e718d2d567e7e03 644 hcg/compiled/check.py
4daadd7d39109b7673608509d7160b89db0140d0aea164fd2e98bf250c8baf2a 644 hcg/compiled/flatten.py
c604d2f348a9f0941828a45c57a62cce21bb060ee2182dc862f4c2982da396de 644 hcg/compiled/manual.py
a36cf1d8fb054c1b2f056f78406ed1353c73aa895fdb194163b4134ab3f53875 644 hcg/compiled/pragma.py
1ed2f5b4accf814cedd8c54d7bb9e4eaa64b7413afc909618200f20cafdc4a56 644 hcg/compiled/repair.py
e52726824e902d1ce51ac791f29ac8374283e53f38e4ce3d2b119d880eb9d8b8 644 hcg/compiled/report.py
cad9f8ce8b3a22073f183df3017eff579c7a8db04a4c7e0453c70ecffe8d2801 644 hcg/compiled/solidity.py
60822970b84f7b445be1b8f7c5b99eb240cdec244ec5337711f35d71a4406b85 644 hcg/compiled/sources.py
cfb8dcb52a4c267ca87f8b4699fcca11221af80c294285f2683012ddf77bdba7 644 hcg/compiled/worker.py
e107e12a39e7274ac1895b477258cecf3c83612b2b781c62dbe23ecbd1e6d776 644 hcg/datasets/__init__.py
c1f2c5feedec0612caa5ea0e8533f937317214d32946712f67bebe440ffa8f9f 644 hcg/datasets/dataset_b2r.json
9ca8d22e4df6bdd8c77cda0bff7b59ea45520c074beae6ac1ff1cfe6816ac582 644 hcg/datasets/dataset_b2r_compiled.json
9a82281f5a3f4cfb54c138d5f6185fa4b7d5c603bde10d06cf14f604058ad007 644 hcg/datasets/registry.py
0532da6b4629dc119b55fb6a572e43605abe4cb3199b05e6568f5ac576e3245d 644 hcg/labels/__init__.py
438dab8f79fc10dc1c08f6a4d6caebb47b4ba46bfec90ca4e61b470e732ac5f3 644 hcg/labels/projection.py
ff672933755d129e022a4b60bf19fe562b5dbc7bf7bf04ba848cf4c52dd8b2c8 644 hcg/sources/__init__.py
23f9700d950c02861e94a652fc3b59af0fa361d61723b758d289832b711921ca 644 hcg/sources/annotations.py
fe625ba4c9f086cb017ea8d7df7e700cb71d1f067a1e15638da2d16f4d26ba6b 644 hcg/sources/composition.py
5e34a6d609cc16366df6c2c5149e774784ac112755275fad2b5a4fe99a83522a 644 hcg/sources/english_paths.py
2b7a8c9e65f20e467e63804869231a3bfb6b148567b38b33138f9311a1787bce 644 hcg/sources/models.py
0cf9fc6d16a035f0b08a9d744ec1992c57116920289fc7bc07824db2054feae7 644 hcg/sources/repos.py
f022b5cd6be5c4c8fb629639d1965eb01bcc7a6fae9f795c3c8de51eed1ffd13 644 mandohgt/__init__.py
4cc5bfce2c907091a29f5438e96bafad4a364ac542115867cec903e63f2fb37c 644 mandohgt/__main__.py
cfbc89b5845693c0bfac16bf22568ea591fc25629b7f59b790177b69d3c2aecb 644 mandohgt/b2r_folds.py
241123d62eb69823011dc2a0296970ace79aa1d240759587674966ac8adaf55a 644 mandohgt/b2r_parser.py
409f0fae92d1a364450a5cafb73ddfde4058ba6057cb0008c474e07d54211a48 644 mandohgt/b2r_splits.py
0969b2ca91bb6710dbe7d1fd0d32538573901e0fcf6d8e59e30c025d7569824d 644 mandohgt/batching.py
9b7d6e0d3a2710db18713b26076c66b6c32c5b0af402dc71c1ee1cd6eebc1a52 644 mandohgt/compat.py
831926284fd255d47075abe545238ec24db413dec168d7bdec480ea9693d16d9 644 mandohgt/config.py
b8a0ab934af86b3074d7ba0cb76694854527a8c2bbbaac22124b93712bb4c806 644 mandohgt/crosscheck.py
4e0d3250705b951d9480e5e5190f156f1598548c2cc6e3ae61f4949e07d8b455 644 mandohgt/dataset_b.py
228671b93685edb43875302176fdac22d069c39f43f803fa801895c144f83669 755 mandohgt/env/setup.sh
0e6b8104ae5bbaafdbebf1e8943947cd7d3e662465d711f745365d96a33451b6 644 mandohgt/graphs.py
c6a10cbb2ebf15ffac6ab8e54363dccf45bc899e7f2d51ee69dd7c0a76aa94e0 644 mandohgt/models.py
77d9e14488df785448b1672e63a34bc79143b51f251074cf4be0dac1056a482b 644 mandohgt/schedule.py
9cdd0a44d30eadea5ce77c7fb24a37a8c94da3ea54e64478d6e8d47c52fc1ff3 644 mandohgt/solc_releases.py
d2efc44020d6ab2e19da5fbeb67c92125820cb9f9d9733f6597d181960aa1260 644 mandohgt/sources.py
4d5f753474115433c45a002ab08c262e6c5059b8b643a4ae68cce413b050f022 644 mandohgt/splits.py
38f99755b878d573bf914ae818954792cca097cf4aa90f959ecb6a6d7b018e33 644 mandohgt/training.py
8ea485d74344f22355514b19d2227f409cb9498420e513125c259c12d9c9017f 644 mandohgt/upstream/LICENSE
9f2b9ef875bc6b2d123855a6d153716d07d0f4c335adf89946d41bf66fd0d7e6 644 mandohgt/upstream/README.md
024e664e214259155cfc7f9b69fa12d96b8c459197c1f5ce06fc7d76f5d0ef99 644 mandohgt/upstream/UPSTREAM.md
7a18dc5b3a2389cfef2ef9c77f0a67fa9d1771bb127a155a4ff6f84d694a8083 644 mandohgt/upstream/auto_version_solc.py
c8e0945bf26e28aef994eff93131d733c282e005b247633a5957fe331eb11146 644 mandohgt/upstream/experiments/graph_classification.py
c1eb4ea3972772c7a9444c7b779aa62219a44c59273cb3905248b00c1316d33d 644 mandohgt/upstream/experiments/node_classification.py
7ca7808b588e8f6b83ee5cf63ba0087470008a4632d12c4568c94c9324db8cbb 644 mandohgt/upstream/graph_classifier.py
148020e5bbc21c5157a240ea85011ac672603383c11e08e0c2c7e0188ca036ee 644 mandohgt/upstream/node_classifier.py
27905bc08a96ee8f32a909c3956a66e83c39a5c86b4b7fe8d84417e0cc928bf3 644 mandohgt/upstream/process_graphs/byte_code_control_flow_graph_generator.py
33aeb203301cab65a535d758bd3f119115f0578baaabe540e8d689e34a124adf 644 mandohgt/upstream/process_graphs/call_graph_generator.py
3770fcbb20c5ffb55462695b21607b3015d77f6d68ff296d4f1ace202205faf9 644 mandohgt/upstream/process_graphs/combination_call_graph_and_control_flow_graph_helper.py
88604d453a434dca99c7c6bb3fced987e98ebf709f9a5c2c41336792f3aba0d3 644 mandohgt/upstream/process_graphs/control_flow_graph_generator.py
9093258d999bb98e733f9b02ffc9e7711abbe33a7e4d1c9f8d5693f21b871124 644 mandohgt/upstream/process_graphs/dgl_graph_generator.py
3afcb0d1c7d533ee53be5a73a9dc640237e74f203d263c70392143ca4f29e242 644 mandohgt/upstream/process_graphs/solidifi_reader.py
01c529ab550f7e76e1ecbafee8ce013e3b89be2aabf9b37fd56b547a3c69f1fd 644 mandohgt/upstream/requirements.txt
7e5abaa722dc96d21fe5d48c84dcc2dbf5f1f1f51821f9d2a3930c128883730e 644 mandohgt/upstream/sco_models/dataloader.py
7a97de5b7ee933a62e4c8c01f2cd4cb5b9d2fdecc9caa1fc5c5bcc53dc2864ff 644 mandohgt/upstream/sco_models/graph_utils.py
caad248da41bb782825ee4ae29c44061c605305a2d39ae9579a242065adcb0c8 644 mandohgt/upstream/sco_models/model_hgt.py
be665c3604c5a9571f29f0f1a34fc5d4ee53245ac86066f457697dd167e47942 644 mandohgt/upstream/sco_models/opcodes.py
905ea8effcc525830222e295ea519ac0283b9004ec6f36da188085d13187f36f 644 mandohgt/upstream/sco_models/utils.py
6c2677c59571cce8e40071193984840336c04f673d8ac0d42ead636579836712 644 mandohgt/upstream/sco_models/visualization.py
8498023389216fcf5ed52c84aae2662da0654ff269a8168fdd26451eb7aa1da4 644 mandohgt/upstream/visualize.py
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 644 semgraph/__init__.py
3d851c61cc700dba2ffb2f182fd6d33d5819cb59da00194187b509e17aadc18e 644 semgraph/__main__.py
ae3da5e0e906c1651588cc18d911561a8e3f06aedea60c584bb7ad59f19e5493 644 semgraph/analysis.py
0f59b7a5ffc0d64c0a05f965d844f7e4252734beb07196f56234f3bcd638f990 644 semgraph/b2r_build.py
9ac3e9c3ff2168ccc060a0bcb08c624d52bce497ca87d27d907846a84e2280dc 644 semgraph/b2r_contract.py
fdac6c617288c188bf36fb4d5bcea505d1ac32d70aba7043ea82519ae08cff8e 644 semgraph/b2r_experiments.json
3165f6f88f7e475a2e99c29c8b5239ef101c75675a7d5c3eb6ca86390e9e6944 644 semgraph/b2r_line.py
36ebf8c8a477188cc377ed00831b0e38a3e80532b709a80fb8bee919b9d441dc 644 semgraph/build.py
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 644 semgraph/extract/__init__.py
076c7e280b93d2fd587c9051b2dc0770361bffeb2b8da98030b26ead9ee576e5 644 semgraph/extract/facts.py
2c88f7eb575a85be35344ef7b03f9ef8d2488cd63f7f1cfae626e5ea62da2668 644 semgraph/extract/matching.py
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 644 semgraph/layers/__init__.py
22cab9e0a8abed868138d687bdcd7660f886cd363b02c52c2ad4720cd425b046 644 semgraph/layers/corrections.py
09ee00e6404cd87be591e509164feac4560e31d54f35e736a5c94dfec8ca7ca2 644 semgraph/layers/dependence.py
231e829cda6e8e085f7e4922ccce93f484817bdd932b8d1eaa59303938f13235 644 semgraph/layers/exceptions.py
3732ba73a75b306c9feb4c0c3c4e2dfa8ed53f7d866f43ff6e8cac2147ebaf66 644 semgraph/layers/icfg.py
f7e53fbe9776f97c0f9186ca89dbdfd8f4a046ad22206c8ab1616e9c42d7c11f 644 semgraph/layers/storage.py
ca8fdbd38d7dbb9f5354fd54a6fbe660d9aaf788bed9bc156d2687234d6bfc6f 644 semgraph/layers/variants.py
abb507ac3b1f140810bea141d4ee01dc59fbb1e7bb3179f52721fbdfc0e21ddd 644 semgraph/reference/b2r-line-strict.json
366d30fed872ec2d385da896f3f59cd9cd588e3d26df96d2192db164b9c514dc 644 semgraph/stage2/__init__.py
b602b9b18c7023b32803af193b3a288ba45c29f98257731320726cbcc43fb966 644 semgraph/stage2/__main__.py
6a32e56466d22e2e5b5eb3cd03970fd2463facdb6f35303d68ae633742a4aaa5 644 semgraph/stage2/data.py
31c194d2de3a14ca5fc672623918d464b04c880656cd574452321aa813e8c24b 644 semgraph/stage2/device.py
39b0e7b27f88df2d058c7db81e21a263ca88c0ff5fcc8c20b81e0a521fe395cc 644 semgraph/stage2/edges.py
63cda7e85bb52cb47d630603e2e9563f1ee0ba33431fef17436399031122e6e7 644 semgraph/stage2/extract.py
a170572b2f5580014531340a1a394156155113582feaec0e1ea1d0577e48dc66 644 semgraph/stage2/features.py
f308bfe9d5496efeca36324686bfd6be567fd33b901fc852ee0d3976eee8c131 644 semgraph/stage2/local.py
8d76132aa440b1b19f424bad95f123635b124b36b91463764b08b25c2b034f25 644 semgraph/stage2/losses.py
29bf6ad30ea68031f8cd6173c899eef5bff1e982705f467f7aaf38fa1e49f48d 644 semgraph/stage2/metrics.py
a0a08abbbe37ffc1e9e89391b19eed61e3dd60cff1f45e6fe98b375529bb9ed1 644 semgraph/stage2/model.py
c9d708d09988ab5220bb21ea2ae52780fabd10eb50401e95962677854e178b62 644 semgraph/stage2/models.py
c0b34e66bf8b6c3d33f158150b055835a386d5562d379679cc79df4ab96fdd88 644 semgraph/stage2/n1.py
843b5af414a45e63ad076125589e118806ac14e3a6580cad20a26cfae4bbdf2a 644 semgraph/stage2/n2.py
b498bfc6174ace7518434ed8a48797db03fe3af6eefbe18d24bcd653d82d9bab 644 semgraph/stage2/normalize.py
c8b62a6a7338bbd29d4afaf972daa7c2739704f066dd5e0cd4728e4a044f44c1 644 semgraph/stage2/teacher/__init__.py
8036eca73ed0a8178ad42c8ee6bce058ec1357c45fcd58d6356b27a1b58dc1ac 644 semgraph/stage2/teacher/arms.py
0a338b39e8ce1967ade3087d0e2d2fd26ddc18c4d0bb261fd47790ded2a50543 644 semgraph/stage2/teacher/audit.py
89c1d28f120ccb7c5509416aacfceeed3c5498df949c2d707e94aab52848652f 644 semgraph/stage2/teacher/candidates.py
1747234388adb420e323e41879d3096b7b4b1d59cf77211824c33dbd4551efa8 644 semgraph/stage2/teacher/cli.py
e18aed2f6572634092f21cd6b727c84bd1923aad1a7bd488e11fbc5d7e528aa5 644 semgraph/stage2/teacher/ctx.py
4d9066aa91982a207d9d213b71d3e1f823bb07707e917e0eafac5f459001a854 644 semgraph/stage2/teacher/llm.py
9c7ef4df0bf2faa13268877d163dde92deed047ac9fc143ff794a0ea8c920365 644 semgraph/stage2/teacher/rules.py
8f323ce5300129ff2e258e3e8880e608ccbfd96a06e6ac0eb0d2eebfc355b8cc 644 semgraph/stage2/teacher/schema.py
8953310e8dfdc86899bd4ba13706b8997351510c2d2235d107b9ceea2d857378 644 semgraph/stage2/teacher/targets.py
830ca7c5a7f9a8f6f1546ddfc9ca201208cd4c70b28aa050a36b122e00b053fb 644 semgraph/stage2/train.py
"""


def manifest():
    result = {}
    for line in FILES.strip().splitlines():
        digest, mode, name = line.split(" ", 2)
        if name in result or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Invalid path in manifest")
        result[name] = (digest, int(mode, 8))
    return result


def matches(path, digest):
    return path.is_file() and not path.is_symlink() and sha256(path.read_bytes()).hexdigest() == digest


def download(name, path, digest, *, revision=REV, blob=None):
    raw = f"https://raw.githubusercontent.com/{REPO}/{revision}/{quote(name)}"
    api = f"https://api.github.com/repos/{REPO}/contents/{quote(name)}?ref={revision}"
    # Save the public API quota for failed Raw downloads when preparing many files.
    # The one-file installer can use the Git blob API immediately, even on a blocked Raw route.
    if blob:
        direct = f"https://api.github.com/repos/{REPO}/git/blobs/{blob}"
        routes = [("blob", direct), ("raw", raw), ("contents", api), ("raw", raw), ("blob", direct)]
    else:
        routes = [("raw", raw), ("contents", api), ("raw", raw), ("contents", api), ("raw", raw)]
    for attempt, (route, url) in enumerate(routes, 1):
        if attempt > 2:
            time.sleep(attempt - 2)
        # Bound stalls while allowing slow but progressing transfers of the large dataset manifests.
        command = ["curl", "-q", "--proto", "=https", "--proto-redir", "=https", "--http1.1", "-fsSL",
                   "--connect-timeout", "6", "--speed-limit", "1", "--speed-time", "8",
                   "--max-time", "15" if blob else "120", "--output", str(path)]
        if route != "raw":
            command.extend(["-H", "Accept: application/vnd.github.raw+json"])
        proc = subprocess.run(command + [url], stderr=subprocess.PIPE, text=True)
        if proc.returncode == 0 and matches(path, digest):
            return route
        reason = proc.stderr.strip()[:240] or "SHA-256 mismatch"
        state = "RETRY" if attempt < len(routes) else "FAILED"
        print(f"{state} {name} {route} ({attempt}/{len(routes)}) {reason}", flush=True)
    raise RuntimeError(f"Download failed for {name}. Re-run the same command to resume.")


def run_dgl(home):
    """Install from the independently pinned script without waiting on an extraction job."""
    cache = home / ".stage2-dgl-cache"
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = cache / ("stage2_dgl-" + DGL_REV[:12] + ".py")
    route = "cache"
    if not matches(target, DGL_SHA256):
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as tmp:
            path = Path(tmp.name)
        try:
            for local in (Path(__file__).resolve().with_name("stage2_dgl.py"),
                          home.parent / "stage2_dgl.py", Path.cwd() / "stage2_dgl.py"):
                if matches(local, DGL_SHA256):
                    path.write_bytes(local.read_bytes())
                    route = "local"
                    break
            else:
                route = download(DGL_PATH, path, DGL_SHA256, revision=DGL_REV, blob=DGL_BLOB)
            if not matches(path, DGL_SHA256):
                raise RuntimeError("Installer digest mismatch")
            path.replace(target)
        finally:
            path.unlink(missing_ok=True)
    print(f"DGL_INSTALLER verified {target} ({route})", flush=True)
    return subprocess.call([sys.executable, "-u", str(target)], env=dict(os.environ, B2R_HOME=str(home)))


def fetch(home, partial, name, digest, mode):
    target = partial / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if matches(target, digest):
        target.chmod(mode)
        return "cached"
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        for clone in ("semgraph-stage2-git", "semgraph-stage2-online", "semgraph-stage1", "semgraph-4090"):
            source = home / clone / name
            if matches(source, digest):
                path.write_bytes(source.read_bytes())
                origin = "local"
                break
        else:
            origin = download(name, path, digest)
        if not matches(path, digest):
            raise RuntimeError(f"File changed while fetching {name}")
        path.chmod(mode)
        path.replace(target)
        return origin
    finally:
        path.unlink(missing_ok=True)


def prepare(home):
    files = manifest()
    root = home / ("semgraph-stage2-raw-" + REV[:12])
    partial = home / ("." + root.name + ".partial")
    if root.is_symlink() or partial.is_symlink():
        raise RuntimeError("Refusing to replace a symlink")
    if root.exists():
        changed = [name for name, (digest, _) in files.items() if not matches(root / name, digest)]
        if changed:
            raise RuntimeError(f"Existing runtime changed at {changed[0]}. Local edits preserved.")
        print("REUSE", root, flush=True)
        return root
    partial.mkdir(mode=0o700, exist_ok=True)
    print(f"GitHub Raw {REV[:12]} | {len(files)} files | {root}", flush=True)
    # Try one required file before opening several connections on a failing link.
    first = fetch(home, partial, LAUNCHER, *files[LAUNCHER])
    print(f"RAW 1/{len(files)} verified {LAUNCHER} ({first})", flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = {pool.submit(fetch, home, partial, n, *info): n for n, info in files.items() if n != LAUNCHER}
        try:
            for i, done in enumerate(as_completed(tasks), 2):
                origin = done.result()
                print(f"RAW {i}/{len(files)} verified {tasks[done]} ({origin})", flush=True)
        except BaseException:
            for job in tasks:
                job.cancel()
            raise
    partial.rename(root)
    return root


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    actions = ap.add_mutually_exclusive_group()
    actions.add_argument("--dgl", action="store_true", help="only fetch and run the pinned training installer")
    actions.add_argument("--extract", action="store_true", help="run CPU extraction after download")
    args = ap.parse_args()
    home = Path(os.environ.get("B2R_HOME", "/root/autodl-tmp/b2r4090")).resolve(strict=not args.dgl)
    if args.dgl:
        return run_dgl(home)
    with (home / ".stage2-raw.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("ALREADY_RUNNING", flush=True)
            return 0
        root = prepare(home)
        print("RAW_READY", REV, root, flush=True)
        if args.extract:
            env = dict(os.environ, B2R_HOME=str(home), CUDA_VISIBLE_DEVICES="-1")
            print("EXTRACT_START", flush=True)
            return subprocess.call(["bash", LAUNCHER, "extract"], cwd=root, env=env)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError) as error:
        print("STOPPED", error, file=sys.stderr)
        sys.exit(1)
