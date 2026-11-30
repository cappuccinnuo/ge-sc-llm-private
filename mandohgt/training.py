"""Training with the paper's protocol, through upstream's own code, and the reports.

Line level (node classification) runs upstream experiments/node_classification.py as
released (HGT with node-type features on the cfg_cg graph, Adam 0.0002 -> 0.005, a 70/30
split by contract file) for the paper's 100 epochs. Contract level (graph
classification): the released experiments/graph_classification.py is configured for
bytecode and its source-code graphs and labels were never released, so its loop is
re-stated here for the source-code sets with upstream's own nodetype(); its train() is
replaced by the same loop with the paper's contract-level learning rate (Adam 0.0005,
one-cycle to 0.01, as in upstream graph_classifier.py; effective 0.0004 -> 0.01 -> 4e-8,
config.effective_schedule). `pooling` selects upstream's released contract model or the
variant whose pooling keeps the gradient (models.py). See README.md, "Paper versus
released code".

Every configuration trains in its own directory, <work>/runs/<run id>/, whose id is
derived from everything that changes a result (level, labels, epochs, learning rates,
seed and the fixed protocol constants). Upstream appends one entry per run to
test_report.json in that directory only, so runs of another configuration (a smoke
run, 50 epochs, another learning rate or label policy) are never counted. run.json
records the configuration and, per category, the content digest of the graph trained on
(graphs.content_digest: nodes, labels and edges, independent of node numbering);
training refuses to continue a category whose graph content has changed since.
"""
import hashlib
import importlib
import json
import statistics
import sys
from pathlib import Path

from mandohgt import config, graphs, models

REPORTS = {
    "node": Path("experiments/logs/node_classification/han/cfg_cg/nodetype/{category}/buggy_curated/test_report.json"),
    "contract": Path("experiments/logs/graph_classification/byte_code/source_code/source/hgt/cfg_cg/nodetype/{category}/test_report.json"),
}
# Fixed parts of the protocol; changing any of them changes every run id.
PROTOCOL_CONSTANTS = {"upstream_commit": config.UPSTREAM_COMMIT, "graph": "cfg_cg",
                      "node_feature": "nodetype", "train_rate": 0.7,
                      "node_set": "buggy_curated", "contract_set": "clean_<n>_buggy_curated_0"}


# --------------------------------------------------------------------------- run identity

def run_config(level, labels=config.DEFAULT_LABELS, epochs=None, seed=1,
               pooling=config.DEFAULT_POOLING, dataset=config.DEFAULT_DATASET):
    """Everything that changes a result. `pooling` applies to the contract level only;
    it is recorded only when it is not upstream's, so the ids of runs made before the
    option existed (upstream's pooling) stay valid."""
    protocol = config.PROTOCOL[level]
    if labels not in config.LABEL_POLICIES:
        raise ValueError(f"unknown label policy {labels!r}")
    if pooling not in config.CONTRACT_POOLINGS:
        raise ValueError(f"unknown pooling {pooling!r}")
    cfg = {"level": level, "labels": labels, "epochs": epochs or protocol["epochs"],
           "lr": protocol["lr"], "max_lr": protocol["max_lr"], "seed": seed,
           **PROTOCOL_CONSTANTS}
    if level == "contract" and pooling != config.DEFAULT_POOLING:
        cfg["pooling"] = pooling
    if dataset != config.DEFAULT_DATASET:     # recorded only for B: A's run ids stay valid
        cfg["dataset"] = dataset
    return cfg


def run_id(cfg):
    digest = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:8]
    pooling = f"-{cfg['pooling']}" if "pooling" in cfg else ""
    dataset = "B-" if cfg.get("dataset") == "B" else ""
    return (f"{dataset}{cfg['level']}-{cfg['labels']}{pooling}-e{cfg['epochs']}-lr{cfg['lr']}-{cfg['max_lr']}"
            f"-s{cfg['seed']}-{digest}")


