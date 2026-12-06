"""LLMAV as an extension of Dataset B: which of its contracts are usable, and why not.

LLMAV is the dataset of Salzano et al., "An empirical analysis of vulnerability
detection tools for Solidity smart contracts using line level manually annotated
vulnerabilities" (EMSE 2026, arXiv 2505.15756; ORACAL calls it LLMAV): 2,182
Etherscan contracts with manual line labels in the DASP classes, from three sources
(the paper's Table 8):

    smartbugs_results   1,501 of SmartBugs Wild, sampled where two tools flag a class
    zeus_vulnerable/safe  538 of the ZEUS benchmark (Kalra et al., NDSS 2018)
    smartbugs_curated     143 of SmartBugs Curated

``vet`` applies, to every row of the authors' label table (pinned in
``hcg.sources.repos``, "LLMAV"), the rules below in order; the first that fails
decides the reason a contract is left out, and every finding is recorded.

    R1 source    the row names exactly one shipped file, it decodes as UTF-8, every
                 label item parses, duplicate rows agree, and the code equals its
                 stated source (SmartBugs Wild; CGT's Etherscan copy for ZEUS)
    R2 labels    every labelled line lies in the file and is code that is not a brace
                 or an event; a function header marks its function (access control:
                 the declaration itself; another class: the body must show it); a
                 statement with no lexical cue of its class is read by hand
                 (LABEL_VERDICTS below) and one wrong label leaves the contract out
    R3 Dataset A SmartBugs Curated is Dataset A's; any contract whose code (comments,
                 whitespace and pragmas aside) equals, or is a near duplicate
                 (Jaccard >= 0.9 of token 5-grams, ``dedup``) of, a Dataset A file
    R4 Dataset B the same against every Dataset B file (``dataset_b.json``)
    R5 copies    contracts of LLMAV with the same code: one is kept if their labels
                 agree line for line, else all are left out; near duplicates inside
                 LLMAV are kept and share a ``group`` (folds keep a group together)
    R6 stages    every stage of the MANDO-LLM side reads it (``dataset_b.readable``:
                 HCG builder, DFG front end, EdgeSem guard mapping), as for B
    R7 compile   Dataset B's repair steps (``hcg.compiled.repair``: as-is, pinned
                 pragma, pragma outside its range) with every native solc release
    R8 Slither   Slither 0.8.0 and upstream MANDO-HGT's generators build it in the
                 faithful environment (``hcg.compiled.check.generator_check``); a
                 release they fail under is refused and the next one tried, as for B

A contract that passes is ``viable``. Its labels stay as the authors gave them; for
each class the record says whether its lines reach a node of the HCG graph
(``statement`` rule, as Dataset B) and of the Slither CFG, so line-level use can be
decided per graph. A contract with no label is a reviewed negative (the authors
needed two evaluators for "not vulnerable"); one with only bad randomness or short
address labels is a negative for the seven classes and is marked ``other_only``.

``audit`` measures how far the data can be trusted, from sources other than LLMAV:

    A1 provenance    SmartBugs Results files against SmartBugs Wild; ZEUS files against
                     the Etherscan copies in CGT (Di Angelo and Salzer)
    A2 Curated       labels on SmartBugs Curated against SmartBugs' own annotations
    A3 ZEUS          per-class agreement with CGT's consolidated ZEUS verdicts (kappa)
    A4 adjudication  a seeded sample of A3's disagreements, read by hand (ADJUDICATED)
    A5 counts        per-source totals against the paper's Table 8
    A6 repeats       contracts LLMAV annotated twice (same code under two rows):
                     how often the two annotations agree

Outputs: ``llmav_vetting.json`` (every contract: status, reasons, findings, labels,
compile step, graph sizes, label reach, group) and ``LLMAV_REPORT.md``.
"""
import collections
import concurrent.futures
import contextlib
import csv
import hashlib
import io
import json
import re
import subprocess
import tempfile
from pathlib import Path

from hcg.compiled import check, pragma, repair, solidity
from hcg.compiled.build import refusals
from hcg.datasets import dedup
from hcg.datasets.dataset_b import readable
from hcg.datasets.registry import DATASET_A
from hcg.labels.projection import label_nodes
from hcg.sources import composition, repos
from hcg.sources.annotations import llmav_tags, preprocess_with_map, project

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "hcg" / "datasets" / "llmav_vetting.json"
REPORT = REPO / "hcg" / "datasets" / "LLMAV_REPORT.md"
VERSION = "hcg-llmav-vetting-v1"
TABLE = "LLMAV/csvs/sample_of_interest.csv"
SUBSETS = {"smartbugs_results": ("sb_results_contracts", "sbr"),
           "zeus_vulnerable": ("zeus_vulnerable_contracts", "zv"),
           "zeus_safe": ("zeus_safe_contracts", "zs"),
           "smartbugs_curated": ("smartbugs_curated", "sbc")}
PRIORITY = ("smartbugs_results", "zeus_vulnerable", "zeus_safe", "smartbugs_curated")
CATEGORIES = tuple(c.name for c in DATASET_A.categories)
PAPER = {"smartbugs_results": (1083, 418), "zeus": (311, 227), "smartbugs_curated": (140, 3)}
ROUNDS = 4
RULES = [
    "R1 source: the row names exactly one shipped file, UTF-8, every label item parses, duplicate rows "
    "agree, the code equals its stated source (SmartBugs Wild; CGT's Etherscan copy for ZEUS)",
    "R2 labels: every labelled line lies in the file and is code that is not a brace or an event; a "
    "function header marks its function (access control: the declaration itself; other classes: the "
    "body must show the class); a statement without a lexical cue of its class is read by hand "
    "(LABEL_VERDICTS) and one wrong label leaves the contract out",
    "R3 Dataset A: SmartBugs Curated, and any contract with the same code (comments, whitespace, pragmas "
    "aside) as a Dataset A file or a near duplicate of one (Jaccard >= 0.9, token 5-grams)",
    "R4 Dataset B: the same against every file of dataset_b.json",
    "R5 copies: same code inside LLMAV, one kept when the labels agree line for line, else all left out; "
    "near duplicates kept with a shared group",
    "R6 stages: HCG builder, DFG front end and EdgeSem guard mapping read it (dataset_b.readable)",
    "R7 compile: Dataset B's repair steps (as-is, pinned pragma, pragma outside its range), native solc >= 0.4.10",
    "R8 Slither: Slither 0.8.0 and upstream MANDO-HGT's generators build it; failing releases refused, "
    "next tried (up to 4 rounds)",
]

# Lexical cue of each class on a labelled statement (comments and strings removed).
# A label without one is not wrong by itself; it is read by hand (LABEL_VERDICTS).
_ASSIGN = r"[^=!<>+\-*/%&|^]=[^=]"
CUES = {
    "arithmetic": r"\+\+|--|[+\-*]",
    "time_manipulation": r"\bnow\b|block\s*\.\s*(timestamp|number)",
    "unchecked_low_level_calls": r"\.\s*(call|send|delegatecall|callcode)\b|\b(call|delegatecall|callcode|staticcall)\s*\(",
    "reentrancy": r"\.\s*(call|send|transfer|delegatecall|callcode)\b|\.\s*value\s*\(|" + _ASSIGN,
    "denial_of_service": r"\b(for|while|require|assert|throw|revert|selfdestruct|suicide)\b|"
                         r"\.\s*(send|transfer|call|length|push)\b",
    "access_control": r"\btx\s*\.\s*origin\b|\b(selfdestruct|suicide|function|modifier|owner|public|"
                      r"external|delegatecall)\b|msg\s*\.\s*sender|" + _ASSIGN,
    "front_running": r"\.\s*(send|transfer|call)\b|\b(approve|sha3|keccak256|sha256)\b|msg\s*\.\s*value|"
                     r"\bfunction\b|" + _ASSIGN,
    "bad_randomness": r"\bblock\s*\.|\bblockhash\b|\bnow\b|random|keccak256|sha3",
    "short_addresses": r".",
}
_TIME = r"\bnow\b|block\s*\.\s*(?:timestamp|number)"   # SWC-116: block values as a proxy for time
_OFF = re.compile(r"^\s*(\}|\{|\}\s*else\s*\{?|event\b.*|emit\b.*|return\s*\(|\)\s*;?|_\s*;|[A-Z]\w*\(.*\)\s*;)\s*$")
_HEADER = re.compile(r"^\s*(function|modifier|constructor)\b")
_STRING = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')


