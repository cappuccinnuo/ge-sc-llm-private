"""Metrics, ablation tables and reports (PROMPTS 3.9): CP3 failure aggregation, the CP7
retrieval benchmark, and the CP10 evaluation runner. Policy stays in the pipeline."""
import gzip
import hashlib
import io
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from compile_repair.agents.stage2 import agents_from_config
from compile_repair.core.model import CompilationUnit, SourceFile
from compile_repair.core.store import ArtifactStore
from compile_repair.evaluation.benchmark import SourceLayout, damage_repair_sample, mutation_sites, single_file_run
from compile_repair.pipeline import repair_unit
from compile_repair.rag.retrieve import Query, retrieve
from compile_repair.toolchain.project import ProjectIndex, resolve_project
from compile_repair.toolchain.solc import (
    classify_constraints, classify_diagnostic, classify_slither, load_trusted_compilers, parse_diagnostics,
    version_tuple)


def classify_record(record):
    """Return every observed failure label; per-category unit counts deduplicate.

    An unrepaired unit can have several compiler diagnostics/failed versions.
    A unit accepted by all applicable gates contributes no failure labels.
    Raw source is read only to interpret located messages, never emitted here.
    """
    if record["status"] == "success":
        return []
    originals = [Path(s["path"]).read_bytes() for s in record["inputs"]]
    rows = []
    for attempt in record["attempts"]:
        if attempt["stage"] == "input_format":
            category = "non_solidity_input" if record["reason"] == "non_solidity_input" else "standard_json_input"
            rows.append(dict(attempt, category=category))
            continue
        if attempt["stage"] == "project_assembly":
            rows.extend(dict(issue, stage="project_assembly") for issue in attempt["issues"])
            continue
        if attempt["stage"] == "environment_plan":
            rows.append(dict(classify_constraints(attempt["error_first_line"], originals),
                             stage="environment_plan"))
            continue
        compiled = attempt.get("solc")
        if not compiled:
            continue
        version = attempt["version"]
        if compiled["timed_out"]:
            rows.append({"category": "other", "subtype": "solc_timeout", "stage": "solc", "version": version,
                         "template": "solc invocation timeout"})
        elif compiled["returncode"] != 0:
            for diagnostic in parse_diagnostics(compiled["stderr"]):
                path = diagnostic["filename"]
                source = b""
                if path:
                    target = (Path(compiled["cwd"]) / path).resolve()
                    # Only already-recorded working inputs may supply evidence.
                    if len(record["inputs"]) == 1 and target == Path(compiled["source_path"]).resolve():
                        source = target.read_bytes()
                    elif Path(compiled["cwd"]).resolve() in target.parents:
                        source = target.read_bytes() if target.is_file() else b""
                elif len(record["inputs"]) == 1:
                    source = Path(compiled["source_path"]).read_bytes()
                row = classify_diagnostic(diagnostic, source)
                if row["failure"]:
                    rows.append(dict(row, version=version, stage="solc"))
        elif attempt.get("slither"):
            analysis = attempt["slither"]
            if analysis.get("graph_unusable_reason") == "duplicate_contract_names":
                rows.append({"category": "slither_incomplete", "subtype": "duplicate_contract_names",
                             "stage": "slither", "version": version, "repair_route": "tool_limitation"})
            if not analysis.get("project_binding", {"complete": True})["complete"]:
                rows.append({"category": "slither_incomplete", "stage": "slither",
                             "subtype": "project_binding_rejected", "version": version,
                             "repair_route": "tool_limitation",
                             "binding_evidence": analysis["project_binding"]})
            if not analysis["d3"]:
                rows.append(dict(classify_slither(analysis, originals),
                                 stage="slither", version=version))
    if not rows:
        rows.append({"category": "other", "template": record["reason"] or "no classified diagnostic"})
    return rows


