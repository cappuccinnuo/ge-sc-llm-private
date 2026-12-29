"""Fit the repository's MANDO-LLM classifiers on one supplied outer partition.

The upstream trainers select checkpoints on their held-out fold. Here a file-level
validation split inside the supplied training set performs that job. The full HGT
input is a disjoint union, as in the original trainers. Only training files carry
supervision, and labels never enter the graph passed to either classifier.

Contract gradients default to connected for paper and detached for release.
An explicit override changes only the pooling gradient. The release
profile follows TOSEM-release 6c8d241b for optimizer settings. Its
node trainer checks pre-update training logits with dropout active. The release
profile retains the stop-time weights. Outer scoring always disables dropout.
"""
import math
import pickle
import random
from pathlib import Path
from tempfile import TemporaryDirectory

CONTRACT_GRADIENTS = ("connected", "detached")


def epoch_limit(profile):
    if profile not in ("paper", "release"):
        raise ValueError("expected paper or release profile")
    return 50 if profile == "paper" else 100


def settings(task, epochs=None, profile="paper", contract_gradient=None):
    """Effective training parameters with inside_token features."""
    default_epochs = epoch_limit(profile)
    if epochs is None:
        epochs = default_epochs
    if task not in ("contract", "line") or type(epochs) is not int or epochs < 1:
        raise ValueError("expected contract or line and a positive epoch limit")
    graph = task == "contract"
    release = profile == "release"
    release_contract = graph and release
    if contract_gradient is not None and contract_gradient not in CONTRACT_GRADIENTS:
        raise ValueError("contract_gradient must be connected or detached")
    # A mixed run has only one node experiment, independent of the file head.
    if not graph:
        contract_gradient = None
    elif contract_gradient is None:
        contract_gradient = "detached" if release else "connected"
    initial_lr = .0005 if graph else .0002
    return dict(profile=profile, node_feature="inside_token", width=512, hidden_size=128, num_layers=2,
                num_heads=8, use_norm=True, dropout=0.2, optimizer="Adam",
                contract_gradient=contract_gradient, detached_pooling=contract_gradient == "detached",
                batch_size=256 if graph else None,
                initial_lr=.0004 if release_contract else initial_lr,
                adam_lr=.00005 if release_contract else initial_lr, weight_decay=5e-6 if graph else 0.,
                max_lr=.01 if graph else .005, div_factor=20. if graph and not release else 25.,
                final_div_factor=10000. if release else 1., epochs=epochs,
                schedule="initialize_only" if release_contract else "per_update",
                validation="pre_update_train" if release and not graph else "post_update_eval",
                checkpoint="stop" if release else "minimum",
                patience=10 if release_contract else 7, delta=.005 if release_contract else .001)


def validation_split(task, targets, seed):
    """Reserve approximately one fifth of outer training files per stratum.

    Contracts are stratified by their binary label. For localization, every
    eligible file is positive. Never divide a file's nodes between partitions.
    """
    strata = {}
    for name in sorted(targets):
        label = targets[name] if task == "contract" else 1
        if label not in (0, 1):
            raise ValueError("expected binary contract targets")
        strata.setdefault(label, []).append(name)
    rng = random.Random(seed)
    validation = []
    for label in sorted(strata):
        names = strata[label]
        rng.shuffle(names)
        if len(names) > 1:
            validation.extend(names[:max(1, round(len(names) / 5))])
    if not validation:
        raise ValueError("too few training files for an independent validation set")
    return sorted(set(targets) - set(validation)), sorted(validation)


