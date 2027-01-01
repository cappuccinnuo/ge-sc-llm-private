"""Resume the PRO launcher at its recorded revision with local wheels and measured mirrors."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess as sp
import sys
import time

METHOD = "baselines/deep_learning/shared/ss_glan"
HOME = Path(os.getenv("SS_GLAN_HOME", "/root/autodl-tmp/ss-glan-only")).resolve()
WORK = HOME / "work"
OLD = Path(os.getenv("MANDO_PREVIOUS", "/root/autodl-tmp/mando-only/work")).resolve()
LOG = HOME / "train.log"
INDEXES = ("https://pypi.tuna.tsinghua.edu.cn/simple",
           "https://mirrors.aliyun.com/pypi/simple", "https://pypi.org/simple")


def argv(pid):
    return [os.fsdecode(x) for x in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") if x]


def children(pid):
    # Some container kernels omit /proc/PID/task/PID/children.
    for status in Path("/proc").glob("[0-9]*/status"):
        try:
            if re.search(rf"^PPid:\s+{int(pid)}$", status.read_text(errors="replace"), re.M):
                yield int(status.parent.name)
        except OSError:
            continue


def active_installer(pid, repo, revision):
    """Refuse to touch any process outside the specific pro.sh -> setup.sh -> uv chain."""
    cmd = argv(pid)
    if (len(cmd) != 4 or Path(cmd[0]).name != "bash" or cmd[2:] != ["_run", revision]
            or not Path(f"/proc/{pid}/fd/9").samefile(HOME / "lock")
            or Path(cmd[1]).read_bytes() != (repo / METHOD / "pro.sh").read_bytes()):
        return None
    for child in children(pid):
        cmd = argv(child)
        if len(cmd) != 2 or Path(cmd[0]).name != "bash" or cmd[1] != str(repo / METHOD / "setup.sh"):
            continue
        for proc in children(child):
            cmd = argv(proc)
            if not cmd or Path(cmd[0]).name != "uv" or cmd[1:4] != ["pip", "install", "--python"]:
                continue
            for name, req in [("reference", "reference-requirements.txt"), ("train", "requirements.txt")]:
                if (cmd[4] == str(WORK / (name + "-venv") / "bin/python")
                        and cmd[-2:] == ["-r", str(repo / METHOD / req)]):
                    return int(proc)
    return None


def take_lock(pid, repo, revision):
    lock = (HOME / "lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock
    except BlockingIOError:
        pass
    msg = "SS_GLAN_UNCHANGED Active job is outside the requested uv install. Check train.log."
    if not pid or pid <= 1:
        raise SystemExit(msg)
    try:
        installer = active_installer(pid, repo, revision)
        if installer is None:
            raise SystemExit(msg)
        # Pause only the matched downloader so the launcher cannot advance to training.
        os.kill(installer, signal.SIGSTOP)
        try:
            if active_installer(pid, repo, revision) != installer:
                raise SystemExit(msg)
            print("SS_GLAN_REPLACE_SETUP", pid, installer, flush=True)
            os.kill(pid, signal.SIGTERM)
            os.kill(installer, signal.SIGTERM)
        finally:
            try:
                os.kill(installer, signal.SIGCONT)
            except ProcessLookupError:
                pass
    except (OSError, IndexError):
        raise SystemExit(msg)
    for _ in range(100):
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return lock
        except BlockingIOError:
            time.sleep(.2)
    raise SystemExit("Wait for the previous installer to exit, then repeat the command.")


def measure(url):
    r = sp.run(["curl", "-q", "-fsL", "--proto", "=https", "--proto-redir", "=https",
                "--connect-timeout", "3", "--max-time", "8", "-o", os.devnull,
                "-w", "%{size_download} %{time_total}", url + "/numpy/"], capture_output=True, text=True)
    if not r.returncode:
        size, elapsed = map(float, r.stdout.split())
        if size > 20000:
            print("SS_GLAN_INDEX_TEST", url, elapsed, "seconds", flush=True)
            return elapsed, url
    return float("inf"), url


def mirrors():
    with ThreadPoolExecutor(max_workers=len(INDEXES)) as pool:
        results = sorted(pool.map(measure, INDEXES))
    return [url for _, url in results]


def venv(name, version):
    dest = WORK / (name + "-venv")
    previous = OLD / dest.name / "bin/python"
    python = dest / "bin/python"
    if dest.is_symlink() or dest.resolve().parent != WORK or (dest / "lib").is_symlink():
        raise SystemExit("Refusing to install into a linked environment.")
    if not python.is_file():
        exe = str(previous.resolve()) if previous.is_file() else version
        sp.check_call(["uv", "venv", "--python", exe, str(dest)])
    sp.check_call([str(python), "-I", "-c",
                   "import sys; from pathlib import Path; assert Path(sys.prefix).resolve() == Path(sys.argv[1])"
                   " and sys.version.split()[0].startswith(sys.argv[2]+'.')", str(dest), version])
    return str(python)


def offline(python, args):
    for cache in dict.fromkeys([HOME / "uv-cache", OLD.parent / "uv-cache", Path.home() / ".cache/uv"]):
        if not cache.is_dir():
            continue
        r = sp.run(["uv", "pip", "install", "--offline", "--cache-dir", str(cache),
                    "--python", python, *args], stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
        if not r.returncode:
            print("SS_GLAN_LOCAL_OK", Path(python).parents[1].name, cache, flush=True)
            return True
    return False


def install(python, requirements, sources):
    args = ["-r", str(requirements)]
    if not offline(python, args):
        if not sources:
            sources.extend(mirrors())
        for url in sources:
            print("SS_GLAN_INDEX", url, requirements.name, flush=True)
            if not sp.call(["uv", "pip", "install", "--python", python, "--default-index", url, *args]):
                break
        else:
            raise SystemExit("Package installation failed on all mirrors.")
    sp.check_call(["uv", "pip", "check", "--python", python])

def seed_torch(python, backend):
    args = ["--torch-backend", backend, "torch==2.8.0+" + backend]
    if offline(python, args):
        return
    if backend == "cpu":
        sp.check_call(["uv", "pip", "install", "--python", python, *args])
        return
    # If the cache was pruned, copy only the three large GPU packages from the
    # old installation. Resolve dependencies in the new venv and check the result.
    src = OLD / "train-venv/lib/python3.12/site-packages"
    dst = Path(python).parents[1] / "lib/python3.12/site-packages"
    if ((src / "torch-2.8.0+cu128.dist-info/METADATA").is_file()
            and all((src / p).is_dir() for p in ("torch", "nvidia", "triton"))
            and dst.resolve() == dst and not (dst / "torch").exists()
            and shutil.disk_usage(dst).free > 12 * 1024**3):
        names = ["torch", "nvidia", "triton", "torchgen", "functorch"]
        paths = [src / n for n in names if (src / n).is_dir()]
        for pattern in ("torch-2.8.0+cu128.dist-info", "nvidia_*.dist-info", "triton-*.dist-info"):
            paths.extend(src.glob(pattern))
        if all(not (dst / p.name).exists() and not p.is_symlink() for p in paths):
            print("SS_GLAN_LOCAL_COPY torch, CUDA and Triton", flush=True)
            sp.check_call(["cp", "-a", "--reflink=auto", *map(str, paths), str(dst)])
            return
    print("SS_GLAN_GPU_CACHE_MISS Using the Linux PyPI wheel. Checking CUDA 12.8 after install.", flush=True)


def codebert(python):
    # Use the checkout's exact revision and SHA-256 validation on every endpoint.
    code = ("from baselines.deep_learning.shared.ss_glan.semantic import codebert_path;"
            "from pathlib import Path; import sys; print(codebert_path(Path(sys.argv[1])))")
    for endpoint in dict.fromkeys([os.getenv("HF_ENDPOINT", "https://hf-mirror.com"), "https://huggingface.co"]):
        print("SS_GLAN_CODEBERT_CHECK", endpoint, flush=True)
        if not sp.call([python, "-u", "-c", code, str(WORK)], env=dict(os.environ, HF_ENDPOINT=endpoint)):
            return
    raise SystemExit("CodeBERT download or checksum verification failed.")


def prepare(repo):
    os.chdir(repo)
    for name in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "CONDA_PREFIX", "UV_INDEX", "UV_INDEX_URL",
                 "UV_DEFAULT_INDEX", "UV_EXTRA_INDEX_URL", "UV_TORCH_BACKEND"):
        os.environ.pop(name, None)
    os.environ.update(UV_CACHE_DIR=str(HOME / "uv-cache"), UV_PYTHON_INSTALL_DIR=str(HOME / "uv-python"),
                      UV_LINK_MODE="hardlink", UV_HTTP_TIMEOUT="35", UV_HTTP_RETRIES="1",
                      TMPDIR=str(HOME / "tmp"), PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    (HOME / "tmp").mkdir(exist_ok=True)
    ref = venv("reference", "3.8")
    train = venv("train", "3.12")
    backend = "cpu" if os.getenv("DEVICE") == "cpu" else "cu128"
    marker = WORK / "train-venv/.ss-glan-backend"
    if marker.exists() and marker.read_text().strip() != backend:
        raise SystemExit("Different backend in this work directory.")
    sources = []
    seed_torch(train, backend)
    install(ref, repo / METHOD / "reference-requirements.txt", sources)
    install(train, repo / METHOD / "requirements.txt", sources)
    sp.check_call([train, "-c", "import torch,sys; print('SS_GLAN_TORCH',torch.__version__,torch.version.cuda);"
                   "assert torch.__version__.split('+')[0]=='2.8.0' and str(torch.version.cuda)==sys.argv[1]",
                   "None" if backend == "cpu" else "12.8"])
    marker.write_text(backend + "\n")
    os.environ.update(SS_GLAN_PYTHON=train, SS_GLAN_REF_PYTHON=ref)
    codebert(train)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replace-setup", type=int, metavar="LAUNCHER_PID",
                        help="replace only an active package install by this exact launcher")
    parser.add_argument("--probe", action="store_true", help="run only the original probe in the foreground")
    args = parser.parse_args()
    os.umask(0o077)
    os.environ["PATH"] = f"{HOME}/tools/bin:{Path.home()}/.local/bin:" + os.environ["PATH"]
    if not shutil.which("uv") or not shutil.which("curl"):
        raise SystemExit("Expected an existing pro.sh workspace with uv and curl.")
    revision = (HOME / "revision").read_text().strip()
    if not re.fullmatch("[0-9a-f]{40}", revision) or WORK.resolve() != WORK or WORK == OLD:
        raise SystemExit("Invalid SS-GLAN workspace.")
    repo = HOME / ("repo-" + revision)
    launcher = repo / METHOD / "pro.sh"
    if not launcher.is_file() or sp.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                                text=True).strip() != revision:
        raise SystemExit("Checkout revision mismatch.")
    sp.check_call(["git", "-C", str(repo), "diff", "--quiet", "HEAD", "--"])
    lock = take_lock(args.replace_setup, repo, revision)
    if not args.probe:
        with LOG.open("ab", buffering=0) as stream:
            pid = os.fork()
            if pid:
                print("SS_GLAN_FAST_STARTED", pid, LOG)
                return
            os.setsid()
            with open(os.devnull) as stdin:
                os.dup2(stdin.fileno(), 0)
            os.dup2(stream.fileno(), 1)
            os.dup2(stream.fileno(), 2)
    print("SS_GLAN_FAST_SETUP", revision, flush=True)
    try:
        prepare(repo)
    except BaseException:
        print("SS_GLAN_FAST_STOPPED Check the installation log and rerun the same command.", flush=True)
        raise
    # The non-inheritable lock closes on exec. The original launcher reacquires it.
    assert not os.get_inheritable(lock.fileno())
    os.execvp("bash", ["bash", str(launcher), "probe" if args.probe else "run", revision])


if __name__ == "__main__":
    main()