def primary_causes(record, failures=None):
    """Attribute an unrepaired unit to the earliest blocking stage or common diagnostics."""
    if record["status"] == "success":
        return {"categories": [], "by_version": {}}
    failures = classify_record(record) if failures is None else failures
    for stage in ("input_format", "environment_plan", "project_assembly"):
        labels = sorted({row["category"] for row in failures if row.get("stage") == stage})
        if labels:
            return {"categories": labels, "by_version": {}}
    attempts = [attempt for attempt in record["attempts"] if attempt.get("solc")]
    successful = {a["version"] for a in attempts if a["solc"]["returncode"] == 0}
    if successful:
        labels = {r["category"] for r in failures if r.get("stage") == "slither"
                  and r["version"] in successful}
        return {"categories": sorted(labels or {"slither_incomplete"}), "by_version": {}}
    versions = {a["version"]: set() for a in attempts}
    for row in failures:
        if row.get("version") in versions:
            versions[row["version"]].add(row["category"])
    if not versions:
        return {"categories": ["other"], "by_version": {}}
    for labels in versions.values():
        if not labels:
            labels.add("other")
    # A pragma rejection says nothing about the source on a compatible compiler.
    # Keep all observed labels in by_version, including candidates that only reject the version.
    compatible = [labels - {"version_mismatch"} for labels in versions.values()
                  if labels - {"version_mismatch"}]
    common = set.intersection(*compatible) if compatible else set()
    return {"categories": sorted(common or {"version_dependent"}),
            "by_version": {v: sorted(labels) for v, labels in versions.items()}}


def aggregate_failures(classifications, categories):
    """Count units, not diagnostics; preserve zero-frequency taxonomy categories.

    classifications rows carry corpus, unit_id, entry_sha256, status, failures.
    Category percentages may sum above 100 because labels are non-exclusive.
    """
    counts, by_corpus, examples, templates = Counter(), defaultdict(Counter), defaultdict(set), Counter()
    total, failed, successes = Counter(), Counter(), Counter()
    packages, import_paths, candidates = Counter(), Counter(), Counter()
    for row in classifications:
        corpus = row["corpus"]
        total[corpus] += 1
        if row["status"] == "success":
            successes[corpus] += 1
            continue
        failed[corpus] += 1
        labels = {failure["category"] for failure in row["failures"]}
        for category in labels:
            counts[category] += 1
            by_corpus[category][corpus] += 1
            examples[category].add(row["entry_sha256"])
        for failure in row["failures"]:
            template = failure.get("template") or failure.get("error_template") or failure.get("reason")
            if failure["category"] == "other":
                templates[template or "<absent>"] += 1
        # Count unresolved import occurrences once per compiled unit/source
        # location, not once per compiler candidate.
        seen = set()
        for failure in row["failures"]:
            key = (failure.get("source_path"), failure.get("start"), failure.get("path"))
            if key in seen:
                continue
            seen.add(key)
            if failure.get("package"):
                packages[failure["package"]] += 1
                import_paths[failure["path"]] += 1
            if failure.get("candidate_kind"):
                candidates[failure["candidate_kind"]] += 1
    denominator = sum(failed.values())
    table = []
    for name in sorted(set(categories) | set(counts)):
        table.append({"category": name, "units": counts[name],
            "fraction_remaining_failures": counts[name] / denominator if denominator else 0,
            "by_corpus": dict(by_corpus[name]), "example_sha256": sorted(examples[name])[:3]})
    return {"total": dict(total), "success": dict(successes), "remaining_failures": dict(failed),
            "category_unit_counts": table, "categories_are_nonexclusive": True,
            "other_templates": dict(templates), "unresolved_packages": dict(packages),
            "unresolved_import_paths": dict(import_paths), "relative_basename_candidates": dict(candidates),
            "import_count_basis": "unique importer/byte-position/path per compilation unit; closures overlap"}


def parseable_version_blockers(by_version):
    """Return shared labels on candidates without the two parser-blocking diagnostics.

    An empty result means no common blocker was observed (including no parseable
    candidate). This supplementary evidence never changes the primary cause.
    """
    parser_failures = {"parser_error_other", "unbalanced_structure"}
    remaining = [set(labels) - {"version_mismatch"} for labels in by_version.values()
                 if parser_failures.isdisjoint(labels) and set(labels) - {"version_mismatch"}]
    return sorted(set.intersection(*remaining)) if remaining else []


