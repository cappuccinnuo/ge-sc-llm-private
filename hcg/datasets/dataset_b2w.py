"""Dataset B2W: B2R with SmartBugs Wild counterparts for the DAppSCAN positives.

B2W is stored as a difference from the frozen B2R, so nothing in B2R is copied or edited:

* every B2R row is kept unchanged except the ``DAppSCAN-clean`` negatives, which are removed;
* ``b2w/dappscan_additions.json`` adds the repaired DAppSCAN files that passed the audit;
* ``b2w/wild_clean/<category>.csv`` adds one new SmartBugs Wild contract per DAppSCAN positive.

``document()`` and ``overlay()`` compose the result in memory and check every input
hash. Their layout is that of ``dataset_b2r.json`` and ``dataset_b2r_compiled.json``;
``python -m hcg.datasets.dataset_b2w write --out DIR`` writes them as files, and
``python -m hcg.datasets.dataset_b2w check --label-root DATA`` checks the sources too.

A negative's family is its ``pairs_with`` field. Its ``source`` no longer decides it:
Wild contracts are paired with SolidiFI (B2R's 50 per category) and with DAppSCAN (new).
"""
import argparse
import collections
import copy
import csv
import functools
import hashlib
import json
from pathlib import Path

from hcg.sources import composition
from hcg.sources.english_paths import upstream_path

DIR = Path(__file__).resolve().parent
REPO = DIR.parents[1]
HERE = DIR / "b2w"
POOL = "ge-sc/data/smartbugs-wild-clean-contracts"
NAME = "B2W"
CATEGORIES = ("access_control", "arithmetic", "denial_of_service", "front_running", "reentrancy",
              "time_manipulation", "unchecked_low_level_calls")
PARENT_SHA256 = {
    "dataset_b2r.json": "c1f2c5feedec0612caa5ea0e8533f937317214d32946712f67bebe440ffa8f9f",
    "dataset_b2r_compiled.json": "9ca8d22e4df6bdd8c77cda0bff7b59ea45520c074beae6ac1ff1cfe6816ac582",
}
FAMILIES = ("SolidiFI", "DAppSCAN", "LLMAV")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def parent():
    """(B2R document, B2R overlay), refused if either file has changed."""
    found = []
    for name, digest in PARENT_SHA256.items():
        data = (DIR / name).read_bytes().replace(b"\r\n", b"\n")
        if _sha(data) != digest:
            raise ValueError("%s is not the frozen B2R file B2W was built from" % name)
        found.append(json.loads(data.decode("utf8")))
    return tuple(found)


def family(row):
    """The vulnerable source a row belongs to: its own (positives) or its counterpart's."""
    return row["source"] if row["target"] else row["pairs_with"]


def additions():
    return json.loads((HERE / "dappscan_additions.json").read_text(encoding="utf8"))["files"]


