"""Group verified source copies and score file or localization decisions."""
from collections import defaultdict
from dataclasses import dataclass

from baselines.evaluation.scoring import Prediction, evaluate
from baselines.traditional.slither.mando import unit_masks
from . import cfg


@dataclass(frozen=True)
class Located(Prediction):
    spans: tuple = ()


def prepare(bench, view, supported):
    """Verify every selected copy before sharing an observation by source hash."""
    units = {}
    for cat in sorted(supported):
        for name, source in bench.data.sources[cat].items():
            material = view.resolve(cat, source)
            raw = material.read()
            version = cfg.version_for(bench.name, source, raw)
            _, groups = units.setdefault(source.sha256, (material, defaultdict(list)))
            groups[version, material.imports].append((cat, name))
    return units


def score(bench, tasks, supported, mode, decisions, cfg_failures):
    # A CFG failure affects localization only. The contract decision uses the detector alone.
    masks = None if mode == "strict" else unit_masks
    result = {"dataset": bench.name, "global_sha256": bench.global_sha256, "tasks": {},
              "mode": mode, "category_matching": mode != "mando",
              "contract_policy": "any_retained_finding" if mode == "mando" else "any_matching_finding",
              "evaluation_units": {"contract": "file", "line": "cfg_node" if masks else "source_line"}}
    result["aggregation"] = {"metrics": "equal_fold_mean"}
    if masks:
        result["aggregation"]["pooled_metrics"] = "pooled_counts"
    for task in tasks:
        rows = decisions if task == "contract" else {**decisions, **cfg_failures}
        scored = evaluate(bench, rows, supported, (task,), unit_masks=masks)
        result["tasks"][task] = scored["tasks"][task]
    return result