def aggregate_attributions(classifications, categories):
    """Report both candidate conventions from the same population and denominator."""
    primary_rows, all_rows, combinations = [], [], Counter()
    blockers, exclusions, unmeasured = [], Counter(), Counter()
    for item in classifications:
        primary = item["primary"]
        if "non_solidity_input" in primary["categories"]:
            exclusions[item["corpus"]] += 1
            continue
        if item["status"] == "unmeasured":
            unmeasured[item["corpus"]] += 1
            continue
        row = {key: item[key] for key in ("unit_id", "status", "corpus", "entry_sha256")}
        any_rows = [{"category": category} for category in item["any_categories"]]
        all_rows.append(dict(row, failures=any_rows))
        primary_rows.append(dict(row, failures=[{"category": c} for c in primary["categories"]]))
        if "version_dependent" in primary["categories"]:
            labels = parseable_version_blockers(primary["by_version"]) or ["none"]
            blockers.append(dict(row, failures=[{"category": label} for label in labels]))
            for version, labels in primary["by_version"].items():
                combinations[(version, tuple(labels))] += 1
    def table(rows, names):
        counts = aggregate_failures(rows, names)
        return {key: counts[key] for key in (
            "total", "success", "remaining_failures", "category_unit_counts",
            "categories_are_nonexclusive")}

    return {
        "primary": table(primary_rows, list(categories) + ["version_dependent"]),
        "any_candidate": table(all_rows, categories),
        "non_solidity_by_corpus": dict(exclusions),
        "unmeasured_by_corpus": dict(unmeasured),
        "version_dependent_blockers": {
            "units": len(blockers),
            "category_unit_counts": aggregate_failures(blockers, ["none"])["category_unit_counts"]},
        "version_dependent_combinations": [
            {"version": version, "categories": list(labels), "units": count}
            for (version, labels), count in sorted(combinations.items(), key=lambda pair: (-pair[1], pair[0]))]}


def dependency_benchmark_summary(rows):
    """Aggregate the two denominators and all graph metrics without dropping failed repairs."""
    groups = defaultdict(list)
    for row in rows:
        groups[(row["split"], row["operator"])].append(row)
    output = {}
    for (split, operator), samples in sorted(groups.items()):
        scores = [r["score"] for r in samples]
        item = dict(units=len(samples), compiled=sum(s["compiled"] for s in scores),
                    exact=sum(s["exact"] for s in scores), exact_ratio=sum(s["exact"] for s in scores)/len(scores),
                    removed_by_repair=sum(s["removed_by_repair"] for s in scores),
                    names=dict(Counter(s["counter_correspondence"]["status"] for s in scores)),
                    change_levels=dict(Counter(r["change_level"] for r in samples)))
        if operator == "standard_json_input":
            item["recovered_nodes"] = sum(s["affected_by_damage"] - s["lost"] for s in scores)
            item["lost"] = sum(s["lost"] for s in scores)
            item["added"] = sum(s["added"] for s in scores)
            output.setdefault(split, {})[operator] = item
            continue
        for view in ("main", "surviving"):
            stats = [s if view == "main" else s["surviving"] for s in scores]
            item[view] = {}
            for metric in ("kept", "cfg_edges", "calls"):
                facts = [s[metric] for s in stats]
                if metric == "kept":
                    numerator = sum(f["equal"] for f in facts)
                    denominator = sum(f["units"] for f in facts)
                else:
                    numerator = sum(f["matched"] for f in facts)
                    denominator = sum(f["truth"] + f["repaired"] - f["matched"] for f in facts)
                item[view][metric] = dict(numerator=numerator, denominator=denominator,
                    pooled_ratio=numerator/denominator if denominator else 1.0,
                    mean_unit_ratio=sum(f["ratio"] for f in facts)/len(facts))
        if operator == "unresolved_package_import":
            comparisons = [equal for row in samples for equal in row["original_package_bytes_equal"].values()]
            item["original_package_files"] = dict(total=len(comparisons), equal=sum(comparisons),
                                                  ratio=sum(comparisons)/len(comparisons) if comparisons else None)
            item["units_with_all_original_package_bytes"] = sum(bool(r["original_package_bytes_equal"])
                    and all(r["original_package_bytes_equal"].values()) for r in samples)
        output.setdefault(split, {})[operator] = item
    return output


# ---- CP7: retrieval benchmark (PROMPTS 3.4, 4.7) -----------------------------------------