# ------------------------------------------------------------------- reading --
def name_of(subset, address):
    return "llmav_%s_%s.sol" % (SUBSETS[subset][1], address)


def read_rows(label_root):
    """{name: item} for every (subset, address) of the label table, R1 applied."""
    base = Path(label_root) / "LLMAV" / "contracts"
    files = collections.defaultdict(list)
    for subset, (folder, _) in SUBSETS.items():
        for path in sorted((base / folder).glob("*.sol")):
            files[(subset, path.stem.lower())].append(path)
    items, used = {}, set()
    with open(Path(label_root) / TABLE, newline="", encoding="utf8") as handle:
        for number, row in enumerate(csv.DictReader(handle), 2):
            subset, address = row["label"].strip(), row["contract"].strip().lower()
            name = name_of(subset, address)
            item = items.setdefault(name, dict(name=name, subset=subset, address=address, rows=[],
                                               findings=[], reasons=[]))
            item["rows"].append(number)
            try:
                records, other = llmav_tags(row["tag"])
            except ValueError as error:
                item["reasons"].append("R1 label table row %d: %s" % (number, error))
                continue
            if "records" in item and (item["records"], item["other"]) != (records, other):
                item["reasons"].append("R1 rows %s give the same contract different labels" % item["rows"])
            item.setdefault("records", records)
            item.setdefault("other", other)
            paths = files.get((subset, address), [])
            if len(paths) != 1:
                item["reasons"].append("R1 %d shipped files for this row" % len(paths))
                continue
            used.add(paths[0])
            data = paths[0].read_bytes()
            try:
                item["text"] = composition.normalize(data).decode("utf8")
            except UnicodeDecodeError:
                item["reasons"].append("R1 not UTF-8")
                continue
            item["origin"] = paths[0].relative_to(label_root).as_posix()
            item["origin_sha256"] = hashlib.sha256(data).hexdigest()
            item["sha256"] = hashlib.sha256(composition.normalize(data)).hexdigest()
    unlisted = sorted(p.relative_to(label_root).as_posix() for ps in files.values() for p in ps if p not in used)
    return items, unlisted


def code_lines(text):
    """Lines (1-based) that keep code once comments are removed."""
    return [l if l.strip() else "" for l in solidity.strip_comments(text).split("\n")]


def statement(lines, number, span=4):
    """The code of the labelled line and of the lines continuing its statement."""
    parts = []
    for line in lines[number - 1:number - 1 + span]:
        parts.append(_STRING.sub('""', line))
        if line.rstrip().endswith((";", "{", "}")):
            break
    return " ".join(parts)


def time_names(lines, rounds=4):
    """Names that carry the block timestamp: ``now``/``block.timestamp`` and, followed
    a few steps, variables assigned from them and functions returning them."""
    names, text = {"now"}, "\n".join(lines)
    for _ in range(rounds):
        pattern = _TIME + "".join(r"|\b%s\b" % re.escape(n) for n in sorted(names))
        found = set(names)
        for match in re.finditer(r"\b([A-Za-z_]\w*)\s*(?:=(?!=)|\+=|-=)([^;]*);", text):
            if re.search(pattern, match.group(2)):
                found.add(match.group(1))
        for match in re.finditer(r"function\s+([A-Za-z_]\w*)[^{;]*\{([^{}]*)\}", text):
            if re.search(r"\breturn\b[^;]*(?:%s)" % pattern, match.group(2)):
                found.add(match.group(1))
        if found == names:
            break
        names = found
    return names


def cue(category, lines, number, times):
    """Does the labelled statement show a lexical cue of its class?"""
    code = statement(lines, number)
    if category == "time_manipulation":
        return bool(re.search(_TIME + "".join(r"|\b%s\b" % re.escape(n) for n in sorted(times)), code))
    return bool(re.search(CUES[category], code))


def body(lines, number):
    """The code of the declaration that starts on line ``number``, to its closing brace."""
    depth, parts, opened = 0, [], False
    for line in lines[number - 1:]:
        parts.append(_STRING.sub('""', line))
        depth += line.count("{") - line.count("}")
        opened = opened or "{" in line
        if (opened and depth <= 0) or (not opened and line.rstrip().endswith(";")):
            break
    return " ".join(parts)


def declaration_only(line):
    """A function/modifier/constructor header with no statement of its body on the line."""
    if not _HEADER.match(line):
        return False
    after = line.split("{", 1)[1] if "{" in line else ""
    return not re.search(r"[;_]", after.replace("}", ""))


def check_labels(item):
    """R2: findings per labelled line; reasons for impossible coordinates."""
    lines = code_lines(item["text"])
    times = time_names(lines)
    labelled = [(rec["category"], n) for rec in item["records"] for n in rec["lines"]] + \
               [(k, n) for k, ns in item["other"].items() for n in ns]
    for category, number in sorted(labelled):
        if number < 1 or number > len(lines):
            item["reasons"].append("R2 %s line %d outside the file's %d lines" % (category, number, len(lines)))
        elif not lines[number - 1].strip():
            item["reasons"].append("R2 %s line %d has no code (blank or comment)" % (category, number))
        elif _OFF.match(lines[number - 1]):
            item["reasons"].append("R2 %s line %d is a brace or an event, not a statement" % (category, number))
        elif declaration_only(lines[number - 1]):
            # a header label marks the function: for access control the missing check
            # belongs there; for another class the function's body must show the class
            if category != "access_control" and not re.search(
                    CUES[category] if category != "time_manipulation" else
                    _TIME + "".join(r"|\b%s\b" % re.escape(n) for n in sorted(times)),
                    body(lines, number)):
                item["findings"].append("label-without-cue:%s:%d" % (category, number))
        elif not cue(category, lines, number, times):
            item["findings"].append("label-without-cue:%s:%d" % (category, number))


def signature(item):
    """Labels as (class, code of the labelled line): comparable across copies."""
    lines = code_lines(item["text"])
    out = {(r["category"], re.sub(r"\s+", "", lines[n - 1])) for r in item["records"] for n in r["lines"]
           if 0 < n <= len(lines)}
    out |= {(k, re.sub(r"\s+", "", lines[n - 1])) for k, ns in item["other"].items() for n in ns
            if 0 < n <= len(lines)}
    return sorted(out)


# ------------------------------------------------------------------ overlaps --
def reference_texts(label_root):
    """{"A:<category>/<file>" or "B:<name>": text} of every Dataset A and B file."""
    texts = {}
    for category in DATASET_A.categories:
        for path in sorted(DATASET_A.corpus(REPO, category.name).glob("*.sol")):
            texts["A:%s/%s" % (category.name, path.name)] = \
                composition.normalize(path.read_bytes()).decode("utf8", errors="replace")
    document = composition.load(REPO / "hcg" / "datasets" / "dataset_b.json")
    for category in document["categories"]:
        for row in composition.entries(document, category):
            texts.setdefault("B:%s" % row["name"], composition.normalize(
                (Path(label_root) / row["origin"]).read_bytes()).decode("utf8", errors="replace"))
    return texts


def overlaps(items, references, log=print):
    """R3-R5; returns {name: group} over the contracts still in."""
    live = {n: it for n, it in items.items() if not it["reasons"]}
    for item in live.values():
        if item["subset"] == "smartbugs_curated":
            item["reasons"].append("R3 SmartBugs Curated is Dataset A's")
    keys = {}
    for ref, text in references.items():
        keys.setdefault(dedup.code_key(text), ref)
    index = dedup.Index()
    for ref, text in references.items():
        index.add(ref, text)
    for name, item in live.items():
        index.add(name, item["text"])
    log("near-duplicate index: %d texts" % len(index.sets))
    nearest = {}
    for (x, y), similarity in index.pairs(set(live), set(references)).items():
        mine, ref = (x, y) if x in live else (y, x)
        if similarity > nearest.get(mine, (0, ""))[0]:
            nearest[mine] = (similarity, ref)
    for name, item in live.items():
        if item["reasons"]:
            continue
        ref = keys.get(dedup.code_key(item["text"]))
        if ref is None and name in nearest:
            ref = nearest[name][1]
        if ref is not None:
            kind = "same code as" if ref in keys.values() and keys.get(dedup.code_key(item["text"])) == ref \
                else "near duplicate (Jaccard %.2f) of" % nearest[name][0]
            item["reasons"].append("%s %s %s" % ("R3" if ref.startswith("A:") else "R4", kind, ref))
    by_key = collections.defaultdict(list)
    for name, item in live.items():
        if not item["reasons"]:
            by_key[dedup.code_key(item["text"])].append(name)
    for names in by_key.values():
        if len(names) < 2:
            continue
        names.sort(key=lambda n: (PRIORITY.index(items[n]["subset"]), n))
        if len({json.dumps(signature(items[n])) for n in names}) == 1:
            for other in names[1:]:
                items[other]["reasons"].append("R5 same code and labels as %s" % names[0])
        else:
            for other in names:
                items[other]["reasons"].append("R5 the same code is labelled differently in %s"
                                               % ", ".join(n for n in names if n != other))
    remaining = [n for n, it in live.items() if not it["reasons"]]
    inside = {p: s for p, s in index.pairs(set(remaining), set(remaining)).items()}
    return dedup.groups(remaining, inside), inside


