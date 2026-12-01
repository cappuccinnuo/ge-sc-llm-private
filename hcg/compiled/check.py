"""Does a unit compile, and do MANDO-HGT's generators build it? Are its labels intact?

Three checks, in increasing cost:

* ``solc_errors``: the compiler alone (``solc --combined-json abi,ast``), as Slither's
  crytic-compile front end runs it.
* ``generator_check`` (runs in the faithful MANDO-HGT environment, Python 3.8 +
  Slither 0.8.0, through ``hcg.compiled.worker``): Slither loads the unit with the
  compiler upstream's rule picks, and upstream's CFG and call-graph generators, run
  unmodified on the single file, both produce nodes.
* ``label_safe``: every original line is unchanged at its number except the edited
  ones, no imported code sits on a labelled line, and a pinned pragma line keeps the
  rest of its text, so the labels of the original file apply to the compiled view as
  they are.
"""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from hcg.compiled import pragma

WORKER = "hcg.compiled.worker"


def compiler_for(text, store):
    """(release, path) upstream's rule picks from a store {release: path}."""
    version = pragma.upstream_version(text)
    if version not in store:
        version = pragma.FALLBACK
    return version, store[version]


def solc_errors(text, name, solc):
    """None if ``solc`` compiles the single file, else its first error (one line)."""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / name
        path.write_text(text, encoding="utf8")
        try:
            result = subprocess.run([str(solc), "--combined-json", "abi,ast", name], cwd=directory,
                                    capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            return "solc timeout"
    if result.returncode == 0:
        return None
    lines = [l for l in result.stderr.splitlines() if "Error" in l] or result.stderr.splitlines() or ["?"]
    return lines[0][:300]


def generator_check(units, python, store_dir, repo, timeout=None):
    """{name: result} for [(name, text)], run in the faithful environment ``python``.

    result: dict(slither=error-or-None, cfg_nodes, cg_nodes, files) as the worker
    reports it."""
    with tempfile.TemporaryDirectory() as directory:
        jobs = Path(directory) / "jobs.json"
        out = Path(directory) / "out.json"
        src = Path(directory) / "src"
        src.mkdir()
        listing = []
        for name, text in units:
            (src / name).write_text(text, encoding="utf8")
            listing.append(str(src / name))
        jobs.write_text(json.dumps(dict(files=listing, store=str(store_dir),
                                        upstream=str(Path(repo) / "mandohgt" / "upstream"))))
        env = dict(os.environ, PYTHONPATH=str(repo))
        subprocess.run([str(python), "-m", WORKER, str(jobs), str(out)], cwd=directory, env=env,
                       check=True, timeout=timeout, capture_output=True)
        return json.loads(out.read_text())


def label_safe(original, fixed, label_lines, edits):
    """[] if the compiled view keeps every label, else the problems found."""
    before, after = original.split("\n"), fixed.split("\n")
    problems = []
    if len(before) != len(after):
        problems.append("line count %d -> %d" % (len(before), len(after)))
        return problems
    edited = {e["line"] for e in edits if e.get("line") is not None}   # renames have no line
    changed = {n for n, (a, b) in enumerate(zip(before, after), 1) if a != b}
    if changed != edited:
        problems.append("unrecorded edits on lines %s" % sorted(changed ^ edited))
    # imported code must not sit on a labelled line; a pinned version pragma may (a
    # pragma is no graph node, and the line keeps the rest of its text)
    hit = sorted({e["line"] for e in edits if e["kind"] == "imports"} & set(label_lines))
    if hit:
        problems.append("imported code on labelled lines: %s" % hit)
    for e in edits:
        if e["kind"] == "pragma":
            rest = re.sub(r"pragma\s+solidity[^;]*;", "", before[e["line"] - 1], count=1).strip()
            if rest and rest not in after[e["line"] - 1]:
                problems.append("pragma edit on line %d dropped code" % e["line"])
    return problems
