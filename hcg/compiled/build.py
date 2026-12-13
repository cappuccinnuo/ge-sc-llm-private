"""The compiled view of a composed dataset: compose it once, assemble it anywhere.

``compose`` repairs every distinct file of the composition (``hcg.compiled.repair``),
checks its labels (``check.label_safe``) and writes the overlay document
(``hcg/datasets/dataset_b_compiled.json``) plus the text of every changed file
(``hcg/datasets/dataset_b_compiled/``). Both are committed; ``assemble`` then
needs only the pinned corpus sources, so every machine builds the same view.

Overlay entry per origin (the composition row's ``origin``):

    step       as-is | pragma | imports | pragma-outside | imports-relaxed: compiled
               unfixed: no step compiles it; unbuildable: compiles, but upstream's
               generators (Slither 0.8.0) fail under every release tried
    compiler   the release upstream's rule picks from the compiled text
    refused    releases under which the generators failed, and why
    sha256     of the compiled text (the corpus copy for as-is)
    file       committed text of a changed file (relative to the overlay directory)
    edits      [{line, kind: manual|imports|pragma, before, after_chars}]
    graph_nodes  cfg/cg node counts upstream's generators built (when checked)
    sources    flattened files in order: provenance + sha256
    labels     {category: labelled lines} (buggy rows)
    error      unfixed only: the compiler's error for the last attempt

The original corpus (``composition.assemble``) is not changed: the MANDO-LLM
pipeline keeps reading it. The compiled view is what Slither-based builds read.
"""
from hcg.sources.english_paths import upstream_path
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path

from hcg.compiled import check, manual, pragma, repair, sources
from hcg.datasets.registry import DATASET_B
from hcg.sources import annotations, composition

REPO = Path(__file__).resolve().parents[2]
DOCUMENT = REPO / "hcg" / "datasets" / "dataset_b_compiled.json"
FILES = REPO / "hcg" / "datasets" / "dataset_b_compiled"
VERSION = "hcg-compiled-v1"


def _sha(text):
    return hashlib.sha256(text.encode("utf8")).hexdigest()


def units(document):
    """{origin: (first row, [(category, row)])} of a composition document."""
    found = {}
    for category in document["categories"]:
        for row in composition.entries(document, category):
            found.setdefault(row["origin"], [row, []])[1].append((category, row))
    return found


def label_lines(document, label_root, corpus_root):
    """{origin: {category: sorted labelled lines}} of every buggy row (original lines)."""
    lines = {}
    for category in document["categories"]:
        rows = [r for r in composition.entries(document, category) if r["target"] == 1]
        records, _, _ = annotations.load_composed(Path(corpus_root) / category, DATASET_B.category(category),
                                                  rows, label_root)
        by_name = {r["name"]: r["origin"] for r in rows}
        for name, recs in records.items():
            lines.setdefault(by_name[name], {})[category] = sorted({n for rec in recs for n in rec["lines"]})
    return lines


def _original(dappscan_root, origin):
    rel = Path(upstream_path(origin).split("cleaned_SWCsource/", 1)[1])
    return Path(dappscan_root) / rel.parent / rel.name[len("cleaned_"):]