# -------------------------------------------------------------------- stages --
def stage_check(item):
    """R6 and the HCG reach of each class's lines (``statement`` rule)."""
    name = item["name"]
    with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
        path = Path(directory) / name
        path.write_text(item["text"], encoding="utf8")
        reason, graph = readable(path, name)
    if reason:
        return reason, None, None
    text, line_map = preprocess_with_map(item["text"])
    lines = text.split("\n")
    reach = {}
    for record in item["records"]:
        projected = project([record], line_map)
        _, reached = label_nodes(graph, {name: projected}, {name: lines}, "statement")
        steps = reached.get(name, {})
        reach[record["category"]] = dict(lines=len(set(projected[0]["lines"])),
                                         unreached=steps.get("unreached", 0))
    return None, graph.number_of_nodes(), reach


class Cache:
    """Per-contract results of the expensive checks, keyed by content: ``<label root>/
    vet-cache/<VERSION>/<kind>/<key>.json`` (git-ignored data). A key covers everything
    the result depends on, so a rerun after a review change recomputes nothing else."""

    def __init__(self, root):
        self.root = Path(root) / "vet-cache" / VERSION

    def get(self, kind, key):
        path = self.root / kind / (key + ".json")
        return json.loads(path.read_text()) if path.is_file() else None

    def put(self, kind, key, value):
        path = self.root / kind / (key + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))


def _key(*parts):
    return hashlib.sha256("\0".join(parts).encode("utf8")).hexdigest()


def compile_all(items, store, faithful, workers, cache, log=print):
    """R7-R8 for every item still in; Slither reach of each class's lines."""
    python, store_dir = faithful
    compilers = _key(*sorted(store))
    keys = {n: _key(items[n]["text"], compilers) for n in items}
    outcomes = {n: cache.get("compile", keys[n]) for n in items}
    todo = [n for n in sorted(items) if outcomes[n] is None]
    log("compile: %d cached, %d to run" % (len(items) - len(todo), len(todo)))
    for name, outcome in _compile(items, todo, store, python, store_dir, workers, log).items():
        cache.put("compile", keys[name], outcome)
        outcomes[name] = outcome
    for name, outcome in outcomes.items():
        item = items[name]
        if "reason" in outcome:
            item["reasons"].append(outcome["reason"])
            continue
        problems = check.label_safe(item["text"], outcome["text"], [n for r in item["records"] for n in r["lines"]],
                                    outcome["edits"])
        if problems:
            raise AssertionError("%s: %s" % (name, problems))
        covered = set(outcome["cfg_lines"])
        item["compile"] = dict(step=outcome["step"], compiler=outcome["compiler"], edits=outcome["edits"],
                               refused=outcome["refused"])
        item["slither"] = dict(cfg_nodes=outcome["cfg_nodes"], cg_nodes=outcome["cg_nodes"])
        for record in item["records"]:
            item["reach"].setdefault(record["category"], {})["slither_missed"] = \
                sum(1 for n in record["lines"] if n not in covered)


def _compile(items, names, store, python, store_dir, workers, log):
    """{name: outcome}: Dataset B's repair steps, then upstream's generators, refusing a
    release they fail under and trying the next one (``ROUNDS`` times)."""
    refused = {n: {} for n in names}
    pending = list(names)
    results = {}
    if not pending:
        return {}
    for round_ in range(ROUNDS + 1):
        def one(name):
            item = items[name]
            protected = {n for r in item["records"] for n in r["lines"]}
            return name, repair.repair(item["text"], name, store, None, protected, set(refused[name]))
        with concurrent.futures.ThreadPoolExecutor(workers) as pool:
            for name, result in pool.map(one, pending):
                results[name] = result
        compiled = [n for n in pending if results[n]["step"] != "unfixed"]
        chunks = [compiled[i::workers] for i in range(workers)]

        def build(chunk):
            return check.generator_check([(n, results[n]["text"]) for n in chunk], python, store_dir, REPO)
        built = {}
        with concurrent.futures.ThreadPoolExecutor(workers) as pool:
            for found in pool.map(build, [c for c in chunks if c]):
                built.update(found)
        failed = []
        for name in compiled:
            outcome = built[name]
            reason = ("slither: " + outcome["slither"]) if outcome.get("slither") else \
                ("generator: " + outcome["generator"]) if outcome.get("generator") else \
                (None if outcome.get("cfg_nodes") else "generator: no nodes")
            if reason:
                failed.append(name)
                for release in refusals(results[name]["compiler"], reason, store):
                    refused[name][release] = reason[:300]
            else:
                results[name]["graph"] = outcome
        log("compile round %d: %d tried, %d unfixed, %d failed in the generators"
            % (round_, len(pending), len(pending) - len(compiled), len(failed)))
        pending = failed
        if not pending:
            break
    outcomes = {}
    for name, result in results.items():
        if result["step"] == "unfixed":
            outcomes[name] = dict(reason=("R8 Slither/generators fail under every release: %s"
                                          % next(iter(refused[name].values()))) if refused[name] else
                                  "R7 no release compiles it: %s" % result["tried"][-1]["error"])
        elif "graph" not in result:
            outcomes[name] = dict(reason="R8 Slither/generators: %s" % next(iter(refused[name].values())))
        else:
            graph = result["graph"]
            outcomes[name] = dict(step=result["step"], compiler=result["compiler"], edits=result["edits"],
                                  text=result["text"], refused=sorted(refused[name], key=pragma.key),
                                  cfg_nodes=graph["cfg_nodes"], cg_nodes=graph["cg_nodes"],
                                  cfg_lines=sorted(graph.get("cfg_lines") or []))
    return outcomes


# ---------------------------------------------------------------------- audit --
def _kappa(table):
    tp, fn, fp, tn = (table.get(k, 0) for k in ("both", "reference_only", "llmav_only", "neither"))
    n = tp + fn + fp + tn
    observed = (tp + tn) / n
    expected = ((tp + fn) * (tp + fp) + (tn + fp) * (tn + fn)) / (n * n)
    return round((observed - expected) / (1 - expected), 3) if expected < 1 else 1.0


CGT_PROPERTIES = {"Reentrancy": "reentrancy", "Int_overflow": "arithmetic",
                  "Unchkd_send": "unchecked_low_level_calls", "Failed_send": "denial_of_service",
                  "Tx_State_Dep": "access_control", "Blk_State_Dep": "time_manipulation",
                  "Tx_Order_Dep": "front_running"}


