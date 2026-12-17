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
