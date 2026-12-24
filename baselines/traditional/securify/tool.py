"""Invoke the pinned Securify 1.0 release and validate its native JSON."""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from baselines.common.datasets import ROOT
from baselines.traditional.shared.coordinates import FILENAME
from . import verify
from .projection import CHECKS, PATTERNS

JAR = ROOT / "baselines/.work/securify/runtime/securify.jar"
FLAGS = ("-Xmx2g", "-Xss16m", "-Dfile.encoding=UTF-8", "-XX:ActiveProcessorCount=1",
         "-Xlog:os+container=off")
BUCKETS = {"violations", "safe", "warnings", "conflicts"}


class AnalysisFailure(ValueError):
    """An explicit native failure that must never count as a clean result."""


def validate(findings, nlines):
    checked = []
    for rule, line in findings:
        if rule not in PATTERNS or type(line) is not int or not 1 <= line <= nlines:
            raise ValueError("invalid Securify rule or line")
        checked.append((rule, line))
    return tuple(checked)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate Securify JSON key")
    return obj


def parse(output, nlines, expected=None):
    """Require a complete report for each emitted contract, including empty findings."""
    contracts = json.loads(output, object_pairs_hook=_unique)
    if not isinstance(contracts, dict):
        raise ValueError("invalid contract table")
    if expected is not None and contracts.keys() != expected:
        raise AnalysisFailure("contract_mismatch")
    if not contracts:
        raise AnalysisFailure("no_runtime")
    findings = []
    for name, row in contracts.items():
        filename, _, contract = name.partition(":")
        if filename != FILENAME or not contract or ":" in contract or not isinstance(row, dict):
            raise ValueError("unexpected Securify contract")
        if row.get("version") != verify.COMMIT:
            raise ValueError("wrong Securify report version")
        errors = row.get("securifyErrors")
        if not isinstance(errors, dict) or not isinstance(errors.get("errors"), list):
            raise ValueError("missing error status")
        errors = errors["errors"]
        for entry in errors:
            if not isinstance(entry, dict) or entry.get("error") != "mapping_error":
                raise AnalysisFailure("analysis_error")
        results = row.get("results")
        if not isinstance(results, dict) or results.keys() != PATTERNS:
            raise ValueError("missing or unexpected Securify pattern")
        unmapped = False
        for rule, buckets in results.items():
            if not isinstance(buckets, dict) or buckets.keys() != BUCKETS:
                raise ValueError("invalid Securify pattern result")
            for kind, lines in buckets.items():
                if not isinstance(lines, list):
                    raise ValueError("invalid Securify line list")
                for line in lines:
                    if type(line) is not int or not -1 <= line < nlines:
                        raise ValueError("invalid Securify source coordinate")
                    # CompilationHelpers can also report unmapped safe/warning sites.
                    if line == -1:
                        unmapped = True
                        if kind == "violations" and rule in CHECKS:
                            raise AnalysisFailure("mapping_error")
                    elif kind == "violations":
                        findings.append((rule, line + 1))
        if bool(errors) != unmapped:
            raise ValueError("inconsistent Securify mapping status")
    return validate(findings, nlines)


def _compile(directory, solc, timeout):
    # Match CompilationHelpers.compileContracts exactly. The native -co entry
    # point takes just the contracts object and lets us verify report coverage.
    cmd = [str(solc), "--combined-json", "abi,ast,bin-runtime,srcmap-runtime", FILENAME]
    proc = subprocess.run(cmd, cwd=directory, capture_output=True, timeout=timeout)
    if proc.returncode:
        raise AnalysisFailure("compile_error")
    doc = json.loads(proc.stdout, object_pairs_hook=_unique)
    if not isinstance(doc, dict) or not isinstance(doc.get("contracts"), dict):
        raise ValueError("invalid solc contracts table")
    contracts = doc["contracts"]
    expected = set()
    for name, item in contracts.items():
        filename, _, contract = name.partition(":")
        if (filename != FILENAME or not contract or ":" in contract or not isinstance(item, dict)
                or not isinstance(item.get("bin-runtime"), str)):
            raise ValueError("invalid solc contract")
        if item["bin-runtime"]:
            if not isinstance(item.get("srcmap-runtime"), str):
                raise ValueError("missing runtime source map")
            expected.add(name)
    if not expected:
        raise AnalysisFailure("no_runtime")
    (Path(directory) / "contracts.json").write_text(json.dumps(contracts), encoding="utf-8")
    return expected