def audit(items, label_root, log=print):
    """A1-A5 (see the module docstring); also marks provenance mismatches for review."""
    result = {}
    # A1: provenance
    listing = subprocess.run(["git", "-C", str(Path(label_root) / "smartbugs-wild"), "ls-tree", "-r",
                              "--name-only", repos.REPOSITORIES["smartbugs-wild"][1], "contracts"],
                             capture_output=True, text=True, check=True).stdout.split()
    wild = {Path(p).stem.lower(): p for p in listing}
    sbr = [it for it in items.values() if it["subset"] == "smartbugs_results" and "text" in it]
    blobs = repos.read(label_root, "smartbugs-wild", [wild[it["address"]] for it in sbr if it["address"] in wild])
    counts = collections.Counter()
    for item in sbr:
        copy = blobs.get(wild.get(item["address"]))
        if copy is None:
            counts["not in SmartBugs Wild"] += 1
            item["reasons"].append("R1 not found in SmartBugs Wild, its stated source")
        elif composition.normalize(copy).decode("utf8", errors="replace") == item["text"]:
            counts["identical"] += 1
        else:
            counts["different"] += 1
            item["reasons"].append("R1 differs from its SmartBugs Wild copy")
    result["provenance_smartbugs_wild"] = dict(counts)
    with open(Path(label_root) / "cgt" / "consolidated.csv", newline="", encoding="utf8") as handle:
        cgt = list(csv.DictReader(handle, delimiter=";"))
    zeus = [r for r in cgt if r["dataset"] == "Zeus"]
    fingerprint = {r["addr"].lower(): r["fp_sol"] for r in zeus if r["fp_sol"]}
    zitems = [it for it in items.values() if it["subset"].startswith("zeus") and "text" in it]
    sources = repos.read(label_root, "cgt", sorted({"source/%s.sol" % fingerprint[it["address"]]
                                                    for it in zitems if it["address"] in fingerprint}))
    counts = collections.Counter()
    for item in zitems:
        if item["address"] not in fingerprint:
            counts["not in CGT"] += 1
            continue
        copy = sources["source/%s.sol" % fingerprint[item["address"]]]
        if copy is not None and dedup.code_key(copy.decode("utf8", errors="replace")) == dedup.code_key(item["text"]):
            counts["same code (pragmas aside)"] += 1
        else:
            counts["different code"] += 1
            item["reasons"].append("R1 code differs from CGT's Etherscan copy")
        first = item["text"].split("\n", 1)[0]
        if first.startswith("pragma solidity >=0.4.0 <0.9.0;"):
            counts["pragma added on line 1 by LLMAV"] += 1
    result["provenance_cgt_zeus"] = dict(counts)
    # A2: SmartBugs Curated
    curated = json.loads((Path(label_root) / "smartbug-dataset" / "vulnerabilities.json").read_text("utf8"))
    by_name = {Path(r["name"]).stem.lower(): r for r in curated}
    counts = collections.Counter()
    for item in items.values():
        if item["subset"] != "smartbugs_curated" or "text" not in item:
            continue
        reference = by_name.get(item["address"])
        if reference is None:
            counts["not in SmartBugs Curated"] += 1
            continue
        same_text = composition.normalize((Path(label_root) / "smartbug-dataset" / reference["path"])
                                          .read_bytes()).decode("utf8") == item["text"]
        counts["same text" if same_text else "different text"] += 1
        ours = {(r["category"], n) for r in item["records"] for n in r["lines"]} | \
               {(k, n) for k, ns in item["other"].items() for n in ns}
        theirs = {(v["category"], n) for v in reference["vulnerabilities"] for n in v["lines"]}
        counts["labels identical" if ours == theirs else
               "labels a subset (first lines of multi-line ranges)" if ours < theirs else "labels differ"] += 1
    result["smartbugs_curated"] = dict(counts)
    # A3: ZEUS against CGT
    verdict = collections.defaultdict(dict)
    for row in zeus:
        verdict[row["addr"].lower()][CGT_PROPERTIES[row["property"]]] = row["property_holds"] == "t"
    tables = collections.defaultdict(collections.Counter)
    for item in zitems:
        if item["address"] not in verdict or "records" not in item:
            continue
        ours = {r["category"] for r in item["records"]}
        for category, holds in verdict[item["address"]].items():
            tables[category]["both" if holds and category in ours else "reference_only" if holds else
                             "llmav_only" if category in ours else "neither"] += 1
    result["zeus_vs_cgt"] = {c: dict(t, kappa=_kappa(t)) for c, t in sorted(tables.items())}
    # A4: adjudication
    summary = collections.Counter((a["category"], a["direction"], a["verdict"]) for a in ADJUDICATED)
    result["adjudication"] = [dict(category=c, direction=d, verdict=v, contracts=n)
                              for (c, d, v), n in sorted(summary.items())]
    # A6: repeat annotations of the same code
    copies = collections.defaultdict(list)
    for item in items.values():
        if "text" in item and "records" in item:
            copies[dedup.code_key(item["text"])].append(item)
    counts = collections.Counter()
    for group in copies.values():
        for i, first in enumerate(group):
            for second in group[i + 1:]:
                classes = lambda it: {r["category"] for r in it["records"]} | set(it["other"])
                counts["same lines" if signature(first) == signature(second) else
                       "same classes, other lines" if classes(first) == classes(second) else
                       "different classes"] += 1
    result["repeat_annotations"] = dict(counts)
    # A5: counts against Table 8
    counts = collections.Counter()
    for item in items.values():
        if "records" not in item:
            continue
        group = "zeus" if item["subset"].startswith("zeus") else item["subset"]
        vulnerable = bool(item["records"] or item["other"])
        counts[(group, vulnerable)] += 1
    result["table8"] = {g: dict(vulnerable=counts[(g, True)], not_vulnerable=counts[(g, False)],
                                paper_vulnerable=p[0], paper_not_vulnerable=p[1]) for g, p in PAPER.items()}
    log("audit: %s" % json.dumps(result["provenance_smartbugs_wild"]))
    return result


# --------------------------------------------------------------------- vetting --
def vet(label_root, store, faithful, workers=2, log=print):
    """The vetting document: every LLMAV contract with its status and reasons."""
    commits = repos.verify(label_root, ("LLMAV", "smartbugs-wild", "cgt", "smartbug-dataset",
                                        "SolidiFI-benchmark", "DASP-DAppSCAN-datasets", "ge-sc"))
    items, unlisted = read_rows(label_root)
    log("rows: %d contracts, %d shipped files without a row" % (len(items), len(unlisted)))
    for item in items.values():
        if not item["reasons"]:
            check_labels(item)
    report = audit(items, label_root, log)
    groups, near = overlaps(items, reference_texts(label_root), log)
    verdicts = {(n, c, l): (v, code) for n, c, l, v, code in LABEL_VERDICTS}
    used = set()
    for item in items.values():
        if not item["reasons"]:
            apply_review(item, verdicts, used)
    unused = sorted(set(verdicts) - used)
    if unused:
        log("note: %d hand verdicts no longer needed (labels now pass or contract left out earlier)" % len(unused))
    live = {n: it for n, it in items.items() if not it["reasons"] and it.get("status") != "review"}
    cache = Cache(label_root)
    keys = {n: _key(it["text"], json.dumps(it["records"])) for n, it in live.items()}
    stages = {n: cache.get("stages", keys[n]) for n in live}
    todo = [n for n in live if stages[n] is None]
    log("stage checks (tree-sitter side) for %d contracts, %d cached" % (len(live), len(live) - len(todo)))
    # processes, not threads: the graph stages print, and redirecting stdout is process-wide
    with concurrent.futures.ProcessPoolExecutor(workers) as pool:
        for name, result in zip(todo, pool.map(stage_check, [live[n] for n in todo], chunksize=8)):
            stages[name] = list(result)
            cache.put("stages", keys[name], stages[name])
    for name, (reason, nodes, reach) in stages.items():
        if reason:
            live[name]["reasons"].append("R6 %s" % reason)
        else:
            live[name]["hcg_nodes"], live[name]["reach"] = nodes, reach
    live = {n: it for n, it in live.items() if not it["reasons"]}
    log("compile and Slither checks for %d contracts" % len(live))
    compile_all(live, store, faithful, workers, cache, log)
    contracts = {}
    for name, item in sorted(items.items()):
        status = "discarded" if item["reasons"] else item.get("status", "viable")
        entry = dict(subset=item["subset"], address=item["address"], rows=item["rows"], status=status)
        for key in ("origin", "origin_sha256", "sha256"):
            if key in item:
                entry[key] = item[key]
        entry["labels"] = {r["category"]: r["lines"] for r in item.get("records", [])}
        if item.get("other"):
            entry["other_labels"] = item["other"]
        entry["kind"] = "buggy" if entry["labels"] else "other_only" if item.get("other") else "clean"
        if item["reasons"]:
            entry["reasons"] = item["reasons"]
        if item["findings"]:
            entry["findings"] = sorted(set(item["findings"]))
        if "review" in item:
            entry["review"] = item["review"]
        for key in ("compile", "slither", "hcg_nodes", "reach"):
            if key in item:
                entry[key] = item[key]
        if status == "viable":
            entry["group"] = groups.get(name, name)
        contracts[name] = entry
    return dict(version=VERSION, sources=commits, rules=RULES,
                unlisted_files=unlisted, audit=report,
                near_duplicates_inside=dict(pairs=len(near), groups=_group_sizes(contracts)),
                contracts=contracts, summary=summarize(contracts))


