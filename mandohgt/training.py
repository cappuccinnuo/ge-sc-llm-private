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

Paired experiments (``split`` fixed or grouped, ``batch_files``, ``reflect``, or a
graph ``variant`` from another builder such as ``semgraph``) run the same models and steps through
``batching`` on recorded splits (``splits``): every graph variant of an experiment then
trains and is scored on exactly the same files in every repeat. Those settings enter the
run id only when they differ from upstream's, so earlier run ids stay valid.
"""
import contextlib
import hashlib
import importlib
import json
import statistics
import sys
from pathlib import Path

from mandohgt import b2r_folds, config, graphs, models, splits

REPORTS = {
    "node": Path("experiments/logs/node_classification/han/cfg_cg/nodetype/{category}/buggy_curated/test_report.json"),
    "contract": Path("experiments/logs/graph_classification/byte_code/source_code/source/hgt/cfg_cg/nodetype/{category}/test_report.json"),
}
# Fixed parts of the protocol; changing any of them changes every run id.
PROTOCOL_CONSTANTS = {"upstream_commit": config.UPSTREAM_COMMIT, "graph": "cfg_cg",
                      "node_feature": "nodetype", "train_rate": 0.7,
                      "node_set": "buggy_curated", "contract_set": "clean_<n>_buggy_curated_0"}


# --------------------------------------------------------------------------- run identity

PAIRED_DEFAULTS = {"variant": None, "split": "upstream", "batch_files": 0, "reflect": "upstream"}
SPLITS = ("upstream",) + splits.PROTOCOLS
REFLECTIONS = ("upstream", "directional")


def run_config(level, labels=config.DEFAULT_LABELS, epochs=None, seed=1,
               pooling=config.DEFAULT_POOLING, dataset=config.DEFAULT_DATASET, variant=None,
               split="upstream", batch_files=0, reflect="upstream", capacity_only=False,
               readout=config.DEFAULT_READOUT):
    """Everything that changes a result. `pooling` and `readout` apply to the contract level
    only; each is recorded only when it is not upstream's, so the ids of runs made before the
    option existed stay valid."""
    protocol = config.PROTOCOL[level]
    if labels not in config.LABEL_POLICIES:
        raise ValueError(f"unknown label policy {labels!r}")
    if pooling not in config.CONTRACT_POOLINGS:
        raise ValueError(f"unknown pooling {pooling!r}")
    cfg = {"level": level, "labels": labels, "epochs": epochs or protocol["epochs"],
           "lr": protocol["lr"], "max_lr": protocol["max_lr"], "seed": seed,
           **PROTOCOL_CONSTANTS}
    if capacity_only:
        if split != b2r_folds.PROTOCOL or epochs != 2:
            raise ValueError("capacity probes require B2R file folds and two epochs")
        cfg["capacity_only"] = True
    if level == "contract" and pooling != config.DEFAULT_POOLING:
        cfg["pooling"] = pooling
    if readout not in config.READOUTS:
        raise ValueError(f"unknown readout {readout!r} (one of {config.READOUTS})")
    if level == "contract" and readout != config.DEFAULT_READOUT:     # line level: not used
        if split == "upstream":
            raise ValueError("a readout other than upstream's runs on recorded splits")
        cfg["readout"] = readout
    if dataset != config.DEFAULT_DATASET:     # recorded only for B: A's run ids stay valid
        cfg["dataset"] = dataset
    if split == b2r_folds.PROTOCOL:
        b2r_folds.check_scope(dataset, level)
        if labels != "category":
            raise ValueError("B2R uses category labels")
        cfg.update(train_rate=0.8, n_splits=b2r_folds.N_FOLDS, split_seed=b2r_folds.SPLIT_SEED,
                   trainer_sha256=b2r_folds.trainer_hash())
    elif dataset in ("B2", "B2R") and split != "grouped":
        raise ValueError("Dataset B2 requires --split grouped to prevent clone leakage")
    if split not in SPLITS:
        raise ValueError(f"unknown split {split!r} (one of {SPLITS})")
    if reflect not in REFLECTIONS:
        raise ValueError(f"unknown reflection {reflect!r} (one of {REFLECTIONS})")
    if split == "upstream" and (variant, batch_files, reflect) != (None, 0, "upstream"):
        raise ValueError("graph variants, file batches and directional reflection run on recorded "
                         "splits: pass split='fixed' (or 'grouped' for Dataset B)")
    for key, value in (("variant", variant), ("split", split), ("batch_files", batch_files),
                       ("reflect", reflect)):
        if value != PAIRED_DEFAULTS[key]:      # recorded only when not upstream's
            cfg[key] = value
    return cfg


def paired(cfg):
    """Whether the run goes through the recorded-split path rather than upstream's scripts."""
    return "split" in cfg


