"""Group verified source copies and score file or localization decisions."""
from collections import defaultdict
from dataclasses import dataclass

from baselines.evaluation.scoring import FAILURE_POLICY, Prediction, evaluate
from .coordinates import unit_masks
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
              "mode": mode, "category_matching": mode != "mando", "failure_policy": FAILURE_POLICY,
              "contract_policy": "any_retained_finding" if mode == "mando" else "any_matching_finding",
              "evaluation_units": {"contract": "file", "line": "cfg_node" if masks else "source_line"}}
    result["aggregation"] = {"metrics": "equal_fold_mean"}
    if masks:
        result["aggregation"]["pooled_metrics"] = "pooled_counts"
    for task in tasks:
        rows = decisions
        if masks and task == "line" and cfg_failures:
            # A failed analyzer keeps its own reason even if the CFG worker also failed.
            rows = dict(decisions)
            for key, failure in cfg_failures.items():
                if rows.get(key) is not None and rows[key].status == "ok":
                    rows[key] = failure
        scored = evaluate(bench, rows, supported, (task,), unit_masks=masks)
        result["tasks"][task] = scored["tasks"][task]
        for cell in result["tasks"][task].values():
            cell["unit"] = ("cfg_node_with_line_fallback" if cell.get("fallback_files")
                            else result["evaluation_units"][task])
    return result


def print_scores(report):
    """Report coverage separately from the score on every eligible input."""
    def f1(scores):
        return f"{scores['f1']:.4f}" if scores else "N/A"

    print(f"SCORING mode={report['mode']} failure_policy={report['failure_policy']}")
    for task, table in report["tasks"].items():
        for cat, row in table.items():
            metrics = row["metrics"]
            extra = ""
            if metrics and "pooled_metrics" in row:
                pooled = row["pooled_metrics"]
                extra = (f" Macro-F1={metrics['macro_f1']:.4f} pooled-F1={f1(pooled)}"
                         f" pooled-Macro-F1={pooled['macro_f1']:.4f}")
            if metrics and "untyped_control" in report:
                other = report["untyped_control"]["tasks"][task][cat]["metrics"]
                extra += f" control-F1={f1(other)} delta-pp={100*(metrics['f1']-other['f1']):+.2f}"
            if row.get("fallback_files"):
                extra += f" fallback_files={row['fallback_files']} fallback_fn={row['fallback_fn']}"
            print(f"{report['mode']} {task:8} {cat:26} {row['status']:11} F1={f1(metrics)}"
                  f" success-F1={f1(row['success_only'])} files={row['analyzed']}/{row['files']}{extra}")
