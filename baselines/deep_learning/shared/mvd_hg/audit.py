"""Read-only audit of frozen split documents and original annotation coordinates.

This check needs metadata only. Source byte verification and node geometry
checks are separate tasks. In particular, A's endpoint graph is not used here.
"""
import json

from baselines.common.datasets import ROOT
from baselines.common.inputs import DEFAULT_PROTOCOL, FOLDS, digest, read_snapshot


def _load(path):
    return json.loads((ROOT / path).read_bytes())


def _check_lines(lines, edits, limit, key):
    """Round-trip the physical line numbers through zero-based model slots."""
    if any(type(n) is not int or n < 1 or (limit is not None and n > limit) for n in lines):
        raise ValueError(f"{key}: invalid one-based annotation")
    slots = tuple(n - 1 for n in lines)
    if tuple(sorted(set(slots))) != slots or tuple(i + 1 for i in slots) != lines:
        raise ValueError(f"{key}: inconsistent line slots")
    if any(type(n) is not int or n < 1 for n in edits) or set(edits).intersection(lines):
        raise ValueError(f"{key}: invalid edit or edit on annotated line")


def _check_a(cat, source, target, lines, check, differences):
    name = source.name
    if (check["local_sha256"] != source.sha256 or check["contract_target"] != target
            or check["annotation_lines"] != len(lines)
            or check["mapping_basis"] != "canonical_source_original_1based"
            or check["local_original_lines"] != check["canonical_original_lines"]
            or check.get("hgt_snapshot_used_as_ground_truth")):
        raise ValueError(f"A/{cat}/{name}: inconsistent annotation metadata")
    edits = []
    for item in check["changed_original_line_ranges"]:
        if item["local_original_lines"] != item["canonical_original_lines"]:
            raise ValueError(f"A/{cat}/{name}: line numbers changed")
        edits.extend(item["local_original_lines"])
    _check_lines(lines, edits, check["local_original_lines"], (cat, name))
    for item in check.get("hgt_snapshot_line_differences", []):
        if tuple(item["canonical_lines"]) != lines:
            raise ValueError(f"A/{cat}/{name}: canonical annotation changed")
        differences.append(dict(category=cat, file=name, kept_lines=list(lines),
                                hgt_snapshot_lines=item["hgt_lines"]))


def _check_b2r(cat, source, lines, entry):
    if (entry["sha256"] != source.sha256 or entry["compiler"] != source.compiler
            or (lines and tuple(sorted(set(entry["labels"][cat]))) != lines)):
        raise ValueError(f"B2R/{cat}/{source.name}: compiled metadata mismatch")
    edits = []
    for item in entry["edits"]:
        # A package rename has no location. Do not infer a synthetic line 0.
        if item["kind"] == "rename" and item["line"] is None:
            continue
        edits.append(item["line"])
    _check_lines(lines, edits, None, (cat, source.name))


def audit(bench):
    """Check all seven categories and both tasks in a single Benchmark."""
    ds = bench.name
    if ds not in ("A", "B2R") or bench.protocol != DEFAULT_PROTOCOL:
        raise ValueError("expected frozen A or B2R file_kfold5 splits")
    verified = bench.verify()
    snapshot = read_snapshot(ds)
    if len(snapshot) != 14 or set(snapshot) != set(bench.tasks):
        raise ValueError(f"{ds}: incomplete evaluation grid")
    rows, differences, origins = {}, [], set()
    result = dict(dataset=ds, global_sha256=bench.global_sha256, verification=verified,
                  split_documents=len(snapshot), categories=rows, snapshot_differences=differences)
    if ds == "B2R":
        overlay = _load("hcg/datasets/dataset_b2r_compiled.json")["files"]
        ref = _load("semgraph/reference/b2r-line-strict.json")
        if (ref["global_sha256"] != bench.global_sha256
                or set(ref["categories"]) != set(bench.data.sources)):
            raise ValueError("B2R: strict source reference uses a different assignment")
    for cat, sources in sorted(bench.data.sources.items()):
        docs = {task: bench.split(cat, task) for task in ("contract", "line")}
        hashes = {task: digest(doc) for task, doc in docs.items()}
        for task, doc in docs.items():
            if hashes[task] != snapshot[cat, task]["split_sha256"] or len(doc["repeats"]) != FOLDS:
                raise ValueError(f"{ds}/{cat}/{task}: split changed")
        eligible = set(docs["line"]["files"])
        for k in range(FOLDS):
            contract = docs["contract"]["repeats"][k]
            line = docs["line"]["repeats"][k]
            if any(set(line[r]) != eligible.intersection(contract[r]) for r in ("test", "train")):
                raise ValueError(f"{ds}/{cat}: tasks assign different folds")
        if ds == "A":
            checks = _load(f"baselines/datasets/A/metadata/{cat}/manifest.json")["source_checks"]
        total = 0
        for name, source in sources.items():
            label = bench.data.labels[cat, name]
            lines = label.lines or ()
            if (name in eligible) != bool(lines) or (lines and not label.target):
                raise ValueError(f"{ds}/{cat}/{name}: inconsistent line eligibility")
            if ds == "A":
                _check_a(cat, source, label.target, lines, checks[name], differences)
            else:
                _check_b2r(cat, source, lines, overlay[source.origin])
            if lines:
                origins.add(source.origin)
                total += len(lines)
        rows[cat] = dict(contract_pairs=len(sources), line_pairs=len(eligible),
                         annotated_file_lines=total, split_sha256=hashes)
        if ds == "B2R":
            entry = ref["categories"][cat]
            if (len(eligible) != entry["files"] or total != entry["annotated_file_lines"]
                    or not set(entry["files_without_direct_statement"]).issubset(eligible)):
                raise ValueError(f"B2R/{cat}: annotation counts differ from strict reference")
    for key in ("contract_pairs", "line_pairs", "annotated_file_lines"):
        result[key] = sum(row[key] for row in rows.values())
    if ds == "B2R":
        if len(origins) != ref["strict_origins"]:
            raise ValueError("B2R: strict reference origin count changed")
        # These are historical statement-only diagnostics, not a new node audit.
        refs = ref["categories"].values()
        result["strict_reference"] = dict(
            parser_revision=ref["parser_revision"], strict_origins=len(origins),
            direct_file_lines=sum(r["direct_file_lines"] for r in refs),
            files_without_direct_statement=sum(len(r["files_without_direct_statement"]) for r in refs))
    return result
