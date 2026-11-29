"""Training with the paper's protocol, through upstream's own code, and the reports.

Line level (node classification) runs upstream experiments/node_classification.py as
released (HGT with node-type features on the cfg_cg graph, Adam 0.0002 -> 0.005, a 70/30
split by contract file, 20 repeats) for the paper's 100 epochs. Contract level (graph
classification): the released experiments/graph_classification.py is configured for
bytecode and its source-code graphs and labels were never released, so its loop is
re-stated here for the source-code sets with upstream's own nodetype(); its train() is
replaced by the same loop with the paper's contract-level learning rate (0.0005 -> 0.01,
as in upstream graph_classifier.py). See README.md, "Paper versus released code".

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


def train_node_level(categories, epochs=config.PROTOCOL["node"]["epochs"], repeat=config.REPEAT, seed=1,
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


def train_contract_level(categories, epochs=config.PROTOCOL["contract"]["epochs"], repeat=config.REPEAT, seed=1,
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
            mod.train = _contract_train(mod, **{k: v for k, v in config.PROTOCOL["contract"].items()
                                               if k != "epochs"})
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


def _contract_train(mod, lr, max_lr):
    """upstream experiments/graph_classification.train() with the paper's learning rate."""
    import torch

    def train(model, train_loader, labels, device):
        total_steps = mod.EPOCHS
        loss_fcn = torch.nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        scheduler = torch.optim.lr_scheduler.OneCycleLR(optimizer, max_lr=max_lr,
                                                        total_steps=total_steps)
        for _ in range(total_steps):
            optimizer.zero_grad()
            logits, _ = model(train_loader)
            logits = logits.to(device)
            train_loss = loss_fcn(logits, labels)
            train_loss.backward()
            optimizer.step()
            scheduler.step()
        return model
    return train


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
                "paper_buggy_f1": config.PAPER_BUGGY_F1["node" if level == "line" else "contract"][category],
            })
    return rows
