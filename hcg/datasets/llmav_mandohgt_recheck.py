"""Recheck LLMAV exclusions against the pinned MANDO-HGT baseline.

No legacy HCG/DFG/EdgeSem gate, no change to the published corpus or labels.
Technical pass is not dataset admission. R2 remains a separate review queue.
Outputs are fresh, per-contract JSON evidence, an aggregate report and repair overlays.
"""
import argparse
import collections
import concurrent.futures
import csv
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import traceback

from hcg.compiled import check, pragma, repair, solidity
from hcg.compiled.build import refusals
from hcg.sources import annotations, composition, repos
from mandohgt import config, sources

ROOT = Path(__file__).resolve().parents[2]
BASE = "6507824f42fe2a151dff2444c3bbbd4daee55164"
EXPECTED = {"R2": 134, "R6": 135, "R7": 14, "R8": 10}
SOURCE = "da079440bf2cf4fd803c864ef29aeea8a3da50c3"
COMMENT_PATCH = "llmav_sbr_0xd4616cbb5c26d39c858b9a963efa66d83747b244.sol"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf8")
    tmp.replace(path)


def first_rule(entry):
    return entry["reasons"][0].split()[0] if entry.get("reasons") else None


def read_source(label_root, name, entry, csv_rows):
    raw = (label_root / entry["origin"]).read_bytes()
    normalized = composition.normalize(raw)
    if sha(raw) != entry["origin_sha256"] or sha(normalized) != entry["sha256"]:
        raise ValueError("source hash mismatch: " + name)
    # Reparse each original CSV row, not merely the old review's verdict.
    for row_number in entry["rows"]:
        row = csv_rows[row_number - 2]
        recs, other = annotations.llmav_tags(row["tag"])
        if (row["label"].strip() != entry["subset"]
                or row["contract"].strip().lower() != entry["address"]
                or {r["category"]: r["lines"] for r in recs} != entry["labels"]
                or other != entry.get("other_labels", {})):
            raise ValueError("original CSV disagrees with manifest: " + name)
    return normalized.decode("utf8")


def coordinates(text, labels):
    """Independent positional evidence, not a semantic vulnerability oracle."""
    lines = text.split("\n")
    clean = solidity.strip_comments(text).split("\n")
    result = {}
    for category, numbers in labels.items():
        result[category] = []
        for n in numbers:
            valid = 1 <= n <= len(lines)
            code = clean[n - 1].strip() if valid else ""
            if not valid:
                kind = "out_of_range"
            elif not code:
                kind = "blank_or_comment"
            elif re.fullmatch(r"[{}]+;?", code):
                kind = "brace_only"
            elif re.match(r"^(?:event|emit)\b", code):
                kind = "event_statement_or_declaration"
            else:
                kind = "code_requires_contextual_review"
            result[category].append(dict(
                line=n, coordinate=kind, code=code,
                context=[{"line": i, "text": lines[i - 1]}
                         for i in range(max(1, n - 5), min(len(lines), n + 5) + 1)] if valid else []))
    return result


def comment_patch(name, text, protected):
    """One narrowly justified NatSpec-only repair, never on a labelled line."""
    if name != COMMENT_PATCH:
        return None
    lines = text.split("\n")
    matches = [i for i, line in enumerate(lines) if re.match(r"^\s*///\s*@param\s+_affCode\b", line)]
    if len(matches) != 1:
        return None
    i = matches[0]
    if i + 1 in protected:
        return None
    before = lines[i]
    lines[i] = before.replace("@param _affCode", "Affiliate code:", 1)
    fixed = "\n".join(lines)
    if solidity.strip_comments(text).split() != solidity.strip_comments(fixed).split():
        raise AssertionError("comment-only repair changed non-comment tokens")
    return fixed, [dict(line=i + 1, kind="manual", before=before, after_chars=len(lines[i]),
                        reason="NatSpec parameter absent from declaration; comment only")]


def graph_error(graph):
    if graph.get("slither"):
        return "slither: " + graph["slither"]
    if graph.get("generator"):
        return "generator: " + graph["generator"]
    if not graph.get("cfg_nodes") or not graph.get("cg_nodes"):
        return "generator: empty CFG or CG"
    return None


