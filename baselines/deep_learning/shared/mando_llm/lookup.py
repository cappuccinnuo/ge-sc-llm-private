"""Model-free control for node localization: memorize training nodes by exact input.

A held-out node receives the share of positive nodes among the outer training
nodes that have the same type and the same token vector. This is precisely
the input the HGT sees for the node itself. Edges are ignored. Unseen inputs score zero.
"""
from collections import Counter


def settings():
    return dict(profile="lookup", contract_gradient=None, key="node_type+token_vector",
                unseen=0., epochs=None)


def fit(data, targets, test_files):
    """Same contract as training.fit for localization. No validation split is needed."""
    test, train = sorted(test_files), sorted(targets)
    if not test or not train or set(test).intersection(train):
        raise ValueError("empty or overlapping lookup partitions")
    labels = data.node_targets(targets)
    held_out = set(test)
    total, positive, keys = Counter(), Counter(), {}
    for node, attr in data.graph.nodes(data=True):
        key = attr["node_type"], attr["token"].tobytes()
        if node in labels:
            total[key] += 1
            positive[key] += labels[node]
        elif attr["source_file"] in held_out:
            keys[node] = key
        else:
            raise ValueError("node outside the outer partition")
    scores = {node: positive[key] / total[key] if key in total else 0. for node, key in keys.items()}
    return scores, dict(train_files=train, validation_files=[], test_files=test, config=settings(),
                        epochs_run=0, train_nodes=len(labels), distinct_train_inputs=len(total),
                        test_nodes=len(keys), test_nodes_seen=sum(key in total for key in keys.values()))