def run_root(cfg, work=None):
    return Path(work or config.WORK) / "runs" / run_id(cfg)


def _read_record(root):
    path = root / "run.json"
    return json.loads(path.read_text()) if path.exists() else None


def _write_record(root, record):
    tmp = root / "run.json.tmp"
    tmp.write_text(json.dumps(record, indent=2))
    tmp.replace(root / "run.json")


def prepare_run(cfg, work=None):
    """Create the run directory; its experiments/ge-sc-data points at the label policy's graphs."""
    root = run_root(cfg, work)
    (root / "experiments").mkdir(parents=True, exist_ok=True)
    graphs._relink(root / "experiments" / "ge-sc-data",
                   graphs.graph_root(cfg["labels"], work, cfg.get("dataset", config.DEFAULT_DATASET))
                   / "experiments" / "ge-sc-data")
    record = _read_record(root)
    if record is None:
        _write_record(root, {"id": run_id(cfg), "config": cfg, "graphs": {}})
    elif record["config"] != cfg:               # cannot happen unless run.json was edited
        raise RuntimeError(f"{root}/run.json does not match this configuration")
    return root


def _graph_path(root, cfg, category):
    subset = (config.node_level_set if cfg["level"] == "node" else
              config.contract_level_set)(category, cfg.get("dataset", config.DEFAULT_DATASET))
    return root / graphs.SOURCE_CODE / category / subset / "cfg_cg_compressed_graphs.gpickle"


def bind_graph(root, cfg, category):
    """Record the graph a category trains on; refuse if its content differs from earlier runs."""
    path = _graph_path(root, cfg, category)
    manifest = path.parent / "manifest.json"
    if not path.exists() or not manifest.exists():
        raise RuntimeError(f"no graph for {category} ({cfg['labels']} labels): run "
                           f"`python -m mandohgt build --labels {cfg['labels']}` first")
    digest = json.loads(manifest.read_text())["graphs"]["cfg_cg"]["content_sha256"]
    record = _read_record(root)
    known = record["graphs"].get(category)
    if known is None or (known != digest and completed(root, cfg, category) == 0):
        record["graphs"][category] = digest
        _write_record(root, record)
    elif known != digest:
        raise RuntimeError(
            f"{category}: the graph content changed since this run's earlier repeats were trained "
            f"({known[:12]} -> {digest[:12]}); delete {root / str(REPORTS[cfg['level']]).format(category=category)} "
            "and its entry in run.json to start this category again")
    return path


def completed(root, cfg, category):
    path = root / str(REPORTS[cfg["level"]]).format(category=category)
    return len(json.loads(path.read_text())) if path.exists() else 0


# --------------------------------------------------------------------------- training

def _import_upstream(module, argv):
    """Import an upstream script module (it parses sys.argv at import time)."""
    saved = sys.argv
    sys.argv = [module] + argv
    try:
        sys.modules.pop(module, None)
        return importlib.import_module(module)
    finally:
        sys.argv = saved


def _device(name):
    import torch
    if name == "auto":
        return "cuda:0" if torch.cuda.is_available() else "cpu"
    return name


def train(level, categories, labels=config.DEFAULT_LABELS, epochs=None, repeat=config.REPEAT,
          seed=1, device="auto", work=None, log=print, pooling=config.DEFAULT_POOLING,
          dataset=config.DEFAULT_DATASET):
    """Train `repeat` runs per category for one configuration; resumes an interrupted run."""
    cfg = run_config(level, labels, epochs, seed, pooling, dataset)
    legacy = Path(work or config.WORK) / "run"
    if legacy.exists():
        log(f"note: {legacy} is from an earlier mandohgt layout; its graphs and results are "
            "not used (rebuild with `build`; the directory can be deleted)")
    root = prepare_run(cfg, work)
    log(f"run {run_id(cfg)}")
    if dataset == "B":       # imported now: inside the run directory the repository is not on sys.path
        import mandohgt.dataset_b  # noqa: F401
    with graphs._upstream_cwd(root):
        device = _device(device)
        for category in categories:
            bind_graph(root, cfg, category)
            remaining = repeat - completed(root, cfg, category)
            if remaining <= 0:
                log(f"{category}: {repeat} runs present, skipped")
                continue
            log(f"{category}: {remaining} runs on {device}")
            (_train_node if level == "node" else _train_contract)(cfg, category, remaining, device)
    return root