# Correct K1 knowledge per CP4 operator, fixed from the documentation before any retrieval
# was run: (file path pattern, heading pattern); a section is correct when its file matches
# and one heading of its title chain matches. Operators whose repair needs project or
# library context (K2/K3), or that no documentation section explains (codegen_only,
# parser_error_other), have no K1 truth and are not scored for K1.
_PRAGMA = ((r"layout-of-source-files\.rst$", r"^Version Pragma$"),)
_IMPORTS = ((r"layout-of-source-files\.rst$", r"^(Importing other Source Files|Paths|Import Paths)$"),
            (r"path-resolution\.rst$", r"."))
K1_TRUTH = {
    "closure_version_conflict": _PRAGMA, "unsupported_disjunction": _PRAGMA, "unsupported_expression": _PRAGMA,
    "unterminated_pragma": _PRAGMA, "pragma_missing_semicolon_candidate": _PRAGMA,
    "multiple_license_or_pragma": ((r"layout-of-source-files\.rst$", r"^(ABI Coder Pragma|ABIEncoderV2)$"),),
    "docstring_error": ((r"natspec-format\.rst$", r"^Tags$"),),
    "syntax_error": ((r"050-breaking-changes\.rst$", r"^Explicitness Requirements$"),
                     (r"(contracts|visibility-and-getters)\.rst$", r"^Visibility and Getters$")),
    "encoding": ((r"(types|value-types)\.rst$", r"^(String Literals( and Types)?|Unicode Literals)$"),),
    "type_error_other": ((r"control-structures\.rst$", r"^Control Structures$"),),
    "declaration_error": ((r"050-breaking-changes\.rst$", r"^Constructors$"),
                          (r"(contracts|inheritance|constructor)\.rst$", r"^Constructors?$")),
    "duplicate_definition": ((r"control-structures\.rst$", r"^Scoping and Declarations$"),),
    "unimplemented_feature": ((r"(types|reference-types)\.rst$", r"^Data [Ll]ocation( and [Aa]ssignment [Bb]ehaviou?r)?$"),),
    "io_error": _IMPORTS, "missing_relative_file": _IMPORTS,
    "standard_json_input": ((r"using-the-compiler\.rst$", r"^(Compiler Input and Output JSON Description|Input Description)$"),),
}


def k1_correct(entry, operator):
    """Whether a K1 entry is a correct section for the operator (K1_TRUTH)."""
    return any(re.search(path, entry.payload["path"]) and any(re.search(head, t) for t in entry.payload["titles"])
               for path, head in K1_TRUTH.get(operator, ()))


def receipt_queries(receipts, docs_versions):
    """One retrieval query per included CP4 sample, from its recorded first error line.

    The version is the sample's selected or environment version, otherwise the newest
    documented version of its series; the group is the CP4 project group.
    """
    newest = {}
    for v in docs_versions:
        series = ".".join(v.split(".")[:2])
        if series not in newest or version_tuple(v) > version_tuple(newest[series]):
            newest[series] = v
    samples = []
    for r in receipts:
        if r.get("outcome") != "included":
            continue
        line = r.get("selected_first_line") or r.get("environment_first_line") or ""
        version = r.get("environment_version") or newest.get(r.get("series"))
        categories = tuple(r.get("selected_categories") or r.get("environment_categories") or ())
        samples.append(dict(sample=r["mutation_sha256"], unit_id=r["unit_id"], operator=r["operator"],
                            split=r["split"], group=r["group"],
                            query=Query(errors=(line,), version=version, categories=categories, group=r["group"])))
    return samples


def retrieval_hits(kb, samples, correct, source, k_max):
    """Per sample, the 1-based rank of the first correct hit within k_max (None if absent)."""
    entries = {e.entry_id: e for e in kb.by_source[source]}
    ranks = []
    for sample in samples:
        hits = retrieve(kb, sample["query"], k_max, (source,))[source]
        rank = next((i + 1 for i, h in enumerate(hits) if correct(entries[h.entry_id], sample)), None)
        ranks.append(dict(sample=sample["sample"], operator=sample["operator"], split=sample["split"],
                          group=sample["group"], rank=rank, returned=len(hits)))
    return ranks