def compose(document, label_root, corpus_root, dappscan_root, store, cache, faithful=None,
            workers=2, rounds=4, log=print):
    """(overlay document, {file name: compiled text}) for every distinct file.

    ``faithful``: (python, compiler store directory) of the faithful MANDO-HGT
    environment. Given, every compiled file is also built with upstream's generators
    (``check.generator_check``); a file they cannot build is repaired again without
    the release they failed under, up to ``rounds`` times."""
    npm = sources.Npm(Path(cache) / "npm")
    github = sources.GitHub(Path(cache) / "github")
    labels = label_lines(document, label_root, corpus_root)
    todo = units(document)
    refused = {origin: {} for origin in todo}

    def one(item):
        origin, (row, uses) = item
        text = (Path(corpus_root) / uses[0][0] / row["name"]).read_bytes().decode("utf8")
        own = labels.get(origin, {})
        flat = sorted({n for ls in own.values() for n in ls})
        text, patched = manual.apply(origin, text, flat)
        context = None
        if row["source"].startswith("DAppSCAN"):
            context = sources.Context(dappscan_root, upstream_path(row["project"]), _original(dappscan_root, origin),
                                      npm, github, manual.sources(origin))
        result = repair.repair(text, row["name"], store, context, set(flat), set(refused[origin]))
        entry = dict(source=row["source"], name=row["name"], step=result["step"],
                     compiler=result["compiler"], edits=patched + result["edits"],
                     sources=result["sources"])
        if own:
            entry["labels"] = own
        if refused[origin]:
            entry["refused"] = dict(refused[origin])
        original = (Path(corpus_root) / uses[0][0] / row["name"]).read_bytes().decode("utf8")
        if result["step"] == "unfixed":
            if refused[origin]:              # it compiled; the generators failed under every release
                entry.update(step="unbuildable", error=next(iter(refused[origin].values())))
            else:
                entry["error"] = result["tried"][-1]["error"]
            entry["sha256"] = _sha(original)
            return origin, entry, None
        entry["sha256"] = _sha(result["text"])
        problems = check.label_safe(original, result["text"], flat, entry["edits"])
        if problems:
            raise AssertionError("%s: %s" % (origin, problems))
        if result["text"] != original:
            entry["file"] = "%s_%s" % (entry["sha256"][:12], row["name"])
            return origin, entry, result["text"]
        return origin, entry, None

    overlay, texts, pending = {}, {}, sorted(todo.items())
    for round_ in range(rounds + 1):
        with concurrent.futures.ThreadPoolExecutor(workers) as pool:
            for origin, entry, text in pool.map(one, pending):
                overlay[origin] = entry
                if text is not None:
                    texts[origin] = (entry["file"], text)
                else:
                    texts.pop(origin, None)
        log("round %d: %d repaired, %d unfixed" % (round_, len(pending),
                                                   sum(overlay[o]["step"] == "unfixed" for o, _ in pending)))
        if faithful is None:
            break
        failed = _generator_failures(overlay, texts, todo, corpus_root, faithful,
                                     [o for o, _ in pending], workers)
        for origin, reason in failed.items():
            for release in _refusals(overlay[origin]["compiler"], reason, store):
                refused[origin][release] = reason
        pending = [(o, todo[o]) for o in sorted(failed)]
        if not pending:
            break
    for origin, reason in (failed.items() if faithful is not None and pending else []):
        row, uses = todo[origin]
        original = (Path(corpus_root) / uses[0][0] / row["name"]).read_bytes().decode("utf8")
        overlay[origin].update(step="unbuildable", error=reason, sha256=_sha(original))
        overlay[origin].pop("file", None)
        texts.pop(origin, None)
    doc = dict(version=VERSION, dataset=document["dataset"], composition=document["version"],
               compilers=sorted(store, key=pragma.key), dappscan=dict(url=sources.DAPPSCAN_URL,
                                                                    commit=sources.DAPPSCAN_COMMIT),
               generators=("Slither 0.8.0, upstream MANDO-HGT generators" if faithful else None),
               rules=RULES, files=overlay)
    return doc, dict(texts.values())


def _refusals(release, reason, store):
    """Releases to stop trying after the generators failed under ``release``.

    Two failures belong to a range of releases, not to one: crytic-compile 0.2.0 (the
    faithful environment's) asks solc >= 0.8.10 for the removed ``compact-format``
    output, and under solc 0.4.10/0.4.11 Slither 0.8.0 gives nodes no source lines
    (upstream's generators then fail; mandohgt/README.md, "Compiler set")."""
    if "compact-format" in reason:
        return [r for r in store if pragma.key(r) >= (0, 8, 10)]
    if "KeyError: 'lines'" in reason:
        return [r for r in store if pragma.key(r) <= (0, 4, 11)]
    return [release]