def wild_rows(category):
    with (HERE / "wild_clean" / (category + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


@functools.lru_cache(maxsize=1)
def _compose():
    document, overlay = (copy.deepcopy(x) for x in parent())
    files = overlay["files"]
    accepted = additions()
    for category in CATEGORIES:
        group = document["categories"][category]
        rows = [r for r in group["contracts"] if r["source"] != "DAppSCAN-clean"]
        removed = [r for r in group["contracts"] if r["source"] == "DAppSCAN-clean"]
        for f in accepted:
            if category not in f["labels"]:
                continue
            rows.append(dict(name=f["name"], origin=f["origin"], origin_sha256=f["origin_sha256"], sha256=f["sha256"],
                             source="DAppSCAN", target=1, project=f["project"], split_group=f["split_group"],
                             swc=f["swc"][category], line_eligible=f["line_eligible"][category],
                             cohort="audited_repair_2026_12", labels=["hcg/datasets/b2w/dappscan_additions.json"]))
            files[f["origin"]] = dict(source="DAppSCAN", name=f["name"], step=f["step"], compiler=f["compiler"],
                                      edits=f["edits"], sources=[], sha256=f["compiled_sha256"], file="../../../" + f["path"],
                                      graph_nodes=f["graph_nodes"], labels=f["labels"])
        for w in wild_rows(category):
            origin = POOL + "/" + w["name"]
            if origin in files:
                raise ValueError("Wild contract used twice: " + w["name"])
            rows.append(dict(name=w["name"], origin=origin, origin_sha256=w["origin_sha256"], sha256=w["sha256"],
                             source="SmartBugs-Wild-clean", target=0, pairs_with="DAppSCAN", split_group=origin,
                             cohort="wild_for_dappscan_2026_12"))
            files[origin] = dict(source="SmartBugs-Wild-clean", name=w["name"], step="as-is", compiler=w["compiler"],
                                 edits=[], sources=[], sha256=w["sha256"],
                                 graph_nodes=dict(cfg=int(w["cfg"]), cg=int(w["cg"])))
        rows.sort(key=lambda r: r["name"])
        group["contracts"] = rows
        group["excluded"] = group["excluded"] + [
            dict(name=r["name"], origin=r["origin"], source=r["source"],
                 reason="replaced_in_B2W: file has labelled weaknesses of other categories") for r in removed]
        positives = sum(r["target"] for r in rows)
        group["counts"] = dict(
            contracts=len(rows), vulnerable_contracts=positives, clean=len(rows) - positives,
            line_contracts=sum(r["target"] and r.get("line_eligible", True) for r in rows),
            by_source=dict(collections.Counter(r["source"] for r in rows)),
            by_family={"%s%s" % (n, s): sum(family(r) == n and r["target"] == t for r in rows)
                       for n in FAMILIES for t, s in ((1, "+"), (0, "-"))})
    used = {r["origin"] for g in document["categories"].values() for r in g["contracts"]}
    overlay["files"] = {o: files[o] for o in sorted(used)}
    overlay["dataset"] = document["dataset"] = NAME
    document["rules"] = document["rules"] + [
        "B2W: DAppSCAN-clean negatives removed; every other B2R row unchanged.",
        "B2W: repaired DAppSCAN positives added only where the audit report and the snapshot's code both support the label "
        "(b2w/audit_dappscan_26.csv).",
        "B2W: one new SmartBugs Wild contract per DAppSCAN positive, used in one category only, screened and matched on CFG size "
        "(b2w/HANDOVER.md). A negative's family is pairs_with."]
    document["provenance"] = dict(document["provenance"], parent_b2r_sha256=dict(PARENT_SHA256))
    verify(document, overlay)
    return document, overlay


def document():
    return copy.deepcopy(_compose()[0])


def overlay():
    return copy.deepcopy(_compose()[1])


def verify(doc, ov):
    """Structure: balance per family, unique files, labels only on positives, B2R rows intact."""
    old, old_ov = parent()
    seen_new = set()
    for category in CATEGORIES:
        rows = doc["categories"][category]["contracts"]
        assert len({r["name"] for r in rows}) == len(rows) == len({r["origin"] for r in rows}), category
        assert not any(r["source"] == "DAppSCAN-clean" for r in rows), category
        count = collections.Counter((family(r), r["target"]) for r in rows)
        assert all(count[f, 1] == count[f, 0] for f in FAMILIES), (category, count)
        kept = {r["origin"]: r for r in old["categories"][category]["contracts"] if r["source"] != "DAppSCAN-clean"}
        now = {r["origin"]: r for r in rows}
        assert all(now[o] == r for o, r in kept.items()), category
        for r in rows:
            entry = ov["files"][r["origin"]]
            assert entry["graph_nodes"]["cfg"] > 0 and entry["graph_nodes"]["cg"] > 0, r["origin"]
            assert bool(entry.get("labels", {}).get(category)) == bool(r["target"]), (category, r["origin"])
            if r["origin"] not in kept:
                if not r["target"]:
                    assert r["origin"] not in seen_new and r["origin"] not in old_ov["files"], r["origin"]
                    seen_new.add(r["origin"])
                else:
                    assert r["origin"] not in old_ov["files"], r["origin"]
    for origin, entry in ov["files"].items():
        if origin in old_ov["files"]:
            assert entry == old_ov["files"][origin], origin


def check_sources(label_root):
    """Every new row's source and compiled text match the recorded hashes."""
    doc, ov = _compose()
    old = set(parent()[1]["files"])
    n = 0
    rows = {r["origin"]: r for g in doc["categories"].values() for r in g["contracts"]}
    for origin in sorted(set(rows) - old):
        row, entry = rows[origin], ov["files"][origin]
        data = (Path(label_root) / upstream_path(origin)).read_bytes()
        assert _sha(data) == row["origin_sha256"], origin
        text = composition.normalize(data)
        assert _sha(text) == row["sha256"], origin
        if "file" in entry:
            text = (DIR / "dataset_b2r_compiled" / entry["file"]).read_bytes()
        assert _sha(text) == entry["sha256"], origin
        n += 1
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("summary", "check", "write"))
    p.add_argument("--label-root", default=str(REPO / "data"))
    p.add_argument("--out", default="data/b2w")
    a = p.parse_args()
    doc, ov = _compose()
    if a.step == "check":
        print("new files checked:", check_sources(a.label_root))
    elif a.step == "write":
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        for name, value in (("dataset_b2w.json", doc), ("dataset_b2w_compiled.json", ov)):
            (out / name).write_text(json.dumps(value, indent=1, sort_keys=True) + "\n", encoding="utf8")
            print(out / name, _sha((out / name).read_bytes()))
    for category in CATEGORIES:
        print(category, json.dumps(doc["categories"][category]["counts"], sort_keys=True))
    print("distinct files:", len(ov["files"]))


if __name__ == "__main__":
    main()