def apply_review(item, verdicts, used):
    """LABEL_VERDICTS settle every label they name (with or without a cue); a label
    without a cue and without a verdict makes the contract wait; one wrong label
    leaves the contract out (its labels are never edited)."""
    flagged = {(f.split(":")[1], int(f.split(":")[2])) for f in item["findings"]
               if f.startswith("label-without-cue:")}
    labelled = {(r["category"], n) for r in item.get("records", []) for n in r["lines"]}
    for category, line in sorted(labelled | flagged):
        key = (item["name"], category, line)
        if key not in verdicts:
            if (category, line) in flagged:
                item["status"] = "review"
            continue
        used.add(key)
        verdict, code = verdicts[key]
        item.setdefault("review", []).append(dict(category=category, line=line, verdict=verdict, code=code))
        if verdict == "wrong":
            item["reasons"].append("R2 read by hand: %s line %d is not the vulnerable statement (%s)"
                                   % (category, line, code))


def _group_sizes(contracts):
    """{group size: number of groups} over the viable contracts."""
    sizes = collections.Counter(e["group"] for e in contracts.values() if e["status"] == "viable")
    return {str(k): v for k, v in sorted(collections.Counter(sizes.values()).items())}


def summarize(contracts):
    status = collections.Counter(e["status"] for e in contracts.values())
    reasons = collections.Counter(re.sub(r"\s.*", "", e["reasons"][0]) for e in contracts.values() if "reasons" in e)
    viable = [e for e in contracts.values() if e["status"] == "viable"]
    per_category = {}
    for category in CATEGORIES:
        positives = [e for e in viable if category in e["labels"]]
        per_category[category] = dict(
            buggy=len(positives),
            negatives=sum(1 for e in viable if category not in e["labels"]),
            labelled_lines=sum(len(e["labels"][category]) for e in positives),
            reach_hcg=sum(1 for e in positives if e["reach"][category]["unreached"] < e["reach"][category]["lines"]),
            reach_slither=sum(1 for e in positives if e["reach"][category]["slither_missed"] < len(e["labels"][category])))
    steps = collections.Counter(e["compile"]["step"] for e in viable)
    return dict(status=dict(status), first_reason=dict(reasons), kinds=dict(collections.Counter(e["kind"] for e in viable)),
                compile_steps=dict(steps), groups=len({e["group"] for e in viable}), categories=per_category)


def write(document, path=MANIFEST):
    Path(path).write_text(json.dumps(document, indent=1) + "\n", encoding="utf8")