def hit_rates(ranks, ks):
    """Share of samples with a correct hit within each k, overall and per operator and split."""
    table = defaultdict(lambda: defaultdict(lambda: [0] * (len(ks) + 1)))
    for row in ranks:
        for key in (("all", row["split"]), (row["operator"], row["split"])):
            cell = table[key[0]][key[1]]
            cell[0] += 1
            for i, k in enumerate(ks):
                cell[i + 1] += int(row["rank"] is not None and row["rank"] <= k)
    return {name: {split: dict(samples=c[0], **{"hit@%d" % k: round(c[i + 1] / c[0], 4) for i, k in enumerate(ks)})
                   for split, c in splits.items()} for name, splits in table.items()}


def choose_k(rates, ks, split="dev", tolerance=0.95):
    """Smallest k whose dev hit rate reaches `tolerance` of the rate at the largest k (PROMPTS 4.7)."""
    cell = rates["all"][split]
    best = cell["hit@%d" % ks[-1]]
    return next(k for k in ks if cell["hit@%d" % k] >= tolerance * best)


# ---- CP10: evaluation runner, contribution, corpus, benchmark and ablation tables ----------

# Provenance step labels by PROMPTS 3.2 step; flags mark steps that change no byte.
STEP_LABELS = {"dependency": "3 dependency", "relative_import": "4 relative import", "normalize": "5 normalize",
               "migrate": "5 migration", "pragma_override": "6 pragma override", "stub": "7 stub",
               "structure": "8 structure", "slither_compat": "10 Slither rewrite",
               "stage1": "stage 1 agent", "stage2": "stage 2 agents"}
FLAG_LABELS = {"ast_only_compilation": "9 AST-only", "pragma_disjunction": "1 pragma disjunction"}
CLASSES = ("environment", "deterministic", "stage1", "stage2")


def contribution(record):
    """The latest stage that took part in a success (3.9 item 1), and every step that did.

    environment: compiled with no byte change (step 1/2, possibly 9 or a disjunction);
    deterministic: rule changes only; stage1 / stage2: an agent change was accepted.
    """
    names = {c["step"] for p in (record.get("provenance") or {}).values() for c in p.get("changes", [])}
    labels = sorted({STEP_LABELS.get(n, n) for n in names} | {FLAG_LABELS[f] for f in record.get("flags", ())
                                                             if f in FLAG_LABELS})
    if record.get("status") != "success":
        return None, labels
    kind = "stage2" if "stage2" in names else "stage1" if "stage1" in names else "deterministic" if names else "environment"
    return kind, labels


def evaluation_row(unit_id, corpus, categories, record, calls=None):
    """One unit's evaluation facts from its result.json (and llm_calls.json if any)."""
    levels = {p.get("level", "none") for p in (record.get("provenance") or {}).values()}
    kind, labels = contribution(record)
    spent = (calls or {}).get("calls", [])
    return dict(unit_id=unit_id, corpus=corpus, categories=list(categories), status=record.get("status"),
                reason=record.get("reason"), contribution=kind, steps=labels,
                level="rewrite" if "rewrite" in levels else "additive" if "additive" in levels else "none",
                llm_calls=sum(not c.get("cached") for c in spent), cached_calls=sum(bool(c.get("cached")) for c in spent),
                tokens=sum(c.get("input_tokens", 0) + c.get("output_tokens", 0) for c in spent),
                cost_usd=round(sum(c.get("cost_usd", 0.0) for c in spent), 6),
                stopped=(calls or {}).get("stopped"))


def _rate(part, whole):
    return round(part / whole, 4) if whole else None


def contribution_table(rows, key):
    """Successes per class of `contribution`, grouped by `key(row)` (corpus or category)."""
    table = defaultdict(lambda: dict(units=0, success=0, **{c: 0 for c in CLASSES}, steps=Counter()))
    for row in rows:
        for group in key(row):
            cell = table[group]
            cell["units"] += 1
            if row["status"] == "success":
                cell["success"] += 1
                cell[row["contribution"]] += 1
                cell["steps"].update(row["steps"])
    return {g: dict(c, rate=_rate(c["success"], c["units"]), steps=dict(sorted(c["steps"].items())))
            for g, c in sorted(table.items())}