def _train_node(cfg, category, runs, device):
    mod = _import_upstream("experiments.node_classification",
                           ["--epochs", str(cfg["epochs"]), "--repeat", str(runs),
                            "--seed", str(cfg["seed"])])
    mod.bug_list = [category]
    mod.main(device)


def _train_contract(cfg, category, runs, device):
    import torch
    from sklearn.model_selection import train_test_split
    mod = _import_upstream("experiments.graph_classification",
                           ["--epochs", str(cfg["epochs"]), "--repeat", str(runs),
                            "--seed", str(cfg["seed"]), "--model", "hgt", "--bytecode", "source"])
    mod.DATASET = "source_code"
    mod.GraphClassifier = models.graph_classifier(cfg.get("pooling", config.DEFAULT_POOLING))
    mod.train = _contract_train(mod, cfg["lr"], cfg["max_lr"])
    subset = graphs.SOURCE_CODE / category / config.contract_level_set(
        category, cfg.get("dataset", config.DEFAULT_DATASET))
    compressed_graph = str(subset / "cfg_cg_compressed_graphs.gpickle")
    annotations = json.loads((subset / "graph_labels.json").read_text())
    # contracts that did not compile have no nodes and cannot be classified
    failed = set(json.loads((subset / "manifest.json").read_text())["not_compiled"])
    annotations = [a for a in annotations if a["contract_name"] not in failed]
    files = [a["contract_name"] for a in annotations]
    for _ in range(runs):
        targets = torch.tensor([a["targets"] for a in annotations], device=device)
        x_train, x_val, y_train, y_val = train_test_split(files, targets, train_size=mod.TRAIN_RATE)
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


# --------------------------------------------------------------------------- reports

def report(level, categories, labels=config.DEFAULT_LABELS, epochs=None, seed=1, work=None,
           pooling=config.DEFAULT_POOLING, dataset=config.DEFAULT_DATASET):
    """One configuration: mean over all its runs, and upstream's best-half statistic."""
    cfg = run_config(level, labels, epochs, seed, pooling, dataset)
    root = run_root(cfg, work)
    rows = []
    for category in categories:
        path = root / str(REPORTS[level]).format(category=category)
        if not path.exists():
            continue
        results = json.loads(path.read_text())
        buggy = [r["1"]["f1-score"] * 100 for r in results]
        macro = [r["macro avg"]["f1-score"] * 100 for r in results]
        top = max(1, len(results) // 2)
        rows.append({
            "run": run_id(cfg), "level": level, "category": category, "runs": len(results),
            "buggy_f1_mean": statistics.mean(buggy),
            "buggy_f1_sd": statistics.stdev(buggy) if len(buggy) > 1 else 0.0,
            "macro_f1_mean": statistics.mean(macro),
            "buggy_f1_upstream": statistics.mean(sorted(buggy, reverse=True)[:top]),
            "paper_buggy_f1": config.PAPER_BUGGY_F1[level][category] if dataset == "A" else None,
        })
    return rows


def list_runs(work=None):
    """Every run directory with its configuration and the number of runs per category."""
    runs = []
    for record_path in sorted((Path(work or config.WORK) / "runs").glob("*/run.json")):
        record = json.loads(record_path.read_text())
        root = record_path.parent
        counts = {c: completed(root, record["config"], c) for c in config.CATEGORIES}
        runs.append({"id": record["id"], "config": record["config"],
                     "runs": {c: n for c, n in counts.items() if n}})
    return runs