# ------------------------------------------------------------- hand decisions --
# LABEL_VERDICTS: every label whose statement shows no lexical cue of its class (R2),
# read by hand with its surrounding code on 2026-12-06: (contract, class, line,
# verdict, reason). "ok" reasons: dataflow (the timestamp reaches the line through a
# variable or an argument), block-number (SWC-116), privileged-transfer (the action a
# missing access check exposes), loop-body (the body of an unbounded loop),
# external-call, race (a transaction-order race). "wrong" reasons: param-check (a
# check of time parameters that reads no block value), adjacent (the vulnerable
# statement is a neighbouring line), context (a statement inside a guarded branch, not
# the guard), division and safe-math (no overflow is possible there), class-mismatch
# (the line belongs to another class), unrelated, unconfirmed (could not be confirmed).
LABEL_VERDICTS = [
    ("llmav_sbr_0x001f52daa8a4f7b9b26da16baf449c0d270dbe63.sol", "access_control", 254, "wrong", "unconfirmed"),
    ("llmav_sbr_0x01a28adc0edd796b570ec4da734e1aa809f6f1fc.sol", "access_control", 225, "wrong", "unrelated"),
    ("llmav_sbr_0x01a28adc0edd796b570ec4da734e1aa809f6f1fc.sol", "time_manipulation", 225, "wrong", "adjacent"),
    ("llmav_sbr_0x043a0f6f167c81d6bc22066c0525fe88a2da3c5a.sol", "arithmetic", 18, "wrong", "division"),
    ("llmav_sbr_0x0568521a4a285673f415a79f31cf79ca1761f981.sol", "denial_of_service", 262, "wrong", "unrelated"),
    ("llmav_sbr_0x0cbe2df57ca9191b64a7af3baa3f946fa7df2f25.sol", "denial_of_service", 1537, "wrong", "unrelated"),
    ("llmav_sbr_0x13792a2a22333f8564945b1ee1f5b46a20c23a5d.sol", "time_manipulation", 330, "ok", "dataflow"),
    ("llmav_sbr_0x13792a2a22333f8564945b1ee1f5b46a20c23a5d.sol", "time_manipulation", 332, "ok", "dataflow"),
    ("llmav_sbr_0x13792a2a22333f8564945b1ee1f5b46a20c23a5d.sol", "time_manipulation", 335, "ok", "dataflow"),
    ("llmav_sbr_0x13792a2a22333f8564945b1ee1f5b46a20c23a5d.sol", "time_manipulation", 338, "ok", "dataflow"),
    ("llmav_sbr_0x13792a2a22333f8564945b1ee1f5b46a20c23a5d.sol", "time_manipulation", 341, "ok", "dataflow"),
    ("llmav_sbr_0x13792a2a22333f8564945b1ee1f5b46a20c23a5d.sol", "time_manipulation", 344, "ok", "dataflow"),
    ("llmav_sbr_0x14af9f889078e991af26781a27264e8b552b70a3.sol", "time_manipulation", 385, "wrong", "param-check"),
    ("llmav_sbr_0x1590088b0003d63319bbfdb523e6f5966b18b6d0.sol", "access_control", 581, "wrong", "class-mismatch"),
    ("llmav_sbr_0x1bd4e709a076fb71ea1014293a739f2b19ca565d.sol", "time_manipulation", 184, "wrong", "unrelated"),
    ("llmav_sbr_0x1bd4e709a076fb71ea1014293a739f2b19ca565d.sol", "time_manipulation", 187, "wrong", "unrelated"),
    ("llmav_sbr_0x1bd4e709a076fb71ea1014293a739f2b19ca565d.sol", "time_manipulation", 190, "wrong", "unrelated"),
    ("llmav_sbr_0x1bd4e709a076fb71ea1014293a739f2b19ca565d.sol", "time_manipulation", 196, "wrong", "unrelated"),
    ("llmav_sbr_0x1bd4e709a076fb71ea1014293a739f2b19ca565d.sol", "time_manipulation", 198, "wrong", "unrelated"),
    ("llmav_sbr_0x1c4b7d0e1885bd7667af3378e0c538f74e712006.sol", "access_control", 427, "wrong", "unconfirmed"),
    ("llmav_sbr_0x21fd831991db41d21835f1ae78b720d6f1a6c33b.sol", "time_manipulation", 276, "wrong", "unrelated"),
    ("llmav_sbr_0x22622d0c254ad9b6046911a744b0bdf815aabe26.sol", "time_manipulation", 491, "wrong", "param-check"),
    ("llmav_sbr_0x22622d0c254ad9b6046911a744b0bdf815aabe26.sol", "time_manipulation", 718, "wrong", "adjacent"),
    ("llmav_sbr_0x22622d0c254ad9b6046911a744b0bdf815aabe26.sol", "time_manipulation", 781, "wrong", "param-check"),
    ("llmav_sbr_0x22622d0c254ad9b6046911a744b0bdf815aabe26.sol", "time_manipulation", 813, "wrong", "param-check"),
    ("llmav_sbr_0x24eb6f844c51006eae05f50986e8ed67a884e97f.sol", "denial_of_service", 404, "wrong", "unconfirmed"),
    ("llmav_sbr_0x24eb6f844c51006eae05f50986e8ed67a884e97f.sol", "time_manipulation", 376, "wrong", "param-check"),
    ("llmav_sbr_0x2747fe8dc21d5efcc0787101dc986df028bd42b9.sol", "arithmetic", 247, "wrong", "unrelated"),
    ("llmav_sbr_0x296ef409c3d266f40b2f8b1092596d7b5633d93d.sol", "time_manipulation", 197, "wrong", "unrelated"),
    ("llmav_sbr_0x2a86c0b511a32311e90c9b15c035a611a788c587.sol", "reentrancy", 103, "wrong", "adjacent"),
    ("llmav_sbr_0x2b34ebda72bade6e6e91883ca67eb23484b045fb.sol", "access_control", 232, "wrong", "adjacent"),
    ("llmav_sbr_0x2d82c4f8737623e12cb463041a1ba93c60eb2110.sol", "time_manipulation", 497, "wrong", "param-check"),
    ("llmav_sbr_0x2de60f36bb208b5c96acb36d4a49aad3e2be0627.sol", "time_manipulation", 276, "wrong", "param-check"),
    ("llmav_sbr_0x393709845c63b7ac16ea60b6cda230a53693f2f4.sol", "time_manipulation", 415, "wrong", "context"),
    ("llmav_sbr_0x3a8a6d2bc23fb68a245250ad34019a65cf057418.sol", "arithmetic", 229, "wrong", "unrelated"),
    ("llmav_sbr_0x402fa04ccd2c2568e1a53dbecec1bd572303663a.sol", "time_manipulation", 385, "wrong", "param-check"),
    ("llmav_sbr_0x5019066b46ae4b8673085b609be366400f53871b.sol", "time_manipulation", 149, "ok", "block-number"),
    ("llmav_sbr_0x5019066b46ae4b8673085b609be366400f53871b.sol", "time_manipulation", 150, "wrong", "param-check"),
    ("llmav_sbr_0x55abdc2c1aeb61b06958740484e61126e273aa61.sol", "time_manipulation", 543, "wrong", "param-check"),
    ("llmav_sbr_0x63c339fd5aec526d6d2fb6acbec1d5847f704fa2.sol", "time_manipulation", 487, "wrong", "param-check"),
    ("llmav_sbr_0x6ad52430f45006ce06a81212a1c0ac14b8137911.sol", "time_manipulation", 337, "wrong", "unrelated"),
    ("llmav_sbr_0x6daa60ed2b441a64d128c9d3b0a168d8245c3d1a.sol", "time_manipulation", 194, "wrong", "context"),
    ("llmav_sbr_0x6de8f49a47f4cdcf7cb69cafb1b6a74a4f38d113.sol", "access_control", 36, "ok", "privileged-transfer"),
    ("llmav_sbr_0x6f27d3812270339a1687d6a77187dabe784c5247.sol", "time_manipulation", 195, "wrong", "param-check"),
    ("llmav_sbr_0x7b47e1473f97040689812204113ff549b2e2c31b.sol", "time_manipulation", 367, "wrong", "param-check"),
    ("llmav_sbr_0x7b6c511a94d35b9cf9979b727335c9798edb5c64.sol", "access_control", 58, "wrong", "class-mismatch"),
    ("llmav_sbr_0x7cce31681023734e810e0e3bb008a1a18f46fb4a.sol", "denial_of_service", 161, "ok", "loop-body"),
    ("llmav_sbr_0x7cce31681023734e810e0e3bb008a1a18f46fb4a.sol", "denial_of_service", 163, "wrong", "unrelated"),
    ("llmav_sbr_0x8803fb0582b4b4f7028690f9a5b81f14adb473d3.sol", "arithmetic", 26, "wrong", "class-mismatch"),
    ("llmav_sbr_0x8a8cc09bf792e032174420590976a25907c6b32f.sol", "access_control", 139, "wrong", "unrelated"),
    ("llmav_sbr_0x8d87c5b8cd2b0ddcf1814d2a6e24659775b5215f.sol", "unchecked_low_level_calls", 594, "wrong", "unrelated"),
    ("llmav_sbr_0x960f401aed58668ef476ef02b2a2d43b83c261d8.sol", "denial_of_service", 99, "ok", "loop-body"),
    ("llmav_sbr_0x96a76ab0467d438b01d721e2657092fc6034db53.sol", "access_control", 16, "wrong", "adjacent"),
    ("llmav_sbr_0x971fdec17b5f70d98d3a1017034499cf7172d9b4.sol", "time_manipulation", 180, "wrong", "adjacent"),
    ("llmav_sbr_0xa577db7575a197ea811a31bb7600fc47d3a44df7.sol", "arithmetic", 180, "wrong", "division"),
    ("llmav_sbr_0xa8ff79ae4d596341915c93dfc26fc3b5bc96b743.sol", "reentrancy", 70, "ok", "external-call"),
    ("llmav_sbr_0xa9d3f3bc16a971fe51a02aa6f8a75f569693e415.sol", "arithmetic", 206, "wrong", "division"),
    ("llmav_sbr_0xa9d3f3bc16a971fe51a02aa6f8a75f569693e415.sol", "arithmetic", 207, "wrong", "unrelated"),
    ("llmav_sbr_0xad62978707bffee58bd59fadc4739e43cbb5cbb6.sol", "time_manipulation", 389, "wrong", "param-check"),
    ("llmav_sbr_0xb43618967cd9f41b06b9ce6c9f37d1b08d67ab08.sol", "time_manipulation", 334, "wrong", "param-check"),
    ("llmav_sbr_0xbaca9c2faf03898fc5197ee90efb6e13df7f1d55.sol", "denial_of_service", 116, "wrong", "unrelated"),
    ("llmav_sbr_0xbad1a84d8bb34cbb20a0884fa2b9714323530558.sol", "denial_of_service", 181, "ok", "loop-body"),
    ("llmav_sbr_0xbea9a5ebac38f0485eefe13083a6be964798acd7.sol", "time_manipulation", 334, "wrong", "adjacent"),
    ("llmav_sbr_0xbfc9154a280f28b0962d8cce9951e3c8ffca096d.sol", "time_manipulation", 289, "wrong", "class-mismatch"),
    ("llmav_sbr_0xc5311ed6b7b48b7be5bed01ea75ff5eb9f3335ba.sol", "time_manipulation", 50, "wrong", "class-mismatch"),
    ("llmav_sbr_0xc56469aee0113139c64f1674571f7c30dfce57ea.sol", "time_manipulation", 778, "wrong", "param-check"),
    ("llmav_sbr_0xc6f06604c8968f62d4d954f4a056027da0ed6a68.sol", "access_control", 130, "wrong", "unrelated"),
    ("llmav_sbr_0xcb2ab9fdb42de8955987304009494ee4c2a08852.sol", "arithmetic", 113, "wrong", "unrelated"),
    ("llmav_sbr_0xcb65fcd12896d7bfd486e2695396050478fafd3a.sol", "arithmetic", 241, "wrong", "safe-math"),
    ("llmav_sbr_0xd45b6c680fe0f8b0410d7924d9b74663c0b2b00c.sol", "arithmetic", 28, "wrong", "division"),
    ("llmav_sbr_0xd7cf8eae66f26e13a400772a054b19fb3d98c269.sol", "time_manipulation", 257, "wrong", "unrelated"),
    ("llmav_sbr_0xd8406e0c440f0bff6dcd14df1899166984babe57.sol", "time_manipulation", 399, "wrong", "param-check"),
    ("llmav_sbr_0xdc014502643ca2ef9ff00443a4a1e5b178184a95.sol", "time_manipulation", 524, "ok", "dataflow"),
    ("llmav_sbr_0xdd8c409d4b94de09bb6b6a898c74ad8149557aa8.sol", "time_manipulation", 454, "wrong", "unrelated"),
    ("llmav_sbr_0xe18fa7b1e1a7af9b338d3fb89c23a83d0c2e4b5d.sol", "time_manipulation", 436, "wrong", "param-check"),
    ("llmav_sbr_0xe18fa7b1e1a7af9b338d3fb89c23a83d0c2e4b5d.sol", "time_manipulation", 567, "wrong", "param-check"),
    ("llmav_sbr_0xe2f71caa4b28e462e10ddf3e7771b88570a9615b.sol", "access_control", 73, "wrong", "unconfirmed"),
    ("llmav_sbr_0xe2fa3d7b292c216390abad4c625d5f2524b85a1f.sol", "arithmetic", 128, "wrong", "unrelated"),
    ("llmav_sbr_0xe9808c7a95e9c50ddcc4339516c188ad5dacf88e.sol", "denial_of_service", 202, "ok", "loop-body"),
    ("llmav_sbr_0xeb3488b4907b752632270ecb89ad38e63c2d4913.sol", "access_control", 91, "wrong", "unconfirmed"),
    ("llmav_sbr_0xefe083a627b45582ff0748212d2925946dde387d.sol", "time_manipulation", 248, "wrong", "adjacent"),
    ("llmav_sbr_0xf15f61643eea73be40ad9b72c09ed381fac7a256.sol", "access_control", 161, "wrong", "class-mismatch"),
    ("llmav_sbr_0xf15f61643eea73be40ad9b72c09ed381fac7a256.sol", "access_control", 163, "wrong", "class-mismatch"),
    ("llmav_sbr_0xf30ce9807e55bb1bbdf0417fed1e2e518bcc03bc.sol", "time_manipulation", 342, "wrong", "param-check"),
    ("llmav_sbr_0xf331f7887d31714dce936d9a9846e6afbe82e0a0.sol", "time_manipulation", 466, "ok", "dataflow"),
    ("llmav_sbr_0xf331f7887d31714dce936d9a9846e6afbe82e0a0.sol", "time_manipulation", 472, "ok", "dataflow"),
    ("llmav_sbr_0xfac73a67cd6520ccc8e44cd865022a2c07b9f1ab.sol", "time_manipulation", 334, "wrong", "param-check"),
    ("llmav_sbr_0xfb486bc995129042f99407282e926529d8e54451.sol", "access_control", 110, "wrong", "unconfirmed"),
    ("llmav_zv_0x007d42b9192b8c087b0d3e6ef73aae48e74b41c1.sol", "access_control", 104, "wrong", "class-mismatch"),
    ("llmav_zv_0x02e01e9a73ed2cb24b32628c935256e455b0a078.sol", "front_running", 64, "ok", "race"),
    ("llmav_zv_0x1afd952269873fe009c7bdff5f07fd91605a7227.sol", "unchecked_low_level_calls", 30, "wrong", "adjacent"),
    ("llmav_zv_0x1afd952269873fe009c7bdff5f07fd91605a7227.sol", "unchecked_low_level_calls", 36, "wrong", "adjacent"),
    ("llmav_zv_0x1afd952269873fe009c7bdff5f07fd91605a7227.sol", "unchecked_low_level_calls", 63, "wrong", "adjacent"),
    ("llmav_zv_0x2a3967d9b88c11612503d45411c7d07a13554250.sol", "arithmetic", 317, "wrong", "unrelated"),
    ("llmav_zv_0x352f448408b612bbac57d81c785f839e0c386698.sol", "front_running", 96, "wrong", "class-mismatch"),
    ("llmav_zv_0x3e84512f277a5081b9209831c51bce665035d9db.sol", "unchecked_low_level_calls", 123, "wrong", "adjacent"),
    ("llmav_zv_0x41f2d5040726c5328f8366f17041ec012ac8f338.sol", "unchecked_low_level_calls", 84, "wrong", "class-mismatch"),
    ("llmav_zv_0x41f2d5040726c5328f8366f17041ec012ac8f338.sol", "unchecked_low_level_calls", 93, "wrong", "class-mismatch"),
    ("llmav_zv_0x41f2d5040726c5328f8366f17041ec012ac8f338.sol", "unchecked_low_level_calls", 164, "wrong", "class-mismatch"),
    ("llmav_zv_0x43e49c79172a1be3ebb4240da727c0da0fa5d233.sol", "arithmetic", 105, "wrong", "class-mismatch"),
    ("llmav_zv_0x43e49c79172a1be3ebb4240da727c0da0fa5d233.sol", "unchecked_low_level_calls", 141, "wrong", "class-mismatch"),
    ("llmav_zv_0x4b19f307dda1be6bc17c999bc29e24633155c990.sol", "arithmetic", 72, "wrong", "adjacent"),
    ("llmav_zv_0x5158cf97c3e001b402ccb0f9063736ee8d6dad5a.sol", "unchecked_low_level_calls", 30, "wrong", "adjacent"),
    ("llmav_zv_0x5158cf97c3e001b402ccb0f9063736ee8d6dad5a.sol", "unchecked_low_level_calls", 36, "wrong", "adjacent"),
    ("llmav_zv_0x5158cf97c3e001b402ccb0f9063736ee8d6dad5a.sol", "unchecked_low_level_calls", 52, "wrong", "class-mismatch"),
    ("llmav_zv_0x566c1023aaf10180b4eb9533050fbf91d7792af1.sol", "unchecked_low_level_calls", 82, "wrong", "adjacent"),
    ("llmav_zv_0x5b2ff75d7eaa47db475707dae12a688102ef4290.sol", "arithmetic", 72, "wrong", "unrelated"),
    ("llmav_zv_0x748defc02aa6221ae4db129bbe7e6a97537a6f45.sol", "front_running", 58, "wrong", "class-mismatch"),
    ("llmav_zv_0x7d3ae940eb73dc9131758ad2e326c7d863b0916a.sol", "front_running", 44, "wrong", "unrelated"),
    ("llmav_zv_0x98f0485cdd22710a9a923e616567eadfe62e258e.sol", "front_running", 117, "wrong", "unrelated"),
    ("llmav_zv_0xa0388ffb2a3c198dee723135e0caa423840b375a.sol", "time_manipulation", 209, "wrong", "unrelated"),
    ("llmav_zv_0xa623bca1460bb9207aa8b4ad00faea3f30f0c549.sol", "unchecked_low_level_calls", 41, "wrong", "adjacent"),
    ("llmav_zv_0xaed5a41450b38fc0ea0f6f203a985653fe187d9c.sol", "front_running", 17, "wrong", "class-mismatch"),
    ("llmav_zv_0xc5b2508e878af367ba4957bdbeb2bbc6da5bb349.sol", "unchecked_low_level_calls", 22, "wrong", "unrelated"),
    ("llmav_zv_0xc5b2508e878af367ba4957bdbeb2bbc6da5bb349.sol", "unchecked_low_level_calls", 23, "wrong", "unrelated"),
    ("llmav_zv_0xc7dfe4304bd4c9dd6ed414443c077fc06501e9ac.sol", "access_control", 90, "wrong", "adjacent"),
    ("llmav_zv_0xd8d4e59fabb7d8a1d013d577689cb612a8e5f826.sol", "arithmetic", 76, "wrong", "adjacent"),
    ("llmav_zv_0xd8d4e59fabb7d8a1d013d577689cb612a8e5f826.sol", "time_manipulation", 179, "wrong", "class-mismatch"),
    ("llmav_zv_0xeb17adcc8cf24d2d6813f50f647b613df01014a2.sol", "arithmetic", 60, "wrong", "division"),
    ("llmav_zv_0xf36b0f457999cbbb436eeb28dbb5944bfc3f99de.sol", "arithmetic", 180, "wrong", "class-mismatch"),
]

