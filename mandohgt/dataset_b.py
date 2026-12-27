"""Dataset B (the DAppSCAN-based set of MANDO-LLM) in upstream MANDO-HGT's layout.

MANDO-HGT builds graphs with Slither, so it reads Dataset B's compiled view
(``hcg.compiled``): every file of the composition (``hcg/datasets/dataset_b.json``)
as compiled, with every line at its original number, so the original line labels
apply unchanged. Files the view could not compile are left out
(``excluded``).

Per category, the run directory holds the sets upstream's scripts expect:

    buggy_curated                  the buggy rows (DAppSCAN + SolidiFI): line level
    curated                        the DAppSCAN buggy rows: the stratum upstream's
                                   line-level split keeps apart (SmartBugs curated in A)
    clean_<n>_buggy_curated_0      every row (n clean): contract level

Labels are the category's own lines (upstream's ``category`` policy): each buggy row
carries the lines its source labels for the category, clean rows none.
"""
import json
import os
from pathlib import Path

from hcg.compiled import build as compiled
from hcg.datasets.registry import DATASET_B
from hcg.sources import composition, repos

REPOSITORIES = ("SolidiFI-benchmark", "DASP-DAppSCAN-datasets", "ge-sc")
LABEL_ROOT = Path(os.environ.get("MANDO_DATA_DIR", compiled.REPO / "data"))
CATEGORIES = tuple(c.name for c in DATASET_B.categories)
COMPILED = ("as-is", "pragma", "imports", "pragma-outside", "imports-relaxed")


def document(dataset="B"):
    if dataset == "B2W":
        from hcg.datasets import dataset_b2w
        return dataset_b2w.document()
    path = compiled.REPO / DATASET_B.composition
    if dataset in ("B2", "B2R"):
        path = path.with_name("dataset_" + dataset.lower() + ".json")
    if dataset not in ("B", "B2", "B2R"):
        raise ValueError(dataset)
    return composition.load(path)


def overlay(dataset="B"):
    if dataset == "B2W":
        from hcg.datasets import dataset_b2w
        return dataset_b2w.overlay()
    if dataset in ("B2", "B2R"):
        return compiled.load(compiled.DOCUMENT.with_name("dataset_" + dataset.lower() + "_compiled.json"))
    return compiled.load()


def files_dir(dataset="B"):
    if dataset == "B2W":          # B2W's texts are addressed relative to B2R's directory
        dataset = "B2R"
    return compiled.FILES.with_name("dataset_" + dataset.lower() + "_compiled") if dataset in ("B2", "B2R") else compiled.FILES


def rows(category, overlay_doc=None, document_doc=None, dataset="B"):
    """(kept rows, excluded rows) of a category: kept rows compiled."""
    overlay_doc = overlay_doc or overlay(dataset)
    kept, excluded = [], []
    for row in composition.entries(document_doc or document(dataset), category):
        (kept if overlay_doc["files"][row["origin"]]["step"] in COMPILED else excluded).append(row)
    return kept, excluded


def clean_count(category, dataset="B"):
    return sum(1 for r in rows(category, dataset=dataset)[0] if r["target"] == 0)


def fetch(label_root=LABEL_ROOT, dataset="B"):
    """The pinned sources the compiled view is assembled from."""
    return repos.ensure(label_root, REPOSITORIES + (("LLMAV",) if dataset in ("B2", "B2R", "B2W") else ()))


def write_sources(category, src_root, node_set, contract_set, label_root=LABEL_ROOT, dataset="B"):
    """Assemble the category's compiled view into ``src_root/<category>/<set>``; safe
    while another build reads it (files are replaced only when they differ)."""
    from mandohgt import graphs
    overlay_doc, document_doc = overlay(dataset), document(dataset)
    base = Path(src_root) / category
    names = compiled.assemble(overlay_doc, document_doc, category, label_root, base / contract_set,
                              files_dir=files_dir(dataset))
    kept, _ = rows(category, overlay_doc, document_doc)
    by_name = {r["name"]: r for r in kept}
    if set(names) != set(by_name):
        raise RuntimeError("%s: assembled files differ from the kept rows" % category)
    line_rows = [r for r in kept if r["target"] == 1 and r.get("line_eligible", True)]
    for subset, chosen in ((node_set, line_rows),
                           ("curated", [r for r in line_rows if r["source"] in ("DAppSCAN", "LLMAV")])):
        target = base / subset
        target.mkdir(parents=True, exist_ok=True)
        wanted = {r["name"] for r in chosen}
        for stale in target.glob("*.sol"):
            if stale.name not in wanted:
                stale.unlink()
        for row in chosen:
            graphs._relink(target / row["name"], base / contract_set / row["name"])
    return names


def vulnerability_entries(category, dataset="B"):
    """The ``vulnerabilities`` list for upstream's generators: per buggy row, its
    labelled lines for the category (lines of the original file = lines of the view)."""
    overlay_doc = overlay(dataset)
    entries = []
    for row in rows(category, overlay_doc, dataset=dataset)[0]:
        if row["target"] != 1:
            continue
        lines = overlay_doc["files"][row["origin"]]["labels"][category]
        entries.append({"name": row["name"], "vulnerabilities": [{"lines": lines, "category": category}]})
    return entries


def edited_lines(category, dataset="B"):
    """{file name: lines holding imported code} (no label may reach a node there)."""
    overlay_doc = overlay(dataset)
    return {row["name"]: sorted({e["line"] for e in overlay_doc["files"][row["origin"]]["edits"]
                                 if e["kind"] == "imports"})
            for row in rows(category, overlay_doc, dataset=dataset)[0]}


def summary():
    """Per category: kept/excluded rows by source and target, for reports."""
    found = {}
    for category in CATEGORIES:
        kept, excluded = rows(category)
        found[category] = dict(
            kept=len(kept), buggy=sum(r["target"] for r in kept),
            excluded=[dict(name=r["name"], source=r["source"], target=r["target"]) for r in excluded])
    return found


if __name__ == "__main__":
    print(json.dumps(summary(), indent=1))
