"""Check the DAppSCAN candidate archive offline with the Python 3.8+ standard library."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
VAL = ROOT / "validation"
PREFIX = "DAppSCAN_26_"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def csv_rows(name):
    with (VAL / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check_files(manifest):
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf8").splitlines():
        digest, name = line.split("  ", 1)
        require(sha((ROOT / name).read_bytes()) == digest, name + " checksum mismatch")
    sources = ROOT / "dataset_b_repaired"
    wanted = {item["file"] for item in manifest["accepted"].values()}
    found = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.sol")}
    require(len(wanted) == 26 and found == {"dataset_b_repaired/" + x for x in wanted},
            "Unexpected Solidity file set")
    require(sha((ROOT / "DATASET_B_REPAIR_AUDIT.md").read_bytes()) ==
            manifest["original_report_sha256"], "Claude report mismatch")
    edited = 0
    for item in manifest["accepted"].values():
        name = item["file"]
        raw = (sources / name).read_bytes()
        require(sha(raw) == item["sha256"], name)
        lines = raw.decode("utf8").split("\n")
        labels = {n for ns in item["labels"].values() for n in ns}
        require(labels and min(labels) > 0 and max(labels) <= len(lines), name)
        for edit in item["edits"]:
            number = edit["line"]
            expected = edit.get("after_sha256", sha(edit.get("after", "").encode()))
            require(sha(lines[number - 1].encode()) == expected, name + " edited line")
            require(edit["labelled"] == (number in labels), name + " label overlap")
            edited += int(edit["labelled"])
            lines[number - 1] = edit["before"]
        require(sha("\n".join(lines).encode()) == item["normalized_sha256"], name + " undo")
    require(edited == 6, "Unexpected number of edited labelled lines")


def check_evidence(manifest):
    with ZipFile(VAL / (PREFIX + "V3s_Evidence.zip")) as archive:
        require(archive.testzip() is None and len(archive.namelist()) == 14, "Archive CRC or count")
        name = PREFIX + "V3s_Check.csv"
        require(archive.read(name) == (VAL / name).read_bytes(), "Graph CSV differs from archive")
        metadata = json.loads(archive.read("inputs.json"))
        runs = json.loads(archive.read("runs.json"))
        refs = json.loads(archive.read("parser_and_features.json"))
        nodes = list(csv.reader(io.StringIO(archive.read("positive_nodes.csv").decode("utf-8-sig"))))[1:]
    require(metadata["source_patch_sha256"] == manifest["source_patch_sha256"], "Patch mismatch")
    accepted = manifest["accepted"]
    inputs = metadata["inputs"]
    require(len(inputs) == len(accepted) == 26 and {x["origin"] for x in inputs} == set(accepted),
            "Input inventory")
    expected = set()
    for x in inputs:
        entry = accepted[x["origin"]]
        for field in ("file", "sha256", "normalized_sha256", "labels", "compiler",
                      "crytic_compile", "solc_args"):
            require(x[field] == entry[field], x["name"] + " " + field)
        for j, category in enumerate(x["labels"]):
            for cc in (0, 4):
                for opt in (0, 1):
                    for seed in (1, 2):
                        key = "{:02d}_{}_{}_{}_{}".format(x["index"], j, cc, opt, seed)
                        expected.add(key)
                        b = runs[key]["build"]
                        actual = (b["source_sha"], b["category"], b["cc"], b["opt"], b["seed"], b["sl"])
                        require(actual == (x["sha256"], category, "0.2." + str(cc), opt, seed, "0.8.0"), key)
                        if "graph" in runs[key]:
                            graph = runs[key]["graph"]
                            require(graph["labels"] == graph["broad"] == x["labels"][category], key)
                            require(graph["scores_same"] and graph["H0"] == graph["H3"], key)
    require(set(runs) == expected and len(expected) == 216, "Incomplete configuration matrix")
    require(sum("graph" in r for r in runs.values()) == 158, "Successful run count")
    # The two historical CSVs use Chinese headers. Read their original column order.
    with (VAL / (PREFIX + "Label_Evidence.csv")).open(encoding="utf-8-sig", newline="") as stream:
        reviews = list(csv.reader(stream))[1:]
    by_pair = {(row[19], row[1]): row for row in reviews}
    summary = csv_rows("summary.csv")
    require(len(summary) == len(by_pair) == len(reviews) == 27, "Review count")
    counts, grades = Counter(), Counter()
    groups = defaultdict(list)
    for row in nodes:
        groups[row[0]].append(row)
    for row in summary:
        key = row["run_key"]
        x = inputs[int(key.split("_")[0])]
        item = by_pair.pop((x["sha256"], row["category"]))
        require(row["source_sha256"] == x["sha256"] and row["source_filename"] == x["file"], key)
        require(item[18] == x["normalized_sha256"] and item[0] == row["file"], key)
        require(item[3] == row["label_support"], key)
        grades[item[3]] += 1
        run = runs[key]
        require(row["solc"] == x["compiler"] and row["crytic_compile"] == run["build"]["cc"]
                == x["crytic_compile"], key)
        require(int(row["optimize"]) == run["build"]["opt"] == int("--optimize" in x["solc_args"]), key)
        counts[row["strict_coverage"]] += 1
        if "graph" not in run:
            require(row["file"] == "ConsiderationPure.sol" and row["strict_coverage"] == "strict_failure", key)
            continue
        g = run["graph"]
        ref = refs[key + "/ref"]
        require(ref["store_eq"] and ref["source_eq"] and ref["source_direct"] == g["direct"], key)
        hits = groups.pop(key)
        direct = {int(n) for h in hits if h[10] == "1" for n in h[9].split(",")}
        require(direct == set(g["direct"]) and len(hits) == g["positive"], key)
        status = "full_statement" if direct == set(g["labels"]) else "contract_only"
        require(row["strict_coverage"] == status, key)
        for field, value in (("labelled_lines", len(g["labels"])), ("direct_lines", len(direct)),
                             ("any_node_lines", len(g["broad"])), ("positive_nodes", len(hits)),
                             ("v3s_nodes", g["v3"]["nodes"]), ("v3s_edges", g["v3"]["edges"])):
            require(int(row[field]) == value, key + " " + field)
    require(not groups and not by_pair and len(nodes) == 299, "Unmatched evidence")
    require(grades == Counter(A=10, B=9, C=8), "Label review totals")
    require(counts == Counter(full_statement=11, contract_only=15, strict_failure=1), "Coverage totals")


def check_parent(entries):
    data = ROOT.parents[1] / "hcg" / "datasets"
    parent = json.loads((data / "dataset_b_compiled.json").read_bytes())["files"]
    overlay = json.loads((data / "dataset_b2r_compiled.json").read_bytes())["files"]
    official = json.loads((data / "dataset_b2r.json").read_bytes())["categories"]
    origins = {r["origin"] for category in official.values() for r in category["contracts"]}
    require(not (set(entries) & (origins | set(overlay))), "Candidate origin already present in B2R")
    for origin, entry in entries.items():
        record = parent[origin]
        require((record["sha256"], record["labels"], record["step"]) ==
                (entry["origin_sha256"], entry["labels"], entry["previous_step"]), origin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-parent", action="store_true", help="Also read the three sibling dataset manifests")
    args = parser.parse_args()
    doc = json.loads((ROOT / "dataset_b_repaired.json").read_bytes())
    check_files(doc)
    check_evidence(doc)
    print("Archive OK: 26 sources, 27 pairs, 216 archived runs (158 passed), 299 positive nodes")
    print("Strict coverage by pair: 11 full statement, 15 contract only, 1 expected failure")
    if args.check_parent:
        check_parent(doc["accepted"])
        print("Dataset B origin hashes and labels match. No candidate origin in B2R.")