def _partitions(data, task, targets, test_files, seed):
    """Validate model row order and produce keys for every role before fitting."""
    test = sorted(test_files)
    if not test or len(test) != len(set(test)) or set(targets).intersection(test):
        raise ValueError("empty, duplicated, or overlapping held-out files")
    train, validation = validation_split(task, targets, seed)
    graph = data.graph
    by_file = {}
    for expected, (i, node) in enumerate(graph.nodes(data=True)):
        # The original model renumbers nodes by insertion order on load.
        if i != expected:
            raise ValueError("node IDs must match contiguous insertion order")
        if node["node_info_vulnerabilities"] is not None:
            raise ValueError("model input must be free of node targets")
        by_file.setdefault(node["source_file"], []).append(i)
    if set(by_file) != set(targets).union(test):
        raise ValueError("graph and outer partition file membership differ")
    if any(graph.nodes[i]["source_file"] != graph.nodes[j]["source_file"]
           for i, j in graph.edges()):
        raise ValueError("cross-file message passing in a disjoint input graph")

    files = dict(train_files=train, validation_files=validation, test_files=test)
    if task == "contract":
        return files, targets, train, validation, test

    def ids(names):
        return sorted(i for name in names for i in by_file[name])

    train_ids, val_ids = ids(train), ids(validation)
    labels = data.node_targets(targets)
    if set(labels) != set(train_ids).union(val_ids) or not set(labels.values()) <= {0, 1}:
        raise ValueError("node supervision must cover only and all outer training nodes")
    return files, labels, train_ids, val_ids, ids(test)


def _classifier(graph, task, device, cfg):
    from .runtime.mando.models.model_hgt import HGTVulGraphClassifier, HGTVulNodeClassifier

    cls = HGTVulGraphClassifier if task == "contract" else HGTVulNodeClassifier
    # The original constructors require a gpickle path. Only deserialize our
    # own in-memory graph, never an external checkpoint or an unverified cache.
    with TemporaryDirectory(prefix="mando_llm_") as folder:
        path = Path(folder) / "graph.gpickle"
        with path.open("wb") as stream:
            pickle.dump(graph, stream, protocol=pickle.HIGHEST_PROTOCOL)
        model = cls(str(path), node_feature=cfg["node_feature"], device=device,
                    hidden_size=cfg["hidden_size"], num_layers=cfg["num_layers"],
                    num_heads=cfg["num_heads"], use_norm=cfg["use_norm"])
    if model.in_size != cfg["width"] or any(layer.drop.p != cfg["dropout"] for layer in model.gcs):
        raise ValueError("unexpected token width or layer dropout")
    if task == "contract":
        model.reset_parameters()
        if cfg["detached_pooling"]:
            # TOSEM-release sco_models/model_hgt.py:604-605 recreates pooled
            # tensors from Python lists. The same gradient boundary without
            # a device round trip leaves dropout active during training.
            model.requires_grad_(False)
            model.classify.requires_grad_(True)
    return model.to(device)


def _observe(stop, val_loss, profile):
    # The public comparison is inclusive at exactly best_score + delta.
    # The repository's patience check is strict and keeps a separate minimum.
    previous = stop.best_score
    stop(val_loss)
    if profile == "release" and previous is not None and -val_loss == previous + stop.delta:
        stop.best_score, stop.counter, stop.early_stop = -val_loss, 0, False