def run_id(cfg):
    digest = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:8]
    pooling = f"-{cfg['pooling']}" if "pooling" in cfg else ""
    dataset = cfg["dataset"] + "-" if cfg.get("dataset") in ("B", "B2", "B2R") else ""
    variant = f"-{cfg['variant'].replace(':', '_')}" if cfg.get("variant") else ""
    split = f"-{cfg['split']}" if "split" in cfg else ""
    return (f"{dataset}{cfg['level']}-{cfg['labels']}{pooling}{variant}{split}-e{cfg['epochs']}"
            f"-lr{cfg['lr']}-{cfg['max_lr']}-s{cfg['seed']}-{digest}")


def run_root(cfg, work=None):
    return Path(work or config.WORK) / "runs" / run_id(cfg)


def _read_record(root):
    path = root / "run.json"
    return json.loads(path.read_text()) if path.exists() else None


def _write_record(root, record):
    tmp = root / "run.json.tmp"
    tmp.write_text(json.dumps(record, indent=2))
    tmp.replace(root / "run.json")


def prepare_run(cfg, work=None, graph_root=None):
    """Create the run directory; its experiments/ge-sc-data points at the graphs it trains
    on (mandohgt's for the label policy, or ``graph_root`` for another builder's)."""
    root = run_root(cfg, work)
    (root / "experiments").mkdir(parents=True, exist_ok=True)
    if cfg.get("variant") and graph_root is None:
        raise ValueError(f"run {run_id(cfg)} trains on graph variant {cfg['variant']!r}: pass its graph_root")
    source = Path(graph_root) if graph_root is not None else \
        graphs.graph_root(cfg["labels"], work, cfg.get("dataset", config.DEFAULT_DATASET))
    graphs._relink(root / "experiments" / "ge-sc-data", source / "experiments" / "ge-sc-data")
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


def software_stack(device):
    """What a run's numbers depend on besides its configuration and graph."""
    import platform

    import dgl
    import torch

    from mandohgt import compat
    stack = {"python": ".".join(platform.python_version_tuple()[:2]), "torch": torch.__version__,
             "dgl": dgl.__version__, "device": "cpu"}
    if str(device).startswith("cuda"):
        import os
        # FP32 like the 3050 and the CPU: NVIDIA's images force TF32 matmuls unless these are 0
        # (docker/Dockerfile sets them; docker/check_env.py refuses TF32)
        stack.update(device=torch.cuda.get_device_name(torch.device(device)), cuda=torch.version.cuda,
                     tf32={"matmul": torch.backends.cuda.matmul.allow_tf32,
                           "NVIDIA_TF32_OVERRIDE": os.environ.get("NVIDIA_TF32_OVERRIDE"),
                           "TORCH_ALLOW_TF32_CUBLAS_OVERRIDE": os.environ.get("TORCH_ALLOW_TF32_CUBLAS_OVERRIDE")})
    if compat.applied():
        stack["compat"] = compat.applied()
    return stack


ADOPT_STACK_HELP = ("record this machine's software stack for earlier results of the run that "
                    "record none; only on the machine and environment that trained them")


def bind_stack(root, cfg, category, device, adopt=False):
    """The software stack this run's results for a category are trained on.

    Every result records the stack it was trained with (a new stack's numbers are not the
    old stack's: see crosscheck), and a run continues only on the stack of its earlier
    results. Results without a record were trained before results recorded one, or were
    copied from another machine: nothing here says where they came from, so they are
    refused. On the machine and environment that trained them, ``adopt`` (``train
    --adopt-stack``) records this stack for them, marked ``"stack_adopted": true``; to set
    another machine's results against this one, train here in a fresh work directory and
    pass theirs as ``compare --baseline-work``."""
    stack = software_stack(device)
    path = root / str(REPORTS[cfg["level"]]).format(category=category)
    results = json.loads(path.read_text()) if path.exists() else []
    other = next((r["stack"] for r in results if r.get("stack") not in (None, stack)), None)
    if other is not None:
        raise RuntimeError(
            f"{category}: this run's earlier repeats were trained with {other}, not {stack}; "
            "train it in a separate work directory (--work) on this stack")
    unrecorded = [r for r in results if r.get("stack") is None]
    if unrecorded and not adopt:
        raise RuntimeError(
            f"{category}: {len(unrecorded)} of this run's {len(results)} results record no software "
            "stack (trained before results recorded one, or copied from another machine). Only on "
            "the machine and environment that trained them: --adopt-stack. To compare another "
            "machine's results with this one: train in a fresh --work directory and pass theirs "
            "as compare --baseline-work")
    if unrecorded:
        for r in unrecorded:
            r.update(stack=stack, stack_adopted=True)
        _write_results(path, results)
    return stack


