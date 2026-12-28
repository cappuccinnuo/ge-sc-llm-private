"""Install or reuse the DGL graph runtime for SemGraph Stage 2 on Linux.

Run this file with the image Python. A new installation lives in the training
venv, alongside the already installed PyTorch. The build prefix is independent.
"""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

PACKAGE = "dgl-2.4.0.th24.cu124-py312_0.tar.bz2"
SHA256 = "0267a1a7cfb7fa1dde5cd5a2e378427ee002288318fbbf26332f63afa8c867a8"
SOURCES = (
    "https://conda.anaconda.org/dglteam/label/th24_cu124/linux-64/",
    "https://api.anaconda.org/download/dglteam/dgl/2.4.0.th24.cu124/linux-64/",
)
INDEXES = (
    "https://mirrors.tuna.tsinghua.edu.cn/pypi/web/simple",
    "https://mirrors.ustc.edu.cn/pypi/simple",
    "https://pypi.org/simple",
)
CORE = ("numpy>=1.26,<2", "scipy>=1.11,<1.16", "networkx>=3,<4",
        "psutil", "pydantic>=2,<3", "requests", "tqdm", "packaging", "pyyaml", "pandas>=2.1,<3")
EXTRAS = ("scikit-learn>=1.4,<1.7", "transformers==4.46.3", "tokenizers==0.20.3")
MARKER = ".semgraph-core.json"


def graph_test(torch, dgl, device):
    """Check both HGT message paths and their gradients against pure PyTorch."""
    import dgl.function as fn
    from dgl.nn.functional import edge_softmax

    graph = dgl.heterograph({("u", "rel", "v"): ([0, 1, 2], [0, 0, 1])}).to(device)
    ids = {"u": torch.arange(2, device=device), "v": torch.arange(1, device=device)}
    sub = dgl.node_subgraph(graph, ids)["rel"]
    torch.testing.assert_close(sub.in_degrees().cpu(), torch.tensor([2]))
    for attributed in (False, True):
        with sub.local_scope():
            k, q, v, r = [torch.tensor(x, device=device, dtype=torch.float32).view(-1, 2, 2)
                          .requires_grad_() for x in ([1, 0, 0, 1, 0, 1, 1, 0], [0.4, 0.6, 0.7, 0.3],
                                                      [2, 1, 0, 2, 4, 0, 3, 1], [1, 2, 0, 1, 3, 1, 2, 3])]
            sub.srcdata["k"], sub.srcdata["v"], sub.dstdata["q"] = k, v, q
            sub.apply_edges(fn.v_dot_u("q", "k", "t"))
            src, _ = sub.edges(order="eid")
            a = edge_softmax(sub, sub.edata["t"].sum(-1), norm_by="dst")
            sub.edata["a"] = a.unsqueeze(-1)
            if attributed:
                sub.edata["r"] = r[src]
                sub.apply_edges(lambda e: {"m": (e.src["v"] + e.data["r"]) * e.data["a"]})
                message = fn.copy_e("m", "m")
            else:
                message = fn.u_mul_e("v", "a", "m")
            sub.update_all(message, fn.sum("m", "out"))
            result = sub.dstdata["out"]
            weights = (k * q).sum(-1).softmax(0).unsqueeze(-1)
            ref = ((v + r if attributed else v) * weights).sum(0, keepdim=True)
            args = (k, q, v, r) if attributed else (k, q, v)
            got = torch.autograd.grad(result.square().sum(), args)
            expected = torch.autograd.grad(ref.square().sum(), args)
            for x, y in zip((result,) + got, (ref,) + expected):
                torch.testing.assert_close(x, y, rtol=1e-4, atol=2e-5)


