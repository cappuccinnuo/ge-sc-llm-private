"""Compact comparison table for complete results from one command."""
import csv
import os
import tempfile
from pathlib import Path


def table(path, reports):
    columns = ("dataset", "protocol", "global_sha256", "split_sha256", "profile", "seed", "category",
               "task", "unit", "primary", "files", "analyzed", "coverage", "units", "fallback_files",
               "precision", "recall", "f1", "clean_f1", "macro_f1", "success_only_f1", "path", "node_rule",
               "contract_gradient", "subset", "aggregation")
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", newline="", encoding="utf8",
                                     delete=False) as stream:
        tmp = Path(stream.name)
        try:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            for report in reports:
                spec = report["spec"]
                setup = {k: spec[k] for k in ("dataset", "protocol", "global_sha256", "split_sha256",
                                              "seed", "category", "task")}
                for unit, rec in sorted(report["scores"].items()):
                    writer.writerow(dict(**setup, profile=spec["config"]["profile"], unit=unit,
                                         primary=unit == spec["primary"], files=rec["files"],
                                         analyzed=rec["analyzed"], coverage=rec["coverage"],
                                         units=rec["units"], fallback_files=rec.get("fallback_files", 0),
                                         **rec["metrics"], success_only_f1=(rec["success_only"] or {}).get("f1"),
                                         path=report["path"], node_rule=spec["node_rule"],
                                         contract_gradient=spec["config"]["contract_gradient"],
                                         subset="all", aggregation=rec["aggregation"]))
                    # Subset rows are never the primary result and pool their counts.
                    for key, part in rec.get("subsets", {}).items():
                        writer.writerow(dict(**setup, profile=spec["config"]["profile"], unit=unit,
                                             primary=False, files=part["files"], analyzed=part["analyzed"],
                                             coverage=part["analyzed"] / part["files"], units=part["units"],
                                             **part["metrics"], path=report["path"], node_rule=spec["node_rule"],
                                             contract_gradient=spec["config"]["contract_gradient"],
                                             subset=key, aggregation=part["aggregation"]))
            stream.flush()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
