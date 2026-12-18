"""The frozen local score a_i: a regularised logistic model on a node's own inputs, no graph.

Cross-fitting inside one outer training partition: its files are split into ``INNER``
inner folds by ``split_group`` (a group never straddles two inner folds; the assignment is a
hash of the group name, so it does not depend on the order files are listed in). Each
training file's nodes are scored by a model fitted on the other inner folds' line-task nodes;
then a model fitted on all training line-task nodes scores the held-out files (and every
file without line labels, such as negative files, whose labels it never sees). The logits are
fixed during graph training.

Features are standardised on the fitting nodes. The model is fitted with L-BFGS on the full
batch, with L2 penalty ``L2`` on the weights (not the bias).
"""
import hashlib

import numpy as np

INNER = 4
L2 = 1e-2
ITERATIONS = 200


def inner_fold(group, k=INNER):
    return int(hashlib.sha256(str(group).encode()).hexdigest()[:8], 16) % k


def fit(X, y, device="cpu", l2=L2, iterations=ITERATIONS):
    import torch
    X = torch.as_tensor(X, dtype=torch.float32, device=device)
    y = torch.as_tensor(y, dtype=torch.float32, device=device)
    mean, std = X.mean(0), X.std(0).clamp(min=1e-6)
    Z = (X - mean) / std
    w = torch.zeros(X.shape[1], device=device, requires_grad=True)
    b = torch.zeros(1, device=device, requires_grad=True)
    prior = y.mean().clamp(1e-4, 1 - 1e-4)
    with torch.no_grad():
        b.fill_(float(torch.log(prior / (1 - prior))))
    opt = torch.optim.LBFGS([w, b], lr=1, max_iter=iterations, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.binary_cross_entropy_with_logits(Z @ w + b, y) + l2 * (w * w).sum() / 2
        loss.backward()
        return loss
    opt.step(closure)
    return {"mean": mean.detach(), "std": std.detach(), "w": w.detach(), "b": b.detach()}


def predict(model, X, device="cpu"):
    import torch
    with torch.no_grad():
        X = torch.as_tensor(X, dtype=torch.float32, device=device)
        return (((X - model["mean"]) / model["std"]) @ model["w"] + model["b"]).cpu().numpy()


def cross_fit(data, X, train_files, device="cpu", *, training_only=False, rest_mode="full"):
    """Local logits for every node of ``data``: out-of-fold for the training files' nodes; for
    every other node, from the full training fit (``rest_mode="full"``) or the mean of the inner
    models' logits (``"average"``, the same kind of score the training nodes get). Also returns
    an audit record."""
    if rest_mode not in ("full", "average"):
        raise ValueError(f"rest_mode {rest_mode!r}")
    groups = {f: data.rows[f]["split_group"] for f in train_files}
    inner = {f: inner_fold(groups[f]) for f in train_files}
    a = np.zeros(len(data.nodes), dtype=np.float32)
    sizes = []
    train_set = set(train_files)
    rest = np.array([i for f in data.files if f not in train_set for i in data.by_file[f]], dtype=np.int64)
    rest_sum, models = np.zeros(len(rest), dtype=np.float64), 0
    for k in range(INNER):
        fit_files = [f for f in train_files if inner[f] != k]
        held = [f for f in train_files if inner[f] == k]
        if not held:
            continue
        idx = data.nodes_of(fit_files)
        if len(idx) == 0 or data.label[idx].min() == data.label[idx].max():
            raise ValueError(f"{data.category}: inner fold {k} has a single class; cannot cross-fit")
        model = fit(X[idx], data.label[idx], device)
        held_idx = np.array([i for f in held for i in data.by_file[f]], dtype=np.int64)
        a[held_idx] = predict(model, X[held_idx], device)
        sizes.append(len(held))
        if rest_mode == "average" and not training_only and len(rest):
            rest_sum += predict(model, X[rest], device)
            models += 1
    idx = data.nodes_of(train_files)
    audit = {"inner_folds": INNER, "held_out_files": sizes, "fit_nodes": int(len(idx)), "l2": L2}
    if training_only:      # timing needs only the cross-fitted training scores
        return a, audit
    if rest_mode == "average":
        if len(rest):
            a[rest] = (rest_sum / models).astype(np.float32)
        audit["rest"] = {"mode": "inner_average", "models": models}
        return a, audit
    model = fit(X[idx], data.label[idx], device)
    if len(rest):
        a[rest] = predict(model, X[rest], device)
    return a, audit