def _write_results(path, results):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(results, indent=2))
    tmp.replace(path)


def _stamp_stack(root, cfg, category, start, stack):
    """Record the stack in the results upstream's training scripts appended after ``start``."""
    path = root / str(REPORTS[cfg["level"]]).format(category=category)
    results = json.loads(path.read_text())
    for r in results[start:]:
        r.setdefault("stack", stack)
    _write_results(path, results)


def completed(root, cfg, category):
    path = root / str(REPORTS[cfg["level"]]).format(category=category)
    return len(json.loads(path.read_text())) if path.exists() else 0


@contextlib.contextmanager
def exclusive(works):
    """Hold the training lock of each work folder: one training (sequential or scheduled)
    per work folder at a time, so two never train or record the same repeat."""
    import fcntl
    with contextlib.ExitStack() as stack:
        for work in sorted({str(Path(w or config.WORK)) for w in works}):
            (Path(work) / "runs").mkdir(parents=True, exist_ok=True)
            handle = stack.enter_context(open(Path(work) / "runs" / ".training.lock", "w"))
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError(f"another training is running on {work} (runs/.training.lock)") from None
        yield


def done_repeats(root, cfg, category):
    """The repeat numbers a paired run has results for (parallel training can leave gaps)."""
    path = root / str(REPORTS[cfg["level"]]).format(category=category)
    return {r["repeat"] for r in json.loads(path.read_text())} if path.exists() else set()


def record_result(root, cfg, category, result):
    """Add one paired repeat's result to the category's results, kept in repeat order.

    Holds an exclusive lock on ``<results>.lock`` while reading and replacing the file, so
    workers finishing at the same time (mandohgt.schedule) each add their own repeat."""
    import fcntl
    path = root / str(REPORTS[cfg["level"]]).format(category=category)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_name(path.name + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        results = json.loads(path.read_text()) if path.exists() else []
        if any(r.get("repeat") == result["repeat"] for r in results):
            raise RuntimeError(f"{path}: repeat {result['repeat']} is already recorded")
        _write_results(path, sorted(results + [result], key=lambda r: r["repeat"]))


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
          dataset=config.DEFAULT_DATASET, variant=None, graph_root=None, split="upstream",
          batch_files=0, reflect="upstream", adopt_stack=False, capacity_only=False,
          readout=config.DEFAULT_READOUT):
    """Train `repeat` runs per category for one configuration; resumes an interrupted run
    (on the software stack of its earlier results: bind_stack, ``adopt_stack``)."""
    cfg = run_config(level, labels, epochs, seed, pooling, dataset, variant, split, batch_files,
                     reflect, capacity_only, readout)
    legacy = Path(work or config.WORK) / "run"
    if legacy.exists():
        log(f"note: {legacy} is from an earlier mandohgt layout; its graphs and results are "
            "not used (rebuild with `build`; the directory can be deleted)")
    with exclusive([work]):
        return _train(cfg, level, categories, repeat, device, work, log, dataset, graph_root,
                      adopt_stack)


def _train(cfg, level, categories, repeat, device, work, log, dataset, graph_root, adopt_stack):
    root = prepare_run(cfg, work, graph_root)
    log(f"run {run_id(cfg)}")
    # imported now: inside the run directory the repository is not on sys.path
    if dataset in ("B", "B2", "B2R"):
        import mandohgt.dataset_b  # noqa: F401
    if paired(cfg):
        import mandohgt.batching  # noqa: F401
        import mandohgt.sources  # noqa: F401
        import mandohgt.splits  # noqa: F401
    with graphs._upstream_cwd(root):
        device = _device(device)
        for category in categories:
            bind_graph(root, cfg, category)
            stack = bind_stack(root, cfg, category, device, adopt_stack)
            if paired(cfg):
                missing = missing_repeats(root, cfg, category, repeat)
                if not missing:
                    log(f"{category}: {repeat} runs present, skipped")
                    continue
                log(f"{category}: {len(missing)} runs on {device}")
                for r in missing:
                    result = train_repeat(root, cfg, category, r, device, work, stack)
                    record_result(root, cfg, category, result)
                    log(repeat_line(category, result))
                continue
            done = completed(root, cfg, category)
            remaining = repeat - done
            if remaining <= 0:
                log(f"{category}: {repeat} runs present, skipped")
                continue
            log(f"{category}: {remaining} runs on {device}")
            (_train_node if level == "node" else _train_contract)(cfg, category, remaining, device)
            _stamp_stack(root, cfg, category, done, stack)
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


