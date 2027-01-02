"""Use only the benchmark's frozen contract membership and original scorer."""
import math

from baselines.common.inputs import DEFAULT_PROTOCOL, digest
from baselines.deep_learning.shared.mvd_hg import evaluation
from baselines.evaluation.scoring import _metrics

PAPER = dict(epochs=100, batch_size=32, optimizer="SGD", learning_rate=.002, momentum=.0005,
             loss="cross_entropy", egcn_layers=16, dropout=.2, attention_heads=4)


def plan(bench, category):
    doc = bench.split(category, "contract")
    if bench.protocol != DEFAULT_PROTOCOL or bench.name not in ("A", "B2R"):
        raise ValueError("expected A or B2R and file_kfold5")
    sources = bench.data.sources[category]
    roles = []
    for i, row in enumerate(doc["repeats"]):
        train, test = row["train"], row["test"]
        if (i != row["repeat"] or sorted(train + test) != doc["files"]
                or {sources[n].origin for n in train} & {sources[n].origin for n in test}):
            raise ValueError("invalid split or shared origin")
        hashes = {sources[n].sha256 for n in train}
        duplicates = [n for n in test if sources[n].sha256 in hashes]
        roles.append(dict(fold=i, train=train, test=test, matched_test=duplicates))
    if len(roles) != 5 or sorted(n for role in roles for n in role["test"]) != doc["files"]:
        raise ValueError("invalid test coverage")
    return dict(protocol=bench.protocol, split_sha256=digest(doc), folds=roles,
                overlap_test=sum(len(r["matched_test"]) for r in roles))


def score(bench, category, k, index, predicted):
    if any(type(p) is not float or not math.isfinite(p) or not 0 <= p <= 1
           for p in predicted.values()):
        raise ValueError("invalid probability")
    decisions = {n: p > .5 for n, p in predicted.items()}
    return evaluation.score_fold(bench, category, "contract", k, decisions, index, {})


def summary(folds):
    result = evaluation.summary("contract", folds)
    result["pooled"] = _metrics(*(result[k] for k in ("tp", "fp", "fn", "tn")))
    return result
