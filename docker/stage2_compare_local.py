#!/usr/bin/env python3
"""CPU-only comparison of the completed joint follow-up with the published P1-local.

Run with the existing train environment after JOINT_DONE. Inputs are read only.
The result is a separate combined report. No imports from the training pipeline.
"""
import argparse
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
from types import ModuleType

CATS = ("denial_of_service", "arithmetic")
BASE = "P1-local"
ARMS = (BASE, "C", "C-node")
PILOT_ID = "5e6f9988175607ee"
PILOT_COMMIT = "a58a5d127c96887ace05fca186358898af22f909"
# SHA-256 of the sorted SHA256SUMS lines for pilot/P1-local/* and reports/report.json.
PILOT_MANIFEST = "15cf91f213464d3d055169126b8322b3100b3a79ace729ed1aba7929f31c0761"
METRICS = "f0b830760148b2cdbfbfaf8d5b5276b163c9f6a857f043045fa3609c247eaae0"


def check(ok, what):
    if not ok:
        raise ValueError(str(what))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def get_metrics(cache):
    # Use exactly the report implementation checked by the pinned joint launcher.
    path = cache / METRICS
    raw = path.read_bytes()
    check(sha(raw) == METRICS, f"Changed metric implementation: {path}")
    m = ModuleType("joint_metrics")
    exec(compile(raw, str(path), "exec"), m.__dict__)
    return m


def published(pilot):
    names = [f"pilot/{BASE}/{c}/fold-{i}/{name}" for c in CATS for i in range(5)
             for name in ("result.json", "inner_nodes.csv.gz", "nodes.csv.gz")]
    names.append("reports/report.json")
    lines = []
    for name in sorted(names):
        path = pilot / name.split("/", 1)[1]
        lines.append(f"{sha(path.read_bytes())}  {name}\n")
    check(sha("".join(lines).encode()) == PILOT_MANIFEST, "Pilot files differ from " + PILOT_COMMIT)


def aligned(m, folders, k, inner):
    name = "inner_nodes.csv.gz" if inner else "nodes.csv.gz"
    rows = {}
    for arm, folder in folders.items():
        values = sorted(m._read(folder / name), key=lambda r: r["key"])
        check(values and len(values) == len({r["key"] for r in values}), f"Empty or duplicate keys in {folder}/{name}")
        check(all(int(r["fold"]) == k and math.isfinite(float(r["logit"])) and
                  math.isfinite(float(r["local"])) and r["exposed"] in ("0", "1")
                  and r["label"] in ("0", "1") for r in values), f"Invalid rows in {folder}/{name}")
        if arm == BASE:
            check(all(r["logit"] == r["local"] for r in values), f"Invalid local baseline in {folder}")
        else:
            fields = ("key", "file", "label", "source", "split_group", "group", "type")
            check(len(values) == len(rows[BASE]) and
                  all(all(x[f] == y[f] for f in fields) for x, y in zip(values, rows[BASE])),
                  f"Node identity or labels differ in {folder}/{name}")
        rows[arm] = values
    check(all(a["exposed"] == b["exposed"] for a, b in zip(rows["C"], rows["C-node"])),
          "Inconsistent exposure between the two joint arms")
    return rows


def collect(m, pilot, joint, c, k, states):
    folders = {a: (pilot if a == BASE else joint) / a / c / f"fold-{k}" for a in ARMS}
    records = {a: json.loads((p / "result.json").read_text()) for a, p in folders.items()}
    ref = records[BASE]
    for a, item in records.items():
        cfg = item["config"]
        check(sha(json.dumps(cfg, sort_keys=True).encode()) == item["config_sha256"], folders[a])
        check((cfg["arm"]["name"], cfg["category"], cfg["fold"], cfg["seed"], cfg["inner_threshold"]) ==
              (a, c, k, 1, True), f"Unexpected fold config in {folders[a]}")
        check(cfg["arm"]["inputs"] == ["type", "n1", "n2"] and cfg["arm"]["node_loss"] == "orig"
              and cfg["n2"] == ref["config"]["n2"] and
              all(cfg["store"][key] == ref["config"]["store"][key] for key in ("n1", "normalize", "variant")),
              f"Feature configuration differs in {folders[a]}")
        loc = item["audit"]["local"]
        check(all(loc[key] == ref["audit"]["local"][key] for key in ("fit_nodes", "inner_folds", "l2")),
              f"Local solver settings or fitting node count differ in {folders[a]}")
    inner = aligned(m, folders, k, True)
    thresholds = {a: m.inner_thresholds({"inner_nodes": rows}) for a, rows in inner.items()}
    for a, ts in thresholds.items():
        check(math.isclose(ts["node", "ALL"], records[a]["inner"]["thresholds"]["node"], abs_tol=1e-7),
              f"Saved and recomputed inner thresholds differ for {folders[a]}")
    inner_files = {r["file"] for r in inner[BASE]}
    del inner
    outer = aligned(m, folders, k, False)
    ref_rows = outer[BASE]
    check(not any(r["file"] in inner_files for r in ref_rows), "Inner and outer files overlap")
    check(all(len(ref_rows) == r["quick"]["test_nodes"] for r in records.values()), "Test count mismatch")
    common = [x["exposed"] == y["exposed"] == "0" for x, y in zip(ref_rows, outer["C"])]
    different = {x["file"] for x, y in zip(ref_rows, outer["C"]) if x["exposed"] != y["exposed"]}
    audit = dict(fit_nodes=ref["audit"]["local"]["fit_nodes"], test_nodes=len(ref_rows),
                 common_unexposed_nodes=sum(common), differing_exposure_files=len(different), local={})
    for arm, rows in outer.items():
        if arm != BASE:
            diffs = [abs(float(x["local"]) - float(y["logit"])) for x, y in zip(rows, ref_rows)]
            audit["local"][arm] = dict(max_abs=max(diffs), mean_abs=sum(diffs) / len(diffs),
                                        sign_changes=sum((float(x["local"]) > 0) != (float(y["logit"]) > 0)
                                                         for x, y in zip(rows, ref_rows)))
        ts = thresholds[arm]
        for pop in m.POPULATIONS:
            for subset in ("all", "unexposed"):
                selected = [r for r, keep in zip(rows, common)
                            if (subset == "all" or keep) and m.in_population(r["source"], pop)]
                if not selected:
                    continue
                t = ts["node", "ALL"]
                cell = m.node_cell(selected, t, ts.get(("node", pop)))
                scores = {key: cell.get("file_" + key if key in ("top1", "top3", "ifa") else key)
                          for key in m.NODE_METRICS}
                counts = {}
                if pop in ("ALL", "D+L"):
                    counts = {"fixed_f1": m._by_group(selected, 0.), "inner_f1": m._by_group(selected, t)}
                states[arm, c][k, pop, subset] = (scores, counts)
    return audit