def corpus_table(rows):
    """Repair rate, change-level distribution and cost per corpus (3.9 item 3)."""
    table = {}
    for corpus in sorted({r["corpus"] for r in rows}):
        part = [r for r in rows if r["corpus"] == corpus]
        success = [r for r in part if r["status"] == "success"]
        cost = round(sum(r["cost_usd"] for r in part), 6)
        table[corpus] = dict(units=len(part), success=len(success), rate=_rate(len(success), len(part)),
                             levels=dict(Counter(r["level"] for r in success)), llm_calls=sum(r["llm_calls"] for r in part),
                             tokens=sum(r["tokens"] for r in part), cost_usd=cost,
                             cost_per_success=round(cost / len(success), 6) if success else None)
    return table


def benchmark_table(rows):
    """Per operator: samples, repaired, exact, graph-equal, near-damage, byte-restored (3.9 item 2)."""
    table = {}
    for op in sorted({r["operator"] for r in rows}):
        part = [r for r in rows if r["operator"] == op]
        table[op] = dict(samples=len(part), success=sum(r["status"] == "success" for r in part),
                         exact=sum(r.get("exact") is True for r in part),
                         graph_equal=sum(r.get("graph_equal") is True for r in part),
                         exact_masking_metadata_hash=sum(r.get("exact_masking_metadata_hash") is True for r in part),
                         restored_bytes=sum(r.get("repair_equals_original") is True for r in part),
                         levels=dict(Counter(r.get("level") for r in part if r["status"] == "success")))
    return table


def ablation_table(rows_by_variant, baseline):
    """Each variant against the baseline on the same units: rate, gained, lost, calls, cost (3.9 item 4)."""
    reference = {r["unit_id"]: r["status"] == "success" for r in rows_by_variant[baseline]}
    table = {}
    for name, rows in rows_by_variant.items():
        ok = {r["unit_id"]: r["status"] == "success" for r in rows}
        shared = sorted(set(ok) & set(reference))
        success = sum(ok.values())
        cost = round(sum(r["cost_usd"] for r in rows), 6)
        table[name] = dict(units=len(rows), success=success, rate=_rate(success, len(rows)),
                           gained=sum(ok[u] and not reference[u] for u in shared),
                           lost=sum(reference[u] and not ok[u] for u in shared),
                           llm_calls=sum(r["llm_calls"] for r in rows), cached_calls=sum(r["cached_calls"] for r in rows),
                           tokens=sum(r["tokens"] for r in rows), cost_usd=cost,
                           cost_per_success=round(cost / success, 6) if success else None,
                           stopped=dict(Counter(str(r["stopped"]) for r in rows if r["stopped"])))
    return table


def evaluation_tables(rows_by_variant, benchmark_by_variant, baseline):
    """Every 3.9 table for every variant."""
    real = {v: [r for r in rows if not r["corpus"].startswith("benchmark:")] for v, rows in rows_by_variant.items()}
    return dict(
        contribution_by_corpus={v: contribution_table(rows, lambda r: [r["corpus"]]) for v, rows in rows_by_variant.items()},
        contribution_by_category={v: contribution_table(rows, lambda r: r["categories"] or ["(none)"])
                                  for v, rows in real.items()},
        corpora={v: corpus_table(rows) for v, rows in rows_by_variant.items()},
        benchmark={v: benchmark_table(rows) for v, rows in benchmark_by_variant.items()},
        ablation=ablation_table(rows_by_variant, baseline) if baseline in rows_by_variant else None)


def _sha_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _ordered(items, seed, limit, key):
    """Deterministic sample: order by SHA-256(seed:key), keep the first `limit` (all if None)."""
    ranked = sorted(items, key=lambda item: hashlib.sha256(("%s:%s" % (seed, key(item))).encode()).hexdigest())
    return ranked if limit is None else ranked[:limit]


def _commit(root):
    """(commit, dirty): the checkout's HEAD and whether the module has uncommitted changes."""
    try:
        head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
        status = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "."], capture_output=True,
                                text=True, check=True).stdout
        return head, bool(status.strip())
    except (OSError, subprocess.CalledProcessError):
        return None, None


