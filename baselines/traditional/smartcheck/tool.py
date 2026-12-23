"""Run the original v2.0 executable on one verified benchmark unit."""
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from baselines.common.datasets import ROOT
from . import verify
from .projection import CHECKS

JAR = ROOT / "baselines/.work/smartcheck/runtime/smartcheck-2.0-jar-with-dependencies.jar"
FLAGS = ("-Dfile.encoding=UTF-8", "-Duser.language=en", "-Xmx1024m", "-Xss4m")
FILENAME = "sample.sol"
HEADER = re.compile(r"jar:file:[^\r\n]+?!/solidity-rules\.xml")
RECORD = re.compile(r"ruleId: (SOLIDITY_[A-Z0-9_]+)\npatternId: ([a-zA-Z0-9]+)\n"
                    r"severity: (\d+)\nline: (\d+)\ncolumn: (\d+)\ncontent: [^\n]*\n\n")
TOTAL = re.compile(r"(SOLIDITY_[A-Z0-9_]+) :([1-9]\d*)(?:\n|\Z)")
inventory = lru_cache(maxsize=1)(verify.patterns)


def validate(findings, nlines):
    checked = []
    for rule, pattern, severity, line, column in findings:
        if (any(type(x) is not int for x in (severity, line, column))
                or inventory().get((rule, pattern)) != severity
                or not 1 <= line <= nlines or column < 0):
            raise ValueError("invalid SmartCheck rule, pattern or coordinate")
        checked.append((rule, pattern, severity, line, column))
    return tuple(checked)


def parse(output, nlines, filename=FILENAME):
    """The rules URI has no trailing newline, including on an empty report."""
    name, _, body = output.replace("\r\n", "\n").partition("\n")
    header = HEADER.match(body)
    if name != filename or not header:
        raise ValueError("missing file or built-in rules URI")
    pos = header.end()
    findings, totals = [], {}
    while True:
        match = RECORD.match(body, pos)
        if not match:
            break
        rule, pattern, severity, line, column = match.groups()
        findings.append((rule, pattern, int(severity), int(line), int(column)))
        pos = match.end()
    while pos < len(body):
        match = TOTAL.match(body, pos)
        if not match or match[1] in totals:
            raise ValueError("malformed SmartCheck output")
        totals[match[1]] = int(match[2])
        pos = match.end()
    if totals != Counter(r[0] for r in findings):
        raise ValueError("inconsistent SmartCheck summary")
    return validate(findings, nlines)


def analyze(raw, java, jar, timeout, *, probe=False):
    with TemporaryDirectory() as directory:
        (Path(directory) / FILENAME).write_bytes(raw)
        try:
            proc = subprocess.run([java, *FLAGS, "-jar", str(jar), "-p", FILENAME],
                                  cwd=directory, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "timeout", ()
    # ANTLR can recover and the CLI can exit successfully with partial results.
    if re.search(rb"(?m)^line \d+:\d+\s", proc.stderr):
        return "parse_error", ()
    if proc.returncode or proc.stderr.strip():
        if probe:
            detail = proc.stderr.decode(errors="replace").strip()[:1200]
            raise ValueError(f"SmartCheck probe exited {proc.returncode}: {detail}")
        return "tool_error", ()
    try:
        return "ok", parse(proc.stdout.decode("utf-8"), len(raw.splitlines()))
    except ValueError:
        if probe:
            raise
        return "invalid_output", ()


def environment(java, jar):
    verify.verify_snapshot()
    if set(CHECKS) - {r for r, _ in inventory()}:
        raise ValueError("mapped SmartCheck rule missing from release")
    if not jar.is_file():
        raise FileNotFoundError(f"missing {jar}, run bash baselines/envs/tool-smartcheck/setup.sh")
    jar_hash = verify.verify_jar(jar)
    binary = shutil.which(java)
    if not binary:
        raise ValueError("missing Java 8, see baselines/envs/tool-smartcheck")
    version = subprocess.check_output([binary, "-version"], stderr=subprocess.STDOUT,
                                      timeout=20, text=True).strip()
    if not re.search(r'version "1\.8\.', version):
        raise ValueError("SmartCheck requires Java 8, see baselines/envs/tool-smartcheck")
    return {"java": version, "flags": FLAGS, "jar_sha256": jar_hash,
            "commit": verify.COMMIT, "rules_sha256": verify.RULES_SHA256}


def smoke(java, jar):
    # The version-operator fixture comes from the release's own grammar tests.
    cases = ((b"pragma solidity ^0.4.21;\n", "ok", (("SOLIDITY_PRAGMAS_VERSION", "23fc32", 1, 1, 16),)),
             (b"pragma solidity 0.4.24;\n", "ok", ()),
             (b"pragma solidity ;\n", "parse_error", ()))
    for raw, expected, findings in cases:
        status, observed = analyze(raw, java, jar, 60, probe=True)
        if (status, observed) != (expected, findings):
            raise ValueError(f"SmartCheck preflight failed: expected {expected} {findings}, "
                             f"got {status} {observed}. Check Java 8 and the assembled jar.")


def java_path():
    home = os.environ.get("JAVA_HOME")
    default = str(Path(home) / "bin/java") if home else "java"
    local = JAR.with_name("java")
    return os.environ.get("SMARTCHECK_JAVA", str(local) if local.is_file() else default)


if __name__ == "__main__":
    executable, artifact = sys.argv[1:]
    settings = environment(executable, Path(artifact))
    smoke(executable, Path(artifact))
    print(f"SMARTCHECK_SMOKE_OK jar_sha256={settings['jar_sha256']}")
