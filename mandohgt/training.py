"""Faithful training: upstream's inspection scripts, run unmodified, and their reports.

Line level (node classification) runs upstream experiments/node_classification.py as
released: HGT with node-type features on the cfg_cg graph, 50 epochs, 20 repeats, a
70/30 split by contract file. Contract level (graph classification): the released
experiments/graph_classification.py is configured for bytecode and its source-code
graphs and labels were never released, so its loop is re-stated here for the
source-code sets with upstream's own nodetype() and train() (README.md, "Contract level").

Each run appends one entry to upstream's test_report.json; a category that already has
`repeat` entries is skipped, so an interrupted run resumes where it stopped (the
resumed repeats draw from a freshly seeded RNG, so they differ from an uninterrupted run).
"""
import importlib
import json
import statistics
import sys
from pathlib import Path

from mandohgt import config, graphs

NODE_REPORT = Path("experiments/logs/node_classification/han/cfg_cg/nodetype/{category}/buggy_curated/test_report.json")
CONTRACT_REPORT = Path("experiments/logs/graph_classification/byte_code/source_code/source/hgt/cfg_cg/nodetype/{category}/test_report.json")


def _import_upstream(module, argv):
    """Import an upstream script module (it parses sys.argv at import time)."""
    saved = sys.argv
    sys.argv = [module] + argv
    try:
        sys.modules.pop(module, None)
        return importlib.import_module(module)
    finally:
        sys.argv = saved


def _done(run, template, category):
    path = run / str(template).format(category=category)
    return len(json.loads(path.read_text())) if path.exists() else 0


def _device(name):
    import torch
    if name == "auto":
        return "cuda:0" if torch.cuda.is_available() else "cpu"
    return name


def train_node_level(categories, epochs=config.EPOCHS, repeat=config.REPEAT, seed=1,
                     device="auto", work=None, log=print):
    run = graphs.run_dir(work)
    with graphs._upstream_cwd(run):
        device = _device(device)
        for category in categories:
            remaining = repeat - _done(run, NODE_REPORT, category)
            if remaining <= 0:
                log(f"{category} line level: {repeat} runs present, skipped")
                continue
            mod = _import_upstream("experiments.node_classification",
                                   ["--epochs", str(epochs), "--repeat", str(remaining),
                                    "--seed", str(seed)])
            mod.bug_list = [category]
            log(f"{category} line level: {remaining} runs on {device}")
            mod.main(device)


def train_contract_level(categories, epochs=config.EPOCHS, repeat=config.REPEAT, seed=1,
                         device="auto", work=None, log=print):
    run = graphs.run_dir(work)
    with graphs._upstream_cwd(run):
        import torch
        from sklearn.model_selection import train_test_split
        device = _device(device)
        for category in categories:
            remaining = repeat - _done(run, CONTRACT_REPORT, category)
            if remaining <= 0:
                log(f"{category} contract level: {repeat} runs present, skipped")
                continue
            mod = _import_upstream("experiments.graph_classification",
                                   ["--epochs", str(epochs), "--repeat", str(remaining),
                                    "--seed", str(seed), "--model", "hgt", "--bytecode", "source"])
            mod.DATASET = "source_code"
            subset = graphs.SOURCE_CODE / category / config.contract_level_set(category)
            compressed_graph = str(subset / "cfg_cg_compressed_graphs.gpickle")
            annotations = json.loads((subset / "graph_labels.json").read_text())
            # contracts that did not compile have no nodes and cannot be classified
            failed = set(json.loads((subset / "manifest.json").read_text())["not_compiled"])
            annotations = [a for a in annotations if a["contract_name"] not in failed]
            files = [a["contract_name"] for a in annotations]
            log(f"{category} contract level: {remaining} runs on {device}, {len(files)} contracts")
            for _ in range(remaining):
                targets = torch.tensor([a["targets"] for a in annotations], device=device)
                x_train, x_val, y_train, y_val = train_test_split(files, targets,
                                                                  train_size=mod.TRAIN_RATE)
                mod.nodetype(compressed_graph, (tuple(x_train), tuple(x_val), y_train, y_val),
                             None, category, device)


def report(categories, work=None):
    """Mean over all runs, and upstream's own statistic (mean of the best half of runs)."""
    run = graphs.run_dir(work)
    rows = []
    for level, template in (("line", NODE_REPORT), ("contract", CONTRACT_REPORT)):
        for category in categories:
            path = run / str(template).format(category=category)
            if not path.exists():
                continue
            results = json.loads(path.read_text())
            buggy = [r["1"]["f1-score"] * 100 for r in results]
            macro = [r["macro avg"]["f1-score"] * 100 for r in results]
            top = max(1, len(results) // 2)
            rows.append({
                "level": level, "category": category, "runs": len(results),
                "buggy_f1_mean": statistics.mean(buggy),
                "buggy_f1_sd": statistics.stdev(buggy) if len(buggy) > 1 else 0.0,
                "macro_f1_mean": statistics.mean(macro),
                "buggy_f1_upstream": statistics.mean(sorted(buggy, reverse=True)[:top]),
                "macro_f1_upstream": statistics.mean(sorted(macro, reverse=True)[:top]),
            })
    return rows