def attempt(name, text, original, labels, store, python, store_dir, pre_edits, rounds):
    """Reuse the original repair and single-file upstream generator checker."""
    protected = {n for nums in labels.values() for n in nums}
    attempts = []
    refused = set()
    for _ in range(rounds):
        res = repair.repair(text, name, store, None, protected, refused)
        rec = dict(step=res["step"], compiler=res["compiler"], tried=res["tried"])
        attempts.append(rec)
        if res["step"] == "unfixed":
            return None, attempts
        fixed = res["text"]
        edits = pre_edits + res["edits"]
        problems = check.label_safe(original, fixed, protected, edits)
        if problems or any(original.split("\n")[n-1] != fixed.split("\n")[n-1]
                           for n in protected if 1 <= n <= len(original.split("\n"))):
            rec["label_safety_errors"] = problems or ["edited labelled line"]
            return None, attempts
        # Explicitly verify the compiler chosen by the unchanged generator.
        selected, _ = check.compiler_for(fixed, store)
        if selected != res["compiler"]:
            rec["compiler_selection_error"] = selected
            return None, attempts
        graph = check.generator_check([(name, fixed)], python, store_dir, ROOT, timeout=300)[name]
        rec["graph"] = graph
        if graph.get("compiler") != "solc-" + selected:
            rec["compiler_selection_error"] = graph.get("compiler")
            return None, attempts
        error = graph_error(graph)
        if error is None:
            covered = set(graph.get("cfg_lines", []))
            missed = {c: sorted(set(nums) - covered) for c, nums in labels.items()}
            return dict(text=fixed, compiler=selected, step=res["step"], edits=edits,
                        cfg_nodes=graph["cfg_nodes"], cg_nodes=graph["cg_nodes"],
                        cfg_lines=sorted(covered), missed=missed), attempts
        rec["graph_error"] = error
        refused.update(refusals(res["compiler"], error, store))
    return None, attempts


def one(name, entry, label_root, csv_rows, store, python, store_dir, out):
    rule = first_rule(entry)
    result = dict(name=name, previous_rule=rule, previous_reasons=entry["reasons"],
                  origin=entry["origin"], original_sha256=entry["origin_sha256"],
                  normalized_sha256=entry["sha256"], kind=entry["kind"],
                  labels=entry["labels"], other_labels=entry.get("other_labels", {}),
                  previous_review=entry.get("review", []),
                  admission="not_decided", technical_status="not_run")
    try:
        text = read_source(label_root, name, entry, csv_rows)
        all_labels = dict(entry["labels"], **entry.get("other_labels", {}))
        result["coordinates"] = coordinates(text, all_labels)
        protected = {n for nums in all_labels.values() for n in nums}
        fixed, history = attempt(name, text, text, all_labels, store, python, store_dir, [], 5)
        result["attempts"] = history
        if fixed is None and rule in ("R7", "R8"):
            patch = comment_patch(name, text, protected)
            if patch:
                fixed, history = attempt(name, patch[0], text, all_labels, store,
                                         python, store_dir, patch[1], 5)
                result["manual_attempts"] = history
        if fixed is None:
            result["technical_status"] = "failed"
        else:
            repaired = fixed.pop("text")
            result.update(fixed)
            result["compiled_sha256"] = sha(repaired.encode("utf8"))
            result["technical_status"] = "cfg_cg_pass"
            if repaired != text:
                path = out / "overlays" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(repaired, encoding="utf8")
            result["target_line_coverage"] = {
                c: not fixed["missed"][c] for c in entry["labels"]}
            # No R2 sample is promoted on the basis of syntax or CFG coverage.
            if rule == "R2":
                result["admission"] = "independent_semantic_review_required"
            elif fixed["step"] == "pragma-outside":
                result["admission"] = "compiler_semantics_review_required"
            elif not all(result["target_line_coverage"].values()):
                result["admission"] = "line_projection_review_required"
            else:
                result["admission"] = "technical_candidate_only"
    except Exception as exc:
        result["technical_status"] = "indeterminate"
        result["error"] = repr(exc)
        result["traceback"] = traceback.format_exc()
    write_json(out / "contracts" / (name + ".json"), result)
    print(name, rule, result["technical_status"], result["admission"], flush=True)
    return result