def _paired_model(cfg, graph_path, device):
    """Upstream's classifier for the level on `graph_path` (relative to the run directory),
    its file index, the files it scores and their targets (node tensor or {file: label})."""
    import torch

    from mandohgt import batching
    from sco_models.model_hgt import HGTVulNodeClassifier

    with batching.directional_reflection(cfg.get("reflect") == "directional"):
        if cfg["level"] == "node":
            model = HGTVulNodeClassifier(graph_path, feature_extractor=None, node_feature="nodetype",
                                         device=device)
        else:
            model = models.graph_classifier(cfg.get("pooling", config.DEFAULT_POOLING))(
                graph_path, feature_extractor=None, node_feature="nodetype", device=device)
    model.reset_parameters()
    model.to(device)
    index = batching.FileIndex(model)
    files = sorted(index.global_ids)
    if cfg["level"] == "node":
        return model, index, files, torch.tensor(model.node_labels, device=device)
    labels = {a["contract_name"]: a["targets"]
              for a in json.loads((Path(graph_path).parent / "graph_labels.json").read_text())}
    return model, index, [f for f in files if f in labels], {f: labels[f] for f in files if f in labels}


def missing_repeats(root, cfg, category, repeat):
    """Repeats 0..repeat-1 of a paired run without a result, in order."""
    if cfg.get("split") == b2r_folds.PROTOCOL:
        if not 1 <= repeat <= b2r_folds.N_FOLDS:
            raise ValueError("file_kfold5 covers fold indices 0 through 4")
        level = cfg["level"]
        doc = b2r_folds.category_split(category, level)
        splits.load_or_draw(doc["files"], "B2R", cfg["split"], level, category, root.parent.parent)
        if not cfg.get("capacity_only"):
            path = root / str(REPORTS[level]).format(category=category)
            present = b2r_folds.checked_results(json.loads(path.read_text()) if path.exists() else [],
                                                doc, cfg["seed"])
            return [r for r in range(repeat) if r not in present]
    done = done_repeats(root, cfg, category)
    return [r for r in range(repeat) if r not in done]