# ADJUDICATED (audit A4): a sample of A3's disagreements with CGT's ZEUS verdicts,
# drawn per (class, direction) with random.Random(7) in the order of the label table
# (5 arithmetic, 5 front running, 5 denial of service, 4 time manipulation, 3
# reentrancy where only ZEUS flags the class; 4 unchecked low-level calls where only
# LLMAV does), each read by hand on 2026-12-06. verdict: "llmav" = LLMAV's reading is
# right, "zeus" = the class is present and LLMAV misses it, "definition" = ZEUS counts
# something DASP's class does not (block.number deadlines are not timestamp
# dependence).
ADJUDICATED = [
    dict(address="0x9d5bdaa9d82782c03402dd5c675ae3e45b3102e2", category="arithmetic", direction="zeus_only",
         verdict="llmav", note="msg.value - 3 ether is guarded by msg.value > 3 ether; sums of ether amounts"),
    dict(address="0xaf2b8e6114da000176c506f77b173251c16b511d", category="arithmetic", direction="zeus_only",
         verdict="llmav", note="the only addition is SafeMath's, followed by an assert"),
    dict(address="0x33a8ea1c8c6294c9f65f3dad7ca7f037bd09f951", category="arithmetic", direction="zeus_only",
         verdict="llmav", note="fee and bankroll arithmetic on received ether; no reachable overflow"),
    dict(address="0x87e093f4a39bc0f486f59e45af64d2d669d61b5b", category="arithmetic", direction="zeus_only",
         verdict="llmav", note="map lookup - 1 in a constant function; the array index then reverts"),
    dict(address="0x75aa81161e07483f6ca199fef46c13eb13d190be", category="arithmetic", direction="zeus_only",
         verdict="llmav", note="stake - nextStake with nextStake a fraction of stake; block arithmetic guarded"),
    dict(address="0x7fe180e63198e50057c3f2817d058e8904c650e3", category="front_running", direction="zeus_only",
         verdict="llmav", note="organizer-only refund; no transaction-order race"),
    dict(address="0x5ae14c0101e0a40c709340592f1f1c052ef4ab92", category="front_running", direction="zeus_only",
         verdict="llmav", note="presale refunds of the sender's own balance"),
    dict(address="0xc90233644d2eeb37a7ec641072c85ad272ef2feb", category="front_running", direction="zeus_only",
         verdict="llmav", note="profit splitter pays stored shares; no price or reward race"),
    dict(address="0xd2f7bba33a3b81792c0f9cc2de6d9266002a5591", category="front_running", direction="zeus_only",
         verdict="llmav", note="owner-only forwarding to a fixed contract"),
    dict(address="0xf36b0f457999cbbb436eeb28dbb5944bfc3f99de", category="front_running", direction="zeus_only",
         verdict="llmav", note="game refunds the sender's own deposit"),
    dict(address="0x40ebf2d6e998a76a848c41908733b26e04adffe2", category="denial_of_service", direction="zeus_only",
         verdict="llmav", note="send inside a condition that throws; nobody else is blocked"),
    dict(address="0x6846b938f9be9f1eeeb9bfd853636c805f8f54d3", category="denial_of_service", direction="zeus_only",
         verdict="zeus", note="transfers loop over storage arrays that grow with every transfer (gas limit)"),
    dict(address="0x8c0a599d3ff4d3344cb93ae49247c11b645c5e44", category="denial_of_service", direction="zeus_only",
         verdict="zeus", note="fipsPublishDataMulti loops over a caller-supplied array of any length: a gas-limit "
                              "DoS under the convention LLMAV applies to other contracts' batch loops"),
    dict(address="0xf1c1648f6f0edbcf7d898441b88e489cfaace11d", category="denial_of_service", direction="zeus_only",
         verdict="zeus", note="payout loop throws when one payee's send fails, blocking every later payout"),
    dict(address="0x673f0dec1416803a39d50760c697fb26f4c539b0", category="denial_of_service", direction="zeus_only",
         verdict="llmav", note="send to msg.sender only; a failure blocks no one else"),
    dict(address="0x40360631db85eddab268dd1b6ffea4377733e125", category="time_manipulation", direction="zeus_only",
         verdict="definition", note="block.number deadline, no timestamp"),
    dict(address="0x51dce38369b7d57d367fa1b738723a626f15b8ff", category="time_manipulation", direction="zeus_only",
         verdict="definition", note="presale phases by block.number"),
    dict(address="0x4fd997ed7c10dbd04e95d3730cd77d79513076f2", category="time_manipulation", direction="zeus_only",
         verdict="definition", note="presale phases by block.number"),
    dict(address="0xaa93338ef3b64a50dcfb2eba57a1eb4ad59d955b", category="time_manipulation", direction="zeus_only",
         verdict="definition", note="claim and suicide deadlines by block.number"),
    dict(address="0x78d4f849aab2b0a5a66f76b9b1ff47da5a9ae492", category="unchecked_low_level_calls",
         direction="llmav_only", verdict="llmav", note="send results ignored on both labelled lines"),
    dict(address="0x559b52b6a30ba913a7e8f85c4a6aa443a0fe66ab", category="unchecked_low_level_calls",
         direction="llmav_only", verdict="llmav", note="returns owner.send's result to a caller that ignores it"),
    dict(address="0x4671ebe586199456ca28ac050cc9473cbac829eb", category="unchecked_low_level_calls",
         direction="llmav_only", verdict="llmav", note="owner.send(this.balance) unchecked"),
    dict(address="0x50cb0011a52a8415deae370301d78369e6089fa2", category="unchecked_low_level_calls",
         direction="llmav_only", verdict="llmav", note="targetAddr.send unchecked"),
    dict(address="0xd2f7bba33a3b81792c0f9cc2de6d9266002a5591", category="reentrancy", direction="zeus_only",
         verdict="llmav", note="calls to a fixed contract; no state written after them"),
    dict(address="0x5f0d0c4c159970fda5adc93a6b7f17706fd3255c", category="reentrancy", direction="zeus_only",
         verdict="llmav", note="stateless splitter; the calls are unchecked, which LLMAV labels"),
    dict(address="0x949bed886c739f1a3273629b3320db0c5024c719", category="reentrancy", direction="zeus_only",
         verdict="llmav", note="approveAndCall after the allowance is set; no stale state"),
]