def fit(data, task, targets, test_files, *, device="cpu", epochs=None, seed=1, profile="paper",
        contract_gradient=None, epoch_hook=None):
    """Return ({held-out filename or node ID: P(buggy)}, JSON training metadata).

    Pass a label-free GraphData, the outer training mapping name -> contract
    target or original lines, and the exact held-out names represented by the
    graph. The caller scores any unrepresented files under the shared policy.
    A scheduling hook may pause the worker between epochs. It receives
    only the completed epoch number and cannot select a checkpoint.
    """
    cfg = settings(task, epochs, profile, contract_gradient)
    epochs = cfg["epochs"]
    files, labels, train, validation, test = _partitions(data, task, targets, test_files, seed)

    import numpy as np
    import torch
    from .runtime.mando.models.tools import EarlyStopping

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    model = _classifier(data.graph, task, device, cfg)
    width = cfg["batch_size"] or len(train)
    steps = math.ceil(len(train) / width)
    optimizer = torch.optim.Adam(model.parameters(), lr=cfg["adam_lr"],
                                 weight_decay=cfg["weight_decay"])
    # The public graph trainer creates OneCycleLR but never calls step().
    # Its constructor sets the effective LR and beta1 (0.0004 and 0.95 for
    # 100 epochs). Preserve this even when a fold spans several batches.
    per_update = cfg["schedule"] == "per_update"
    scheduler = torch.optim.lr_scheduler.OneCycleLR(
        optimizer, max_lr=cfg["max_lr"], total_steps=steps * epochs if per_update else epochs,
        div_factor=cfg["div_factor"], final_div_factor=cfg["final_div_factor"])
    first_beta1 = optimizer.param_groups[0]["betas"][0]
    stop = EarlyStopping(patience=cfg["patience"], delta=cfg["delta"])
    criterion = torch.nn.CrossEntropyLoss()

    def forward(keys):
        if task == "contract":
            return model(keys)[0]
        return model()[keys]

    def loss(keys, logits=None):
        y = torch.tensor([labels[key] for key in keys], dtype=torch.long, device=device)
        return criterion(forward(keys) if logits is None else logits[keys], y)

    history, best, best_epoch = [], None, None
    for epoch in range(1, epochs + 1):
        model.train()
        if task == "contract":
            order = [train[i] for i in torch.randperm(len(train)).tolist()]
        else:
            order = train
        train_loss, lrs = 0., []
        for start in range(0, len(order), width):
            optimizer.zero_grad()
            # The public node loop uses one forward for both masks. It reads
            # the pre-update logits even though it scores after optimizer.step.
            joint = model() if cfg["validation"] == "pre_update_train" else None
            value = loss(order[start:start + width], joint)
            if not torch.isfinite(value):
                raise FloatingPointError("nonfinite training loss")
            value.backward()
            train_loss += value.item()
            lrs.append(optimizer.param_groups[0]["lr"])
            optimizer.step()
            if per_update:
                scheduler.step()
        model.eval()
        with torch.no_grad():
            if joint is not None:
                val_loss = loss(validation, joint.detach()).item()
                del joint
            else:
                val_order = validation
                if profile == "release" and task == "contract":
                    val_order = [validation[i] for i in torch.randperm(len(validation)).tolist()]
                stride = cfg["batch_size"] or len(val_order)
                val_loss = sum(loss(val_order[i:i + stride]).item()
                               for i in range(0, len(val_order), stride)) / math.ceil(len(val_order) / stride)
        _observe(stop, val_loss, profile)
        if stop.improved:
            best_epoch = epoch
            if cfg["checkpoint"] == "minimum":
                best = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        history.append(dict(epoch=epoch, train_loss=train_loss / steps, val_loss=val_loss, lrs=lrs))
        if epoch == 1 or epoch % 5 == 0 or stop.early_stop or epoch == epochs:
            print(f"EPOCH {task} {epoch}/{epochs} train_ce={train_loss/steps:.6f} "
                  f"val_ce={val_loss:.6f} min_epoch={best_epoch} lr={lrs[-1]:.8g}", flush=True)
        if epoch_hook is not None:
            epoch_hook(epoch)
        if stop.early_stop:
            break

    if cfg["checkpoint"] == "minimum":
        model.load_state_dict(best)
    model.eval()
    with torch.no_grad():
        logits = forward(test)
        if logits.shape != (len(test), 2) or not torch.isfinite(logits).all():
            raise FloatingPointError("invalid binary test logits")
        probabilities = logits.double().softmax(dim=1)[:, 1].cpu().tolist()
    # Use a strict score > 0.5 decision to keep the first class on tied logits.
    metadata = dict(files, task=task, seed=seed, config=cfg, device=str(device),
                    first_lr=history[0]["lrs"][0], first_beta1=first_beta1,
                    best_epoch=best_epoch, best_val_loss=stop.best_val_loss,
                    selected_epoch=best_epoch if best is not None else len(history),
                    epochs_run=len(history), history=history)
    return dict(zip(test, probabilities)), metadata