def report(out, results, provenance):
    counts = collections.defaultdict(collections.Counter)
    categories = collections.defaultdict(collections.Counter)
    for e in results:
        counts[e["previous_rule"]][e["technical_status"]] += 1
        counts[e["previous_rule"]][e["admission"]] += 1
        if e["technical_status"] == "cfg_cg_pass":
            for c, covered in e["target_line_coverage"].items():
                categories[c]["graph_pass"] += 1
                categories[c]["all_label_lines_covered"] += int(covered)
                if e["admission"] == "technical_candidate_only":
                    categories[c]["technical_candidate"] += 1
    doc = dict(provenance=provenance, counts=dict(counts), categories=dict(categories),
               complete=len(results) == sum(EXPECTED.values()),
               contracts=sorted(results, key=lambda e: e["name"]))
    write_json(out / "recheck.json", doc)
    md = ["# LLMAV MANDO-HGT recheck", "",
          "These are per-file CFG/CG technical results, not an admitted dataset. "
          "R2 semantic verdicts and SemGraph have not been established by this run.", "",
          "| Prior exclusion | Expected | CFG+CG pass | Failed | Indeterminate | Technical candidates |",
          "|---|---:|---:|---:|---:|---:|"]
    for rule, expected in EXPECTED.items():
        c = counts[rule]
        md.append("| %s | %d | %d | %d | %d | %d |" % (
            rule, expected, c["cfg_cg_pass"], c["failed"], c["indeterminate"],
            c["technical_candidate_only"]))
    md += ["", "Original labels remain unchanged. Review evidence, full attempt histories and "
            "compiled overlays are included in the artifact.", ""]
    (out / "REPORT.md").write_text("\n".join(md), encoding="utf8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label-root", type=Path, required=True)
    p.add_argument("--solc", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any((out / "contracts").glob("*.json")):
        raise RuntimeError("refuse stale result directory")
    pins = repos.verify(args.label_root, ("LLMAV",))
    if pins["LLMAV"] != SOURCE:
        raise RuntimeError("incorrect LLMAV revision")
    manifest = ROOT / "hcg/datasets/llmav_vetting.json"
    doc = json.loads(manifest.read_text(encoding="utf8"))
    selected = [(n, e) for n, e in doc["contracts"].items() if first_rule(e) in EXPECTED]
    if dict(collections.Counter(first_rule(e) for _, e in selected)) != EXPECTED:
        raise RuntimeError("candidate cohort differs from frozen manifest")
    with (args.label_root / "LLMAV/csvs/sample_of_interest.csv").open(newline="", encoding="utf8") as h:
        csv_rows = list(csv.DictReader(h))
    store = {v: (args.solc / ("solc-" + v)).resolve() for v in config.compilers("B")}
    for version, path in store.items():
        if sha(path.read_bytes()) != config.solc_build(version)[1]:
            raise ValueError("compiler hash mismatch: " + version)
    versions = {p: importlib.metadata.version(p) for p in
                ("slither-analyzer", "crytic-compile", "networkx", "numpy", "scipy", "pygraphviz")}
    if (sys.version_info[:2] != (3, 8) or versions["slither-analyzer"] != "0.8.0"
            or versions["crytic-compile"] != "0.2.0" or versions["networkx"] != "2.5.1"):
        raise RuntimeError("not the faithful environment: " + repr(versions))
    provenance = dict(manifest_sha256=sha(manifest.read_bytes()), base_commit=BASE,
                      git_head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                      llmav_commit=SOURCE, versions=versions, python=sys.version,
                      hash_seed=os.environ.get("PYTHONHASHSEED"), compiler_count=len(store))
    write_json(out / "provenance.json", provenance)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(one, n, e, args.label_root, csv_rows, store,
                            Path(sys.executable), args.solc.resolve(), out) for n, e in selected]
        for job in concurrent.futures.as_completed(jobs):
            results.append(job.result())
            if len(results) % 10 == 0:
                report(out, results, provenance)
    report(out, results, provenance)
    print((out / "REPORT.md").read_text(), flush=True)


if __name__ == "__main__":
    main()