# ----------------------------------------------------------------------- report --
def _table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(out)


def render(document):
    """LLMAV_REPORT.md from the vetting document."""
    summary, audit_, contracts = document["summary"], document["audit"], document["contracts"]
    status = summary["status"]
    lines = ["# LLMAV vetting report", "",
             "Generated by `python -m hcg vet --source LLMAV` (`hcg/datasets/llmav.py`); every number "
             "below is in `llmav_vetting.json`. Sources: " +
             ", ".join("%s@%s" % (k, v[:8]) for k, v in document["sources"].items()) + ".", "",
             "## Result", "",
             "%d of %d LLMAV contracts are viable for Dataset B; %d are left out%s." % (
                 status.get("viable", 0), len(contracts), status.get("discarded", 0),
                 ", %d wait for review" % status["review"] if status.get("review") else ""), ""]
    lines += [_table(["Class", "Buggy contracts", "Negatives", "Labelled lines", "Labels reach HCG nodes",
                      "Labels reach Slither CFG"],
                     [(c, v["buggy"], v["negatives"], v["labelled_lines"], v["reach_hcg"], v["reach_slither"])
                      for c, v in summary["categories"].items()]), "",
              "Negatives of a class are the viable contracts without that class's labels. The last two "
              "columns count buggy contracts with at least one labelled line on a graph node.", "",
              "Viable kinds: %s. Compile steps: %s. Near-duplicate groups: %d (folds must keep a group "
              "on one side)." % (summary["kinds"], summary["compile_steps"], summary["groups"]), "",
              "## Rules", ""] + ["- %s" % r for r in document["rules"]]
    lines += ["", "## Why contracts are left out (first reason)", "",
              _table(["Rule", "Contracts"], sorted(summary["first_reason"].items())), ""]
    lines += ["## How far the data can be trusted", "",
              "**A1 provenance.** SmartBugs Results against SmartBugs Wild: %s. ZEUS against CGT's "
              "Etherscan copies: %s." % (audit_["provenance_smartbugs_wild"], audit_["provenance_cgt_zeus"]), "",
              "**A2 SmartBugs Curated** (left out as Dataset A's, but a check of the annotators): %s." %
              audit_["smartbugs_curated"], "",
              "**A3 ZEUS against CGT's consolidated verdicts** (ZEUS authors' manual labels, consolidated by Di "
              "Angelo and Salzer):", "",
              _table(["Class", "Both", "CGT only", "LLMAV only", "Neither", "Kappa"],
                     [(c, t.get("both", 0), t.get("reference_only", 0), t.get("llmav_only", 0), t.get("neither", 0),
                       t["kappa"]) for c, t in audit_["zeus_vs_cgt"].items()]), "",
              "**A4 adjudication** of a seeded sample of A3's disagreements, read by hand "
              "(`ADJUDICATED` in the module):", "",
              _table(["Class", "Who flags it", "Verdict", "Contracts"],
                     [(a["category"], a["direction"], a["verdict"], a["contracts"]) for a in audit_["adjudication"]]),
              "", "`llmav`: LLMAV is right. `zeus`: the class is present and LLMAV misses it. `definition`: "
              "a block.number deadline, outside DASP's time class but inside SWC-116, which is Dataset B's "
              "definition of time manipulation, so under B's definition LLMAV misses it too.", "",
              "**A5 Table 8:** %s (one ZEUS and one Curated address appear in two rows each; they are counted "
              "once)." % audit_["table8"], "",
              "**A6 repeat annotations** (the same code annotated under two rows): %s." %
              audit_["repeat_annotations"], ""]
    review = collections.Counter((r["verdict"], r["code"]) for e in contracts.values() for r in e.get("review", []))
    lines += ["## Labels read by hand", "",
              _table(["Verdict", "Reason", "Labels"], [(v, c, n) for (v, c), n in sorted(review.items())]), ""]
    lines += ["## Every contract left out", ""]
    by_rule = collections.defaultdict(list)
    for name, entry in sorted(contracts.items()):
        if entry["status"] != "viable":
            first = entry.get("reasons", ["waiting for review"])[0]
            by_rule[first.split(" ")[0]].append((name, first))
    for rule in sorted(by_rule):
        lines += ["### %s (%d)" % (rule, len(by_rule[rule])), "",
                  _table(["Contract", "Reason"], [(n, r.replace("|", "/")) for n, r in by_rule[rule]]), ""]
    return "\n".join(lines) + "\n"