def train_repeat(root, cfg, category, r, device, work, stack):
    """Train and test repeat ``r`` of a paired run on its recorded split; its result.

    Run inside ``graphs._upstream_cwd(root)``. The repeat depends only on the configuration,
    the graph, the split and ``r``: torch's and random's seeds are set from (seed, r) before
    the model is built, batches follow file order, and nothing else draws random numbers.
    So the order repeats run in, and what runs beside them, does not change a result."""
    import random
    import time

    import torch

    from mandohgt import batching, splits
    from sco_models.utils import get_classification_report

    if r >= splits.REPEATS:
        raise ValueError(f"recorded splits cover {splits.REPEATS} repeats")
    dataset = cfg.get("dataset", config.DEFAULT_DATASET)
    level, batch = cfg["level"], cfg.get("batch_files", 0)
    graph_path = str(_graph_path(root, cfg, category).relative_to(root))
    differentiable = cfg.get("pooling") == "differentiable"
    readout = cfg.get("readout", config.DEFAULT_READOUT)
    torch_seed = int(hashlib.sha256(f"{cfg['seed']}:{r}".encode()).hexdigest()[:8], 16)
    if cfg["split"] == b2r_folds.PROTOCOL:
        import numpy as np
        torch_seed = cfg["seed"]
        np.random.seed(torch_seed)
    torch.manual_seed(torch_seed)  # seeds CPU and CUDA
    random.seed(torch_seed)
    measure_cuda = level == "contract" and cfg.get("capacity_only") and str(device).startswith("cuda")
    if measure_cuda:
        torch.cuda.reset_peak_memory_stats(device)
    model, index, files, targets = _paired_model(cfg, graph_path, device)
    document, digest = splits.load_or_draw(files, dataset, cfg["split"], level, category, work)
    split = document["repeats"][r]
    t0 = time.time()
    if level == "node":
        batching.train_node(model, index, split["train"], targets, cfg["epochs"], cfg["lr"],
                            cfg["max_lr"], batch)
        t1 = time.time()
        if cfg.get("capacity_only"):
            # Exercise the exact formal inference shape without reading test labels or scoring.
            nodes, logits = batching.scored_logits(model, index, split["test"], batch)
            if logits.shape != (len(nodes), 2) or not torch.isfinite(logits).all().item():
                raise ValueError(f"{category} fold {r}: invalid inference output")
            return {"repeat": r, "training_seed": torch_seed, "capacity_only": True,
                    "train_time": str(t1 - t0), "inference_files": len(split["test"]),
                    "inference_nodes": len(nodes), "split_sha256": digest, "stack": stack}
        y, logits = batching.evaluate_node(model, index, split["test"], targets, batch)
    else:
        batching.train_contract(model, index, split["train"], targets, cfg["epochs"], cfg["lr"],
                                cfg["max_lr"], batch, differentiable, readout)
        t1 = time.time()
        if cfg.get("capacity_only"):
            import os
            logits = batching.contract_logits(model, index, split["test"], batch, differentiable, readout)
            if logits.shape != (len(split["test"]), 2) or not torch.isfinite(logits).all().item():
                raise ValueError(f"{category} fold {r}: invalid contract inference output")
            return {"repeat": r, "training_seed": torch_seed, "capacity_only": True,
                    "train_time": str(t1 - t0), "inference_files": len(split["test"]),
                    "split_sha256": digest, "stack": stack, "worker_pid": os.getpid(),
                    "started": t0, "finished": time.time(),
                    "peak_allocated_bytes": torch.cuda.max_memory_allocated(device) if measure_cuda else None,
                    "peak_reserved_bytes": torch.cuda.max_memory_reserved(device) if measure_cuda else None}
        y, logits = batching.evaluate_contract(model, index, split["test"], targets, batch,
                                               differentiable, readout)
        if cfg["split"] == b2r_folds.PROTOCOL and not torch.isfinite(logits).all().item():
            raise ValueError(f"{category} fold {r}: non-finite contract predictions")
    result = get_classification_report(y, logits, output_dict=True)
    result.update({"train_time": str(t1 - t0), "test_time": str(time.time() - t1), "repeat": r,
                   "split_protocol": cfg["split"], "split_sha256": digest,
                   "test_files": len(split["test"]), "stack": stack})
    if cfg["split"] == b2r_folds.PROTOCOL:
        result.update(fold=r, training_seed=torch_seed, global_sha256=document["global_sha256"])
    return result


def repeat_line(category, result):
    if result.get("capacity_only"):
        return f"{category} fold {result['repeat']}: capacity probe passed"
    buggy = result.get("1", {}).get("f1-score", 0.0)     # absent: no buggy test item nor prediction
    return (f"{category} repeat {result['repeat']}: buggy F1 {100 * buggy:.2f} "
            f"({float(result['train_time']):.0f}s train)")


def check_batching(level, categories, batch_files, labels=config.DEFAULT_LABELS, work=None,
                   pooling=config.DEFAULT_POOLING, dataset=config.DEFAULT_DATASET, variant=None,
                   graph_root=None, reflect="upstream", device="auto", log=print):
    """Gate for file batching: whole-graph vs batched outputs and gradients per category."""
    import torch

    import mandohgt.batching as batching
    cfg = run_config(level, labels, None, 1, pooling, dataset, variant, "fixed", batch_files, reflect)
    root = prepare_run(cfg, work, graph_root)
    rows = []
    with graphs._upstream_cwd(root):
        device = _device(device)
        for category in categories:
            graph_path = str(bind_graph(root, cfg, category).relative_to(root))
            torch.manual_seed(0)
            model, _, _, targets = _paired_model(cfg, graph_path, device)
            row = {"category": category, "level": level, **batching.check(
                model, level, targets, batch_files, cfg.get("pooling") == "differentiable")}
            log(json.dumps(row))
            rows.append(row)
    return rows


# --------------------------------------------------------------------------- reports

def report(level, categories, labels=config.DEFAULT_LABELS, epochs=None, seed=1, work=None,
           pooling=config.DEFAULT_POOLING, dataset=config.DEFAULT_DATASET, variant=None,
           split="upstream", batch_files=0, reflect="upstream"):
    """One configuration: mean over all its runs, and upstream's best-half statistic."""
    cfg = run_config(level, labels, epochs, seed, pooling, dataset, variant, split, batch_files, reflect)
    root = run_root(cfg, work)
    rows = []
    for category in categories:
        path = root / str(REPORTS[level]).format(category=category)
        if not path.exists():
            continue
        results = json.loads(path.read_text())
        buggy = [r.get("1", {}).get("f1-score", 0.0) * 100 for r in results]   # absent: see repeat_line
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