def run_evaluation(plan_path, output):
    """Run every variant of an evaluation plan and write report.json and report.md (CP10).

    The plan (JSON; docs/AGENT_INTERFACE.md section 6):
      seed: sampling seed; variants: {name: agent configuration path, or null for rules only};
      baseline: variant the ablation table compares with;
      real: [{name, targets, limit}] unit lists in the CP6 target format (unit_id, corpus,
            primary, path, sha, project_root);
      benchmark (optional): {bases, corpus_root, recorded_prefix, operators, per_operator}
            single-file CP4 bases damaged by CP4 operators.
    Every variant runs on the same units. Input files are checked unchanged after each unit.
    Raises ValueError for a malformed plan and stops (RuntimeError) if an input changed.
    """
    plan_path, out = Path(plan_path), Path(output)
    plan = json.loads(plan_path.read_text(encoding="utf8"))
    unknown = set(plan) - {"seed", "variants", "baseline", "real", "benchmark"}
    if unknown or not plan.get("variants") or plan.get("baseline") not in plan["variants"]:
        raise ValueError("Evaluation plan needs variants and a baseline among them; unknown keys: %s" % sorted(unknown))
    out.mkdir(parents=True, exist_ok=False)
    compilers, _, _ = load_trusted_compilers()
    seed = plan.get("seed", 20261129)
    units = []
    for spec in plan.get("real", ()):
        targets = json.loads(Path(spec["targets"]).read_text(encoding="utf8"))
        units += [dict(t, set=spec["name"]) for t in _ordered(targets, seed, spec.get("limit"), lambda t: t["unit_id"])]
    samples = []
    if plan.get("benchmark"):
        spec = plan["benchmark"]
        opener = gzip.open if str(spec["bases"]).endswith(".gz") else open
        with opener(spec["bases"], "rt", encoding="utf8") as fp:
            bases = [json.loads(line) for line in fp]
        counts, seen = Counter(), set()
        for base in _ordered(bases, seed, None, lambda b: b.get("unit_id") or b["entry_sha256"]):
            if all(counts[op] >= spec["per_operator"] for op in spec["operators"]):
                break
            if base.get("input_count") != 1 or spec["recorded_prefix"] not in base["entry"]:
                continue
            entry = Path(spec["corpus_root"]) / base["entry"].split(spec["recorded_prefix"], 1)[1]
            if not entry.is_file():
                continue
            raw = entry.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if digest in seen:  # each distinct content once (frequency by distinct sources)
                continue
            seen.add(digest)
            sites = mutation_sites(dict(base, project_root=None), {"": raw}, {"": SourceLayout(raw)}, [])
            wanted = [op for op in spec["operators"] if op in sites and counts[op] < spec["per_operator"]]
            if not wanted:
                continue
            record, truth = single_file_run(raw, out / "truth" / digest[:16], compilers)
            if truth is None:
                continue
            for op in wanted:
                samples.append(dict(base=base, raw=raw, truth=truth, operator=op, site=sites[op], digest=digest))
                counts[op] += 1
    rows_by_variant, bench_by_variant, configs = {}, {}, {}
    for name, config in plan["variants"].items():
        rows, bench = [], []
        configs[name] = None if config is None else dict(path=str(config), sha256=_sha_file(config))
        agent = None if config is None else agents_from_config(config)
        for unit in units:
            directory = out / name / unit["unit_id"]
            entry = Path(unit["path"])
            group = unit.get("project_root") or str(entry)
            store = ArtifactStore(directory)
            if unit.get("project_root"):
                index = ProjectIndex(Path(unit["project_root"]))
                project = resolve_project(index.root, entry.resolve(), (), index)
                record = repair_unit(CompilationUnit(unit["unit_id"], project.files), compilers, store, io.StringIO(),
                                     project=project, project_index=index, agent=agent, group=group)
            else:
                raw = entry.read_bytes()
                record = repair_unit(CompilationUnit(unit["unit_id"], (SourceFile(str(entry), hashlib.sha256(raw).hexdigest(),
                                                                                  raw),)),
                                     compilers, store, io.StringIO(), agent=agent, group=group)
            if unit.get("sha") and _sha_file(entry) != unit["sha"]:
                raise RuntimeError("Input changed during evaluation: " + str(entry))
            prefix = store.path / "units" / unit["unit_id"]
            calls = json.loads((prefix / "llm_calls.json").read_text()) if (prefix / "llm_calls.json").exists() else None
            rows.append(evaluation_row(unit["unit_id"], unit.get("corpus", unit["set"]), unit.get("primary") or (),
                                       json.loads((prefix / "result.json").read_text()), calls))
        for index, sample in enumerate(samples):
            sample_id = "%s_%s" % (sample["digest"][:16], sample["operator"])
            row, record = damage_repair_sample(sample["raw"], sample["truth"], sample["operator"], sample["site"],
                                               sample["base"], compilers, out / name / "benchmark" / sample_id,
                                               agent, group="benchmark:" + sample["digest"])
            prefix = out / name / "benchmark" / sample_id / "run" / "units" / "u"
            calls = json.loads((prefix / "llm_calls.json").read_text()) if (prefix / "llm_calls.json").exists() else None
            bench.append(dict(row, sample=sample_id))
            rows.append(evaluation_row(sample_id, "benchmark:" + sample["operator"], [sample["operator"]],
                                       json.loads((prefix / "result.json").read_text()), calls))
        rows_by_variant[name], bench_by_variant[name] = rows, bench
        with (out / name / "rows.jsonl").open("w", encoding="utf8") as fp:
            fp.writelines(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    commit, dirty = _commit(Path(__file__).resolve().parents[1])
    report = dict(schema="compile-repair-evaluation-v1", plan=dict(path=str(plan_path), sha256=_sha_file(plan_path)),
                  code_commit=commit, code_dirty=dirty, seed=seed, configs=configs,
                  units=[u["unit_id"] for u in units],
                  units_sha256=hashlib.sha256(json.dumps([[u["unit_id"], u.get("sha")] for u in units]).encode()).hexdigest(),
                  benchmark_samples=[dict(sample="%s_%s" % (s["digest"][:16], s["operator"]), base=s["base"].get("unit_id"),
                                          entry_sha256=s["digest"]) for s in samples],
                  baseline=plan["baseline"], tables=evaluation_tables(rows_by_variant, bench_by_variant, plan["baseline"]),
                  not_reported=["downstream detection by change level (after D13)"])
    (out / "report.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf8")
    (out / "report.md").write_text(render_report(report), encoding="utf8")
    return report


def render_report(report):
    """A short Markdown view of report.json (the JSON is the record)."""
    tables = report["tables"]
    lines = ["# CompileRepair evaluation", "",
             "Plan %s (sha256 %s), code %s%s, seed %s, %d units, %d benchmark samples." % (
                 report["plan"]["path"], report["plan"]["sha256"][:12], report["code_commit"],
                 " (with uncommitted changes)" if report.get("code_dirty") else "", report["seed"],
                 len(report["units"]), len(report["benchmark_samples"])), ""]
    if tables["ablation"]:
        lines += ["## Variants (baseline %s)" % report["baseline"], "",
                  "| variant | units | success | rate | gained | lost | LLM calls | cost USD |", "|---|---|---|---|---|---|---|---|"]
        for name, c in tables["ablation"].items():
            lines.append("| %s | %d | %d | %s | %d | %d | %d | %.4f |" % (name, c["units"], c["success"], c["rate"],
                                                                     c["gained"], c["lost"], c["llm_calls"], c["cost_usd"]))
        lines.append("")
    for name, table in tables["contribution_by_corpus"].items():
        lines += ["## Contribution by corpus: %s" % name, "", "| corpus | units | success | environment | deterministic | stage 1 | stage 2 |",
                  "|---|---|---|---|---|---|---|"]
        for corpus, c in table.items():
            lines.append("| %s | %d | %d | %d | %d | %d | %d |" % (corpus, c["units"], c["success"], c["environment"],
                                                               c["deterministic"], c["stage1"], c["stage2"]))
        lines.append("")
    for name, table in tables["benchmark"].items():
        if table:
            lines += ["## Damage-repair benchmark: %s" % name, "", "| operator | samples | repaired | exact | graph equal |",
                      "|---|---|---|---|---|"]
            for op, c in table.items():
                lines.append("| %s | %d | %d | %d | %d |" % (op, c["samples"], c["success"], c["exact"], c["graph_equal"]))
            lines.append("")
    return "\n".join(lines) + "\n"