def contrasts(m, pilot, joint, bootstrap=1000):
    states = {(a, c): {} for a in ARMS for c in CATS}
    audit = {}
    for c in CATS:
        audit[c] = []
        for k in range(5):
            row = collect(m, pilot, joint, c, k, states)
            audit[c].append(row)
            print(f"MATCHED {c} fold={k} train_nodes={row['fit_nodes']} test_nodes={row['test_nodes']} "
                  f"exposure_diff_files={row['differing_exposure_files']} "
                  f"C_local_max_abs={row['local']['C']['max_abs']:.5g}", flush=True)
    out = []
    for arm in ARMS[1:]:
        for pop in m.POPULATIONS:
            for metric in m.NODE_METRICS:
                n = bootstrap if pop in ("ALL", "D+L") and metric in ("fixed_f1", "inner_f1") else 0
                for subset in ("all", "unexposed"):
                    cmp = m._pilot_compare(states, [(arm, 1), (BASE, -1)], CATS, metric, pop, subset, n)
                    cmp["name"] = f"{arm} - {BASE}"
                    out.append(cmp)
    return out, audit


def combine(m, pilot, joint, dest):
    doc = json.loads((joint / "report.json").read_text())
    check(set(doc["arms"]) == {"B", "C", "C-node"} and len(doc["comparisons"]) == 220 and
          not doc["skipped"], "Wait for the original JOINT_DONE report")
    published(pilot)
    additions, audit = contrasts(m, pilot, joint)
    doc["arms"][BASE] = json.loads((pilot / "report.json").read_text())["arms"][BASE]
    doc["comparisons"].extend(additions)
    doc["local_audit"] = audit
    doc["provenance"] = dict(pilot_commit=PILOT_COMMIT, joint_view=joint.name,
                             joint_report_sha256=sha((joint / "report.json").read_bytes()), exploratory=True)
    check(len(doc["comparisons"]) == 360, "Unexpected comparison count")
    note = ("# Exploratory joint follow-up with the Pilot baseline\n\n"
            "P1-local contributes node predictions only. Each arm retains its own all-source inner threshold. "
            "Unexposed contrasts use nodes unexposed in both arms. The local_audit field in report.json "
            "compares the two frozen local scores with the published Pilot predictions.\n\n")
    md = note + m.markdown(doc, list(CATS))
    dest.mkdir(parents=True, exist_ok=True)
    m._publish(dest / "report.json", json.dumps(doc, sort_keys=True, indent=1, default=float, allow_nan=False))
    m._publish(dest / "report.md", md)
    for row in md.splitlines():
        if " - P1-local | node | D+L |" in row:
            print(row)
    print(f"LOCAL_REPORT_DONE {dest}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--home", type=Path, default=Path(os.environ.get("B2R_HOME", "/root/autodl-tmp/b2r4090")))
    args = ap.parse_args()
    base = args.home / "semgraph-stage2-joint-v1"
    root = base / "auto"
    pilot = args.home / "semgraph-stage2-packed-v1" / "auto" / "reports" / PILOT_ID
    check((root / "latest.json").is_file(), "Wait for JOINT_DONE before running this report")
    key = json.loads((root / "latest.json").read_text())["view"]
    check(len(key) == 16 and all(x in "0123456789abcdef" for x in key), "Invalid joint view ID")
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[var] = "1"
    with (root / ".compare-local.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        combine(get_metrics(base / "src-cache"), pilot, root / "reports" / key, root / "with-local" / key)


if __name__ == "__main__":
    main()