def probe(require_gpu, request, expected=None):
    import torch
    import dgl

    root = Path(dgl.__file__).resolve().parent
    if expected and root != Path(expected).resolve():
        raise RuntimeError(f"DGL resolved to {root}, expected {expected}")
    print(f"torch {torch.__version__} CUDA {torch.version.cuda} DGL {dgl.__version__} {root}", flush=True)
    graph_test(torch, dgl, "cpu")
    print("DGL_CPU_OK forward + backward", flush=True)
    if not torch.cuda.is_available():
        if require_gpu or request != "auto":
            raise RuntimeError("No CUDA device visible to PyTorch. Check the instance mode and CUDA_VISIBLE_DEVICES.")
        print("GPU_PENDING no GPU visible. Reuse this environment when the GPU is enabled.")
        return
    indices = range(torch.cuda.device_count()) if request == "auto" else [int(request.split(":")[-1])]
    candidates, errors = [], []
    for i in indices:
        try:
            free, _ = torch.cuda.mem_get_info(i)
            candidates.append((-free, i))
        except Exception as exc:
            errors.append(f"cuda:{i} memory query {exc}")
    for _, i in sorted(candidates):
        try:
            torch.cuda.set_device(i)
            arch = "".join(map(str, torch.cuda.get_device_capability(i)))
            card = f"cuda:{i} {torch.cuda.get_device_name(i)} sm_{arch}"
            print("Testing", card, flush=True)
            x = torch.ones((32, 32), device=f"cuda:{i}")
            torch.testing.assert_close((x @ x).cpu(), torch.full((32, 32), 32.0))
            graph_test(torch, dgl, f"cuda:{i}")
            torch.cuda.synchronize(i)
            print("DGL_GPU_OK", card, "forward + backward")
            return
        except Exception as exc:
            errors.append(f"cuda:{i} {exc}")
    raise RuntimeError("GPU test failed. " + " | ".join(errors))


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download(cache):
    """Resume a partial HTTPS transfer, authenticate it before extracting anything."""
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / PACKAGE
    part = cache / (PACKAGE + ".part")
    if archive.is_file() and sha256(archive) == SHA256:
        print("Reusing verified", archive, flush=True)
        return archive
    for base in SOURCES * 2:
        size = part.stat().st_size if part.exists() else 0
        print(f"Downloading {base}{PACKAGE} from byte {size}", flush=True)
        cmd = ["curl", "-q", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https",
               "--connect-timeout", "12", "--speed-limit", "512", "--speed-time", "20", "--max-time", "1200",
               "--continue-at", "-", "--output", str(part), base + PACKAGE]
        rc = subprocess.run(cmd).returncode
        if part.exists() and sha256(part) == SHA256:
            part.replace(archive)
            print("Verified SHA256", SHA256, flush=True)
            return archive
        if rc in (0, 33, 36):
            print("Unverified archive or unsupported range, retrying from zero.", flush=True)
            part.unlink(missing_ok=True)
        time.sleep(1)
    raise RuntimeError(f"Cannot verify {PACKAGE}. Rerun the same command to resume.")


def unpack(archive, stage):
    """Keep the DGL Python core and libdgl, exclude optional torch-ABI-specific plugins."""
    prefix = PurePosixPath("lib/python3.12/site-packages/dgl")
    root = stage / "dgl"
    with tarfile.open(archive, "r|bz2", bufsize=1024 * 1024) as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            if not member.isfile() or ".." in path.parts or not path.is_relative_to(prefix):
                continue
            rel = path.relative_to(prefix)
            if rel.suffix != ".py" and str(rel) not in {
                    "libdgl.so", "_ffi/_cy3/core.cpython-312-x86_64-linux-gnu.so"}:
                continue
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(member) as inp, dest.open("xb") as out:
                shutil.copyfileobj(inp, out, length=1024 * 1024)
    for item in ("__init__.py", "libdgl.so"):
        if not (root / item).is_file():
            raise RuntimeError(f"Missing {item} in DGL package")
    (root / MARKER).write_text(json.dumps({"source": PACKAGE, "sha256": SHA256, "scope": "graph core"}))
    return root


def child_env(prefix):
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME", "DGL_LIBRARY_PATH"}}
    env.update(PYTHONNOUSERSITE="1", DGLBACKEND="pytorch", OMP_NUM_THREADS="1",
               OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", NVIDIA_TF32_OVERRIDE="0",
               TORCH_ALLOW_TF32_CUBLAS_OVERRIDE="0", PIP_CONFIG_FILE=os.devnull)
    env["PATH"] = str(prefix / "bin") + os.pathsep + env["PATH"]
    libs = [str(prefix / "lib")] + [str(p) for p in prefix.glob("lib/python3.*/site-packages/nvidia/*/lib")]
    env["LD_LIBRARY_PATH"] = os.pathsep.join(libs + ([env["LD_LIBRARY_PATH"]] if env.get("LD_LIBRARY_PATH") else []))
    return env


def pip_install(python, env, requirements):
    indexes = INDEXES
    preferred = env.get("STAGE2_PYPI")
    if preferred:
        if not preferred.startswith("https://"):
            raise ValueError("STAGE2_PYPI requires https")
        indexes = (preferred,) + tuple(s for s in indexes if s != preferred)
    for index in indexes:
        print("Checking dependencies using", index, flush=True)
        cmd = [python, "-m", "pip", "--isolated", "--disable-pip-version-check", "install",
               "--retries", "1", "--timeout", "18", "--only-binary=:all:", "--index-url", index, *requirements]
        if subprocess.run(cmd, env=env).returncode == 0:
            return
    raise RuntimeError("pip installation failed on all indexes. Set STAGE2_PYPI to another HTTPS index.")


INSPECT = """
import importlib.util as u, json, sys, sysconfig
import torch
spec = u.find_spec('dgl')
print(json.dumps(dict(torch=torch.__version__, cuda=torch.version.cuda,
                      python=list(sys.version_info[:2]), purelib=sysconfig.get_path('purelib'),
                      venv=sys.prefix!=sys.base_prefix, prefix=sys.prefix, dgl=spec.origin if spec else None)))
"""


