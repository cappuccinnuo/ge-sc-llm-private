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


def document():
    return composition.load(compiled.REPO / DATASET_B.composition)


def overlay():
    return compiled.load()


def rows(category, overlay_doc=None, document_doc=None):
    """(kept rows, excluded rows) of a category: kept rows compiled."""
    overlay_doc = overlay_doc or overlay()
    kept, excluded = [], []
    for row in composition.entries(document_doc or document(), category):
        (kept if overlay_doc["files"][row["origin"]]["step"] in COMPILED else excluded).append(row)
    return kept, excluded


def clean_count(category):
    return sum(1 for r in rows(category)[0] if r["target"] == 0)


def fetch(label_root=LABEL_ROOT):
    """The pinned sources the compiled view is assembled from."""
    return repos.ensure(label_root, REPOSITORIES)


def write_sources(category, src_root, node_set, contract_set, label_root=LABEL_ROOT):
    """Assemble the category's compiled view into ``src_root/<category>/<set>``; safe
    while another build reads it (files are replaced only when they differ)."""
    from mandohgt import graphs
    overlay_doc, document_doc = overlay(), document()
    base = Path(src_root) / category
    names = compiled.assemble(overlay_doc, document_doc, category, label_root, base / contract_set)
    kept, _ = rows(category, overlay_doc, document_doc)
    by_name = {r["name"]: r for r in kept}
    if set(names) != set(by_name):
        raise RuntimeError("%s: assembled files differ from the kept rows" % category)
    for subset, chosen in ((node_set, [r for r in kept if r["target"] == 1]),
                           ("curated", [r for r in kept if r["target"] == 1 and r["source"] == "DAppSCAN"])):
        target = base / subset
        target.mkdir(parents=True, exist_ok=True)
        wanted = {r["name"] for r in chosen}
        for stale in target.glob("*.sol"):
            if stale.name not in wanted:
                stale.unlink()
        for row in chosen:
            graphs._relink(target / row["name"], base / contract_set / row["name"])
    return names


def vulnerability_entries(category):
    """The ``vulnerabilities`` list for upstream's generators: per buggy row, its
    labelled lines for the category (lines of the original file = lines of the view)."""
    overlay_doc = overlay()
    entries = []
    for row in rows(category, overlay_doc)[0]:
        if row["target"] != 1:
            continue
        lines = overlay_doc["files"][row["origin"]]["labels"][category]
        entries.append({"name": row["name"], "vulnerabilities": [{"lines": lines, "category": category}]})
    return entries


def edited_lines(category):
    """{file name: lines holding imported code} (no label may reach a node there)."""
    overlay_doc = overlay()
    return {row["name"]: sorted({e["line"] for e in overlay_doc["files"][row["origin"]]["edits"]
                                 if e["kind"] == "imports"})
            for row in rows(category, overlay_doc)[0]}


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