def _launch(raw, java, jar, solc, timeout):
    # Securify extracts two native binaries and starts child processes. Keep all
    # scratch data private, including on timeout, and kill the entire process group.
    with TemporaryDirectory(dir="/tmp", prefix="securify-") as directory:
        (Path(directory) / FILENAME).write_bytes(raw)
        deadline = monotonic() + timeout
        expected = _compile(directory, solc, timeout)
        cmd = [java, *FLAGS, f"-Djava.io.tmpdir={directory}", "-jar", str(jar), "-q", "--json",
               "-co", "contracts.json"]
        with subprocess.Popen(cmd, cwd=directory, start_new_session=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            try:
                out, err = proc.communicate(timeout=max(0, deadline - monotonic()))
            except BaseException:
                with suppress(ProcessLookupError):
                    os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate()
                raise
            return subprocess.CompletedProcess(cmd, proc.returncode, out, err), expected


def analyze(raw, java, jar, solc, timeout, *, probe=False):
    try:
        proc, expected = _launch(raw, java, jar, solc, timeout)
        # Main.processCompilationOutput can log and skip failures even on exit zero.
        if proc.returncode or proc.stderr.strip():
            if probe:
                detail = proc.stderr.decode(errors="replace").strip()[:1200]
                raise ValueError(f"Securify probe exited {proc.returncode}: {detail}")
            if b"Error in Securify" in proc.stderr or b"Error, skipping:" in proc.stderr:
                return "analysis_error", ()
            return "tool_error", ()
        return "ok", parse(proc.stdout, len(raw.splitlines()), expected)
    except subprocess.TimeoutExpired:
        return "timeout", ()
    except AnalysisFailure as error:
        return str(error), ()
    except (ValueError, RecursionError):
        if probe:
            raise
        return "invalid_output", ()


def environment(java, jar):
    verify.verify_snapshot()
    if not jar.is_file():
        raise FileNotFoundError(f"missing {jar}, run bash baselines/envs/tool-securify/setup.sh")
    jar_hash = verify.verify_jar(jar)
    binary = shutil.which(java)
    if not binary:
        raise ValueError("missing Java, see baselines/envs/tool-securify")
    version = subprocess.check_output([binary, *FLAGS, "-version"], stderr=subprocess.STDOUT,
                                      timeout=20, text=True).strip()
    if not re.search(r'openjdk version "(?:17|21)(?:[."]|[-+])', version, re.I):
        raise ValueError("Securify requires OpenJDK 17 or 21, see baselines/envs/tool-securify")
    return {"java": version, "flags": FLAGS, "jar_sha256": jar_hash, "commit": verify.COMMIT}


def java_path():
    return os.environ.get("SECURIFY_JAVA", str(JAR.with_name("java")))


def smoke(java, jar, solc):
    raw = b"contract Probe {\n    function value() public returns (uint) { return 1; }\n}\n"
    status, findings = analyze(raw, java, jar, solc, 60, probe=True)
    if status != "ok" or findings:
        raise ValueError(f"Securify preflight failed: {status} {findings}")


if __name__ == "__main__":
    executable, artifact, *compilers = sys.argv[1:]
    executable = str(Path(shutil.which(executable) or executable).resolve())
    path = Path(artifact).resolve()
    settings = environment(executable, path)
    for compiler in compilers:
        smoke(executable, path, Path(compiler).resolve())
    print(f"SECURIFY_RUNTIME_OK jar_sha256={settings['jar_sha256']} probes={len(compilers)}")
