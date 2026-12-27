"""Choose the SmartBugs Wild negatives of B2W: screen, graph gate, draw.

    python -m hcg.datasets.b2w.select_wild screen --label-root DATA --scrawld DIR --out WORK
    python -m hcg.datasets.b2w.select_wild gate   --label-root DATA --store SOLC --out WORK --workers 2
    python -m hcg.datasets.b2w.select_wild draw   --label-root DATA --out WORK

``screen`` and ``draw`` need Python 3.8+ only; ``gate`` runs in the faithful graph
environment (Slither 0.8.0, crytic-compile 0.2.0). HANDOVER.md explains each rule.
"""
import argparse
import collections
import concurrent.futures
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from hcg.compiled import build as compiled, check, pragma
from hcg.datasets import dedup
from hcg.datasets.b2w import screen as rules
from hcg.sources import composition
from hcg.sources.english_paths import upstream_path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
POOL = "ge-sc/data/smartbugs-wild-clean-contracts"
CATEGORIES = ("access_control", "arithmetic", "denial_of_service", "front_running", "reentrancy",
              "time_manipulation", "unchecked_low_level_calls")
THRESHOLD = 0.9
TOKEN_WEIGHT = 1.0       # cost of a token/non-token mismatch, in units of log CFG size
MIN_CONFLICT = 60        # characters: shorter functions (getters) carry no evidence
SCRAWLD_OURS = {"ARTHM", "DOS", "RENT", "TimeM", "TimeO", "TX-Origin", "UE"}   # LE (locked ether) is not a B2R category
ADDRESS = re.compile(r"0x[0-9a-fA-F]{40}")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def _write(path, value):
    Path(path).write_text(json.dumps(value, indent=1, sort_keys=True) + "\n", encoding="utf8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _text(path):
    return composition.normalize(Path(path).read_bytes()).decode("utf8", "replace")


def parent():
    from hcg.datasets import dataset_b2w
    return dataset_b2w.parent()


def existing(label_root):
    """{name: [texts]} of all code already used: B2R (source and compiled view), every LLMAV
    contract, Dataset A, and the accepted DAppSCAN files."""
    document, overlay = parent()
    texts = {}
    for origin, entry in overlay["files"].items():
        views = [_text(Path(label_root) / upstream_path(origin))]
        if "file" in entry:
            views.append(_text(REPO / "hcg/datasets/dataset_b2r_compiled" / entry["file"]))
        texts["B2R:" + origin] = views
    for path in sorted((Path(label_root) / "LLMAV/contracts").glob("*/**/*.sol")):
        texts["LLMAV:" + str(path.relative_to(Path(label_root) / "LLMAV"))] = [_text(path)]
    for path in sorted((REPO / "experiments/ge-sc-data/source_code").glob("*/**/*.sol")):
        texts["A:" + str(path.relative_to(REPO / "experiments/ge-sc-data/source_code"))] = [_text(path)]
    for row in _read(HERE / "dappscan_additions.json")["files"]:
        texts["NEW:" + row["origin"]] = [_text(REPO / row["path"])]
    return texts


class Seen:
    """Exact code keys and shingle sets, compared by exact Jaccard after a size filter."""

    def __init__(self):
        self.keys, self.by_size = {}, collections.defaultdict(list)

    def add(self, name, text):
        self.keys.setdefault(dedup.code_key(text), name)
        grams = dedup.shingles(text)
        self.by_size[len(grams)].append((name, grams))

    def match(self, text):
        key = dedup.code_key(text)
        if key in self.keys:
            return 1.0, self.keys[key]
        grams, best = dedup.shingles(text), (0.0, None)
        n = len(grams)
        for size in range(int(n * THRESHOLD), int(n / THRESHOLD) + 2):
            for name, other in self.by_size.get(size, ()):
                s = dedup.jaccard(grams, other)
                if s > best[0]:
                    best = (s, name)
        return best


def labelled_functions():
    """{category: {function text: origin}} of functions that hold a labelled line in B2R or B2W."""
    document, overlay = parent()
    found = {c: {} for c in CATEGORIES}
    root = labelled_functions.label_root
    items = [(o, _text(Path(root) / upstream_path(o)), e.get("labels", {})) for o, e in overlay["files"].items()]
    items += [(r["origin"], _text(REPO / r["path"]), r["labels"]) for r in _read(HERE / "dappscan_additions.json")["files"]]
    for origin, text, labels in items:
        if not labels:
            continue
        for _, first, last, body in rules.functions(text):
            for category, lines in labels.items():
                if len(body) >= MIN_CONFLICT and any(first <= n <= last for n in lines):
                    found[category].setdefault(body, origin)
    return found


def screen(label_root, scrawld, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    labelled_functions.label_root = label_root
    used = existing(label_root)
    addresses = {a.lower() for name in used for a in ADDRESS.findall(name)}
    seen = Seen()
    for name, views in used.items():
        for view in views:
            seen.add(name, view)
    flags = collections.defaultdict(set)
    for line in (Path(scrawld) / "data/scrawld_res_all.txt").read_text().splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[1] in SCRAWLD_OURS:
            flags[fields[0][:42].lower()].add(fields[1] + ":" + fields[-1])
    vulnerable = labelled_functions()
    manual = collections.defaultdict(dict)
    with (HERE / "manual_exclusions.csv").open(encoding="utf8", newline="") as f:
        for r in csv.DictReader(f):
            manual[r["name"]][r["category"]] = "manual exclusion"
    rows = []
    for path in sorted((Path(label_root) / POOL).glob("*.sol")):
        text, address = _text(path), path.stem.lower()
        row = dict(name=path.name, origin_sha256=_sha(path.read_bytes()), sha256=_sha(text.encode("utf8")),
                   reason=None, match=None, similarity=None, rejected={})
        rows.append(row)
        if address in addresses:
            row["reason"] = "address already used"
            continue
        if flags.get(address):
            row.update(reason="flagged by ScrawlD tools", match=" ".join(sorted(flags[address])))
            continue
        similarity, name = seen.match(text)
        if similarity >= THRESHOLD:
            row.update(reason="exact duplicate" if similarity == 1.0 else "near duplicate", match=name,
                       similarity=round(similarity, 4))
            continue
        rejected = rules.rejections(text)
        rejected.update(manual.get(path.name, {}))
        for _, _, _, body in rules.functions(text):
            for category in CATEGORIES:
                if body in vulnerable[category]:
                    rejected.setdefault(category, "same function is labelled vulnerable in " + vulnerable[category][body])
        row["rejected"] = rejected
        seen.add("W:" + path.name, text)          # later pool files may not repeat this one
    _write(out / "screen.json", rows)
    print(collections.Counter(r["reason"] or "eligible" for r in rows))
    print({c: sum(not r["reason"] and c not in r["rejected"] for r in rows) for c in CATEGORIES})


def _gate(task):
    name, text, store = task
    version = pragma.upstream_version(text)
    if not (Path(store) / ("solc-" + version)).exists():
        version = pragma.FALLBACK
    with tempfile.TemporaryDirectory() as directory:
        d = Path(directory)
        (d / name).write_text(text, encoding="utf8")
        _write(d / "job.json", dict(name=name, source=str(d / name), store=str(Path(store).resolve()), sem=str(REPO),
                                    compiler=version, expected_counts=[0, 0], labels={}))
        try:
            done = subprocess.run([sys.executable, "-m", "hcg.datasets.b2_graph_check", str(d / "job.json"),
                                   str(d / "out.json")], cwd=d, capture_output=True, text=True, timeout=300,
                                  env=dict(os.environ, PYTHONPATH=str(REPO), PYTHONHASHSEED="0"))
        except subprocess.TimeoutExpired:
            return name, dict(ok=False, compiler=version, error="timeout")
        if done.returncode:
            return name, dict(ok=False, compiler=version, error=done.stderr.strip().splitlines()[-1][:200])
        g = _read(d / "out.json")
    ok = bool(g["merge_pass"] and g["semgraph_pass"] and g.get("per_file_99_percent_gate")
              and g["cfg_nodes"] and g["cg_nodes"])
    return name, dict(ok=ok, compiler=version, cfg=g["cfg_nodes"], cg=g["cg_nodes"], statements=g.get("statement_nodes"),
                      matched=g.get("matched_nodes"), error=None if ok else g.get("semgraph_error", "coverage"))


def gate(label_root, store, out, workers):
    """Compile every screened contract unchanged and build CFG, CG and V1-V3 (resumable)."""
    out = Path(out)
    log = out / "gate.jsonl"
    done = {json.loads(x)["name"] for x in log.read_text().splitlines()} if log.exists() else set()
    todo = [r["name"] for r in _read(out / "screen.json") if not r["reason"] and r["name"] not in done]
    tasks = ((n, _text(Path(label_root) / POOL / n), store) for n in todo)
    with concurrent.futures.ThreadPoolExecutor(workers) as pool, log.open("a") as f:
        for i, (name, result) in enumerate(pool.map(_gate, tasks), 1):
            f.write(json.dumps(dict(result, name=name), sort_keys=True) + "\n")
            f.flush()
            if i % 100 == 0:
                print(i, "/", len(todo), flush=True)


def is_token(text):
    """The file implements ERC-20/721 transferFrom."""
    return bool(re.search(r"function\s+transferFrom\b[^;{]*\{", rules.blank(text)))


def draw(label_root, out, weight=TOKEN_WEIGHT):
    """One distinct Wild contract per DAppSCAN positive, by one optimal assignment over all categories.

    The cost of a pair is the distance between log CFG node counts, plus ``weight`` when only one
    of the two is a token contract. A contract is never offered to a category that rejected it.
    Size and token type are matched because Wild differs from DAppSCAN in both; Solidity version
    differs too but cannot be matched (Wild is 0.4/0.5). Seeded noise far below any real
    difference breaks ties."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    out = Path(out)
    document, overlay = parent()
    new = _read(HERE / "dappscan_additions.json")["files"]
    gates = {g["name"]: g for g in map(json.loads, (out / "gate.jsonl").read_text().splitlines())}
    rows = {r["name"]: r for r in _read(out / "screen.json")}
    pool = sorted(n for n, r in rows.items() if not r["reason"] and gates.get(n, {}).get("ok"))
    eligible = {c: {n for n in pool if c not in rows[n]["rejected"]} for c in CATEGORIES}
    positives = []
    for c in CATEGORIES:
        found = [(r["name"], overlay["files"][r["origin"]]["graph_nodes"]["cfg"], _text(Path(label_root) / upstream_path(r["origin"])))
                 for r in document["categories"][c]["contracts"] if r["source"] == "DAppSCAN"]
        found += [(r["name"], r["graph_nodes"]["cfg"], _text(Path(label_root) / upstream_path(r["origin"]))) for r in new if c in r["labels"]]
        positives += [(c, name, size, is_token(text)) for name, size, text in sorted(found)]
    size = np.log([gates[n]["cfg"] for n in pool])
    token = np.array([is_token(_text(Path(label_root) / POOL / n)) for n in pool])
    cost = np.array([np.abs(size - np.log(s)) + weight * (token != t) for _, _, s, t in positives])
    cost += np.random.RandomState(1).uniform(0, 1e-6, cost.shape)
    for i, (c, _, _, _) in enumerate(positives):
        cost[i, [j for j, n in enumerate(pool) if n not in eligible[c]]] = 1e6
    chosen = []
    for i, j in zip(*linear_sum_assignment(cost)):
        if cost[i, j] >= 1e6:
            raise SystemExit("not enough candidates")
        n = pool[j]
        chosen.append(dict(category=positives[i][0], name=n, origin_sha256=rows[n]["origin_sha256"], sha256=rows[n]["sha256"],
                           compiler=gates[n]["compiler"], cfg=gates[n]["cfg"], cg=gates[n]["cg"], matched_to=positives[i][1]))
    pick = {r["name"] for r in chosen}
    balance = dict(token_weight=weight, positives_token_share=round(float(np.mean([p[3] for p in positives])), 3),
                   negatives_token_share=round(float(np.mean([t for n, t in zip(pool, token) if n in pick])), 3),
                   positives_median_cfg=int(np.median([p[2] for p in positives])),
                   negatives_median_cfg=int(np.median([r["cfg"] for r in chosen])))
    print(balance)
    fields = ["name", "origin_sha256", "sha256", "compiler", "cfg", "cg", "matched_to"]
    folder = HERE / "wild_clean"
    folder.mkdir(exist_ok=True)
    for c in CATEGORIES:
        with (folder / (c + ".csv")).open("w", newline="") as f:
            w = csv.DictWriter(f, fields, extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows(sorted((r for r in chosen if r["category"] == c), key=lambda r: r["name"]))
    _write(HERE / "selection_summary.json", dict(
        pool=len(rows), outcomes=dict(collections.Counter(r["reason"] or "eligible" for r in rows.values())),
        gate=dict(tested=len(gates), passed=sum(g["ok"] for g in gates.values())),
        eligible_after_all_rules={c: len(eligible[c]) for c in CATEGORIES},
        rejected_by_category_rule={c: dict(collections.Counter(
            re.sub(r" in .*", " in B2R/B2W", r["rejected"][c]) if "labelled vulnerable" in r["rejected"][c] else r["rejected"][c]
            for r in rows.values() if not r["reason"] and c in r["rejected"])) for c in CATEGORIES},
        selected={c: sum(r["category"] == c for r in chosen) for c in CATEGORIES}, selected_total=len(chosen), balance=balance))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("screen", "gate", "draw"))
    p.add_argument("--label-root", required=True)
    p.add_argument("--scrawld")
    p.add_argument("--store")
    p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=2)
    a = p.parse_args()
    if a.step == "screen":
        screen(a.label_root, a.scrawld, a.out)
    elif a.step == "gate":
        gate(a.label_root, a.store, a.out, a.workers)
    else:
        draw(a.label_root, a.out)


if __name__ == "__main__":
    main()
