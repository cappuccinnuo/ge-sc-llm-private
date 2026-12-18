"""Training losses: node classification (original and class-preserving balanced), file
classification, and the auxiliary field loss.

Node weights are computed once from the full training partition, independently of batches,
so the batched sum of weighted losses equals the epoch's loss:

* original: 1 / N over the eligible training nodes (Stage 1's mean cross-entropy);
* balanced (proposal 6.1): within each class y, the mean loss of each eligible file
  ``f`` (over its class-y nodes), then the mean over the files of each source ``s``, then
  sources weighted by w_sy = shrink(n_sy) / sum_s' shrink(n_s'y), shrink(n) = n / (n + tau);
  the class means are combined with the original class fractions pi_y. Every class keeps
  its original share of the loss; files and sources do not.
* L*_node = (1 - alpha) original + alpha balanced.

Source identity enters these weights and nothing the model sees.
"""
from collections import Counter, defaultdict

import numpy as np


def node_weights(data, train_files, alpha=0.0, tau=5.0):
    """(weights over all nodes (0 outside the eligible training nodes), audit)."""
    idx = data.nodes_of(train_files)
    w = np.zeros(len(data.nodes), dtype=np.float64)
    if len(idx) == 0:
        return w.astype(np.float32), {"eligible_nodes": 0}
    w[idx] += (1 - alpha) / len(idx)
    audit = {"eligible_nodes": int(len(idx)), "alpha": alpha, "tau": tau}
    if alpha:
        y = data.label[idx]
        pi = {c: float((y == c).mean()) for c in (0, 1)}
        files = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))      # class -> source -> file -> nodes
        for i in idx:
            f = data.nodes[i]["file"]
            files[int(data.label[i])][data.rows[f]["source"]][f].append(i)
        weights = {}
        for c, sources in files.items():
            shrink = {s: len(fs) / (len(fs) + tau) for s, fs in sources.items()}
            total = sum(shrink.values())
            for s, fs in sources.items():
                w_sc = shrink[s] / total
                weights[f"{c}/{s}"] = round(w_sc, 6)
                for f, nodes in fs.items():
                    for i in nodes:
                        w[i] += alpha * pi[c] * w_sc / len(fs) / len(nodes)
        audit.update(class_fraction=pi, source_weights=weights)
    return w.astype(np.float32), audit


def effective_source_share(data, weights, idx):
    """Share of the node loss weight held by each source (audit)."""
    c = Counter()
    for i in idx:
        c[data.rows[data.nodes[i]["file"]]["source"]] += float(weights[i])
    total = sum(c.values()) or 1.0
    return {s: v / total for s, v in sorted(c.items())}


CLEAN_NEGATIVES = {"version": "cleanneg-v1", "weight": "mean_positive_file"}


def populations(data, train_files):
    """Files of the current fit by role (docs/stage2_split.md): P line-eligible positives (their task
    nodes keep their labels), Q files whose target for this category is 0 (weak zero labels in the
    cleanneg variants only), U positives without usable line labels (file target only)."""
    p = sorted({data.nodes[i]["file"] for i in data.nodes_of(train_files)})
    q = sorted(f for f in train_files if not data.rows[f]["target"])
    positive = set(p)
    if positive.intersection(q):
        raise ValueError("A target-zero file cannot be line eligible")
    u = sorted(f for f in train_files if data.rows[f]["target"] and f not in positive)
    return p, q, u


def clean_negative_weights(data, train_files):
    """(weights, audit) for L_node = (|P| L_pos + |Q| L_clean) / (|P| + |Q|): L_pos the mean over P's
    task nodes, L_clean the mean over Q files of each file's mean loss on its scored nodes (label 0).
    Each clean file carries the mean total weight of a positive file; the weights sum to one."""
    idx = data.nodes_of(train_files)
    p, q, u = populations(data, train_files)
    if not len(idx) or not p:
        raise ValueError("cleanneg: no line-eligible positive training nodes")
    if not q:
        raise ValueError("cleanneg: no clean (target 0) training files")
    n_p, n_q = len(p), len(q)
    w = np.zeros(len(data.nodes), dtype=np.float64)
    w[idx] = n_p / (n_p + n_q) / len(idx)
    q_nodes = 0
    share = Counter()
    for f in q:
        nodes = [i for i in data.by_file[f] if data.scored[i]]
        if not nodes:
            raise ValueError(f"cleanneg: clean file {f} has no scored nodes")
        if any(data.label[i] != 0 for i in nodes):
            raise ValueError(f"cleanneg: clean file {f} has positive node labels")
        w[nodes] = 1.0 / ((n_p + n_q) * len(nodes))
        q_nodes += len(nodes)
        share[f"Q/{data.rows[f]['source']}"] += 1.0 / (n_p + n_q)
    for i in idx:
        share[f"P/{data.rows[data.nodes[i]['file']]['source']}"] += float(w[i])
    y = data.label[idx]
    audit = {**CLEAN_NEGATIVES, "files": {"P": n_p, "Q": n_q, "U": len(u)},
             "nodes": {"P": int(len(idx)), "P_positive": int((y == 1).sum()), "P_negative": int((y == 0).sum()),
                       "Q": q_nodes},
             "weight_share": {"P_positive": float(w[idx][y == 1].sum()), "P_negative": float(w[idx][y == 0].sum()),
                              "Q": float(n_q / (n_p + n_q))},
             "weight_share_by_population_source": {k: round(v, 6) for k, v in sorted(share.items())},
             "weight_sum": float(w.sum())}
    return w.astype(np.float32), audit