def _generator_failures(overlay, texts, todo, corpus_root, faithful, origins, workers):
    """{origin: reason} of compiled files upstream's generators cannot build."""
    python, store_dir = faithful
    units_ = []
    for origin in origins:
        entry = overlay[origin]
        if entry["step"] == "unfixed":
            continue
        row, uses = todo[origin]
        text = texts[origin][1] if origin in texts else \
            (Path(corpus_root) / uses[0][0] / row["name"]).read_bytes().decode("utf8")
        units_.append((origin, "%s_%s" % (entry["sha256"][:12], row["name"]), text))
    chunks = [units_[i::workers] for i in range(workers)]
    results = {}

    def run(chunk):
        return check.generator_check([(key, text) for _, key, text in chunk], python, store_dir, REPO)

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for found in pool.map(run, [c for c in chunks if c]):
            results.update(found)
    failed = {}
    for origin, key, _ in units_:
        result = results[key]
        reason = ("slither: " + result["slither"]) if result.get("slither") else \
            ("generator: " + result["generator"]) if result.get("generator") else \
            (None if result.get("cfg_nodes") else "generator: no nodes")
        if reason:
            failed[origin] = reason[:300]
        else:
            overlay[origin]["graph_nodes"] = dict(cfg=result["cfg_nodes"], cg=result["cg_nodes"])
    return failed


RULES = [
    "every distinct composition file is compiled with the release upstream's rule picks "
    "(first x.y.z of the first 'pragma solidity' line, 0.4.25 if none or not installed); every "
    "native solc release from 0.4.10 is installed",
    "steps, smallest first: as-is; pragma (pin another release the pragma admits); imports "
    "(imported files from authentic sources flattened onto the first import line); "
    "pragma-outside (nearest releases the pragma does not admit); else unfixed",
    "no line changes number; only import-directive lines and the version-pragma line change; "
    "no changed line carries a label",
    "imported files: the DAppSCAN project tree at the pinned commit, else the audited commit of "
    "the project's repository, else npm (newest release admitting the compiler and the audited "
    "package.json range), else the URL named",
]


def write(doc, texts, document_path=DOCUMENT, files_dir=FILES):
    files_dir = Path(files_dir)
    files_dir.mkdir(parents=True, exist_ok=True)
    for stale in files_dir.glob("*.sol"):
        if stale.name not in texts:
            stale.unlink()
    for name, text in texts.items():
        (files_dir / name).write_text(text, encoding="utf8")
    Path(document_path).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")


def load(document_path=DOCUMENT):
    return json.loads(Path(document_path).read_text())


def assemble(overlay, document, category, label_root, out_dir, files_dir=FILES):
    """Write the category's compiled view into ``out_dir``; return the names written
    (unfixed files are left out). Every text is checked against its overlay hash."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    names = []
    for row in composition.entries(document, category):
        entry = overlay["files"][row["origin"]]
        if entry["step"] in ("unfixed", "unbuildable"):
            continue
        if "file" in entry:
            text = (Path(files_dir) / entry["file"]).read_bytes().decode("utf8")
        else:
            text = composition.normalize((Path(label_root) / upstream_path(row["origin"])).read_bytes()).decode("utf8")
        if _sha(text) != entry["sha256"]:
            raise ValueError("compiled text of %s does not match the overlay" % row["origin"])
        target = out_dir / row["name"]
        data = text.encode("utf8")
        if not target.is_file() or target.read_bytes() != data:   # concurrent builds may share it
            partial = target.with_name(".%s.%d" % (target.name, os.getpid()))
            partial.write_bytes(data)
            partial.replace(target)
        names.append(row["name"])
    for stale in out_dir.glob("*.sol"):
        if stale.name not in names:
            stale.unlink()
    return names
