"""Build Securify v1 from pinned inputs in a disposable Linux directory."""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from baselines.traditional.securify import verify

WORK = verify.ENV.parents[1] / ".work/securify"
RUNTIME = WORK / "runtime"
SOURCE = verify.UPSTREAM


def fetch(line):
    expected, url = line.split()
    dest = WORK / "downloads" / url.rsplit("/", 1)[-1]
    if dest.is_file() and verify.checksum(dest) == expected:
        return dest
    with TemporaryDirectory(dir=dest.parent) as tmp:
        pending = Path(tmp) / dest.name
        for attempt in range(3):
            try:
                with urlopen(Request(url, headers={"User-Agent": "SemGraph-baselines/1.0"}),
                             timeout=90) as response:
                    pending.write_bytes(response.read())
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if verify.checksum(pending) != expected:
            raise ValueError(f"download SHA-256 mismatch for {dest.name}")
        pending.replace(dest)
    return dest


def datalog(build, inputs):
    # Extract privately. No package scripts, system installation or global linker changes.
    prefix = build / "legacy"
    for path in inputs:
        if path.suffix == ".deb":
            subprocess.run(["dpkg-deb", "-x", path, prefix], check=True)
    env = dict(os.environ, PATH=f"{prefix}/usr/bin:{os.environ['PATH']}",
               LD_LIBRARY_PATH=f"{prefix}/usr/lib/x86_64-linux-gnu:{prefix}/lib/x86_64-linux-gnu")
    compiler = prefix / "usr/bin/souffle"
    subprocess.run([compiler, "--version"], env=env, check=True)
    for program in ("mayImplicit", "mustExplicit"):
        print(f"Building {program}", flush=True)
        (build / f"{program}.dl").write_bytes((SOURCE / f"smt_files/{program}.dl").read_bytes())
        cpp = f"{program}.cpp"
        subprocess.run([compiler, "-g", cpp, f"{program}.dl"], env=env, cwd=build, check=True)
        if not (build / cpp).stat().st_size:
            raise ValueError(f"empty Souffle output for {program}")
        # Souffle embeds the random build directory in diagnostic strings.
        # Normalize only these paths so repeated builds can reuse observations.
        generated = (build / cpp).read_bytes()
        diagnostic = os.fsencode(f"in file {build}/{program}.dl [")
        (build / cpp).write_bytes(generated.replace(diagnostic, f"in file {program}.dl [".encode()))
        # The v1 programs use plain file I/O. No SQLite, gzip or curses backends.
        subprocess.run(["g++", "-std=c++11", "-include", "cstdint", "-include", "limits",
                        "-DUSE_PROVENANCE", "-O2", "-fopenmp", "-D_FORTIFY_SOURCE=2",
                        "-Wno-deprecated-declarations", "-I", "legacy/usr/include", cpp,
                        "-ldl", "-lpthread", "-Wl,-z,relro", "-o", program], cwd=build, check=True)


def assemble(build, inputs, java):
    jars = [p for p in inputs if p.suffix == ".jar"]
    ecj, = (p for p in jars if p.name.startswith("ecj-"))
    jars.remove(ecj)
    classes = build / "classes"
    files = sorted((SOURCE / "src/main/java").rglob("*.java"))
    subprocess.run([java, "-Xlog:os+container=off", "-jar", ecj, "-proc:none", "-1.8",
                    "-encoding", "UTF-8", "-nowarn", "-cp", os.pathsep.join(map(str, jars)),
                    "-d", classes, *files], check=True, cwd=build)
    target = build / "securify.jar"
    with ZipFile(target, "w") as out:
        def add(name, data):
            out.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

        add("META-INF/MANIFEST.MF",
            ("Manifest-Version: 1.0\r\nMain-Class: ch.securify.Main\r\n"
             f"Implementation-Title: securify\r\nImplementation-Version: {verify.COMMIT}\r\n\r\n").encode())
        for entry in ("mayImplicit", "mustExplicit"):
            add(entry, (build / entry).read_bytes())
        for path in sorted(classes.rglob("*.class")):
            add(path.relative_to(classes).as_posix(), path.read_bytes())
        for dep in jars:
            with ZipFile(dep) as src:
                for name in sorted(src.namelist()):
                    if name.endswith(".class") and name != "module-info.class":
                        if name in out.NameToInfo:
                            raise ValueError(f"duplicate dependency {name}")
                        add(name, src.read(name))
                    elif name.startswith(("META-INF/LICENSE", "META-INF/NOTICE")) and not name.endswith("/"):
                        add(f"META-INF/{dep.stem}/{name[9:]}", src.read(name))
    target.with_suffix(".json").write_text(json.dumps(verify.receipt(target), sort_keys=True) + "\n")
    verify.verify_jar(target)
    return target


def main(java):
    verify.verify_snapshot()
    RUNTIME.mkdir(parents=True, exist_ok=True)
    (WORK / "downloads").mkdir(exist_ok=True)
    lines = (verify.ENV / "artifacts.lock").read_text(encoding="utf-8").splitlines()
    with ThreadPoolExecutor(max_workers=4) as pool:
        inputs = list(pool.map(fetch, lines))
    print(f"SECURIFY_INPUTS_OK sha256_verified={len(inputs)}", flush=True)
    with TemporaryDirectory(dir=WORK, prefix="build-") as folder:
        build = Path(folder)
        datalog(build, inputs)
        jar = assemble(build, inputs, java)
        subprocess.run([sys.executable, "-B", "-m", "baselines.traditional.securify.tool",
                        java, jar], check=True)
        (build / "java").symlink_to(java)
        for name in ("securify.jar", "securify.json", "java"):
            (build / name).replace(RUNTIME / name)
    print(f"SECURIFY_READY {RUNTIME / 'securify.jar'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