def inspect_python(python, env):
    return json.loads(subprocess.check_output([python, "-c", INSPECT], env=env, text=True).splitlines()[-1])


def new_runtime_allowed(info, prefix):
    if not info["venv"] or Path(info["prefix"]).resolve() != prefix or not (prefix / "pyvenv.cfg").is_file():
        raise RuntimeError("Set STAGE2_TRAIN_PREFIX to a dedicated venv. The base image is left untouched.")
    if (platform.system(), platform.machine(), info["python"], info["torch"].split("+")[0], info["cuda"]) != (
            "Linux", "x86_64", [3, 12], "2.8.0", "12.8"):
        raise RuntimeError(f"New installs require Linux x86_64, Python 3.12 and torch 2.8.0+cu128. Found {info}")
    if not Path(info["purelib"]).resolve().is_relative_to(prefix):
        raise RuntimeError("The site-packages directory must be inside the training venv")


def run_probe(python, env, args, expected=None):
    cmd = [python, "-u", str(Path(__file__).resolve()), "--probe", "--device", args.device]
    if args.require_gpu:
        cmd.append("--require-gpu")
    if expected:
        cmd += ["--expected", str(expected)]
    subprocess.run(cmd, env=env, check=True)


@contextlib.contextmanager
def exclusive(home):
    home.mkdir(parents=True, exist_ok=True)
    with (home / ".stage2-dgl.lock").open("a") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Another Stage 2 DGL setup is already running.") from None
        yield


def setup(home, prefix, args):
    python = prefix / "bin/python"
    env = child_env(prefix)
    if not python.is_file():
        if args.verify_only or "STAGE2_TRAIN_PREFIX" in os.environ:
            raise RuntimeError(f"Missing {python}")
        if prefix.exists() and any(prefix.iterdir()):
            raise RuntimeError(f"Refusing to overwrite existing {prefix}")
        subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(prefix)], env=env, check=True)
    if args.verify_only:
        run_probe(python, env, args)
        return
    info = inspect_python(python, env)
    print(f"Training Python {python}, torch {info['torch']}, CUDA {info['cuda']}", flush=True)
    if info["dgl"]:
        print("Reusing existing DGL", info["dgl"], flush=True)
        run_probe(python, env, args)
        if not Path(info["dgl"]).with_name(MARKER).is_file():
            print("Existing external environment retained without installing any packages.")
            return
        new_runtime_allowed(info, prefix)
    else:
        new_runtime_allowed(info, prefix)
        site = Path(info["purelib"])
        target = site / "dgl"
        if target.exists() or target.is_symlink():
            raise RuntimeError(f"Refusing to overwrite {target}")
        archive = download(home / ".stage2-dgl-cache")
        pip_install(python, env, CORE)
        with tempfile.TemporaryDirectory(prefix=".stage2-", dir=site) as tmp:
            print("Extracting the DGL graph core ...", flush=True)
            root = unpack(archive, Path(tmp))
            run_probe(python, dict(env, PYTHONPATH=tmp), args, root)
            root.rename(target)
            print("DGL_CORE_INSTALLED", target, flush=True)
    if not args.core_only:
        pip_install(python, env, EXTRAS)
        subprocess.run([python, "-c", "import torch, dgl, sklearn, transformers, tokenizers;"
                        "from transformers import RobertaModel, AutoTokenizer;"
                        "print('STAGE2_DEPS_OK', sklearn.__version__, transformers.__version__, tokenizers.__version__)"],
                       env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="No downloads or environment changes")
    parser.add_argument("--core-only", action="store_true", help="Skip the N2 and evaluation packages")
    parser.add_argument("--require-gpu", action="store_true", help="Fail if no visible GPU passes")
    parser.add_argument("--device", default=os.environ.get("DEVICE", "auto"), help="auto, cuda or cuda:N")
    parser.add_argument("--probe", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--expected", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.device == "cuda":
        args.device = "cuda:0"
    if not re.fullmatch(r"auto|cuda:[0-9]+", args.device):
        parser.error("Use auto, cuda or cuda:N")
    if args.probe:
        probe(args.require_gpu, args.device, args.expected)
        return
    home = Path(os.environ.get("B2R_HOME", "/root/autodl-tmp/b2r4090")).resolve()
    prefix = Path(os.environ.get("STAGE2_TRAIN_PREFIX", home / "train")).resolve()
    if args.verify_only:
        setup(home, prefix, args)
    else:
        with exclusive(home):
            setup(home, prefix, args)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError, tarfile.TarError) as exc:
        sys.exit(f"STAGE2_SETUP_FAILED {exc}")
