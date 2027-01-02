"""Frozen five-fold tests and a separate, fold-local ten-fold author evaluation."""
import math
from collections import Counter
from statistics import mean, pstdev

from baselines.common.inputs import digest
from baselines.deep_learning.shared.mvd_hg import evaluation as common
from baselines.evaluation.scoring import Prediction, _fold, _metrics

PROTOCOLS = {"primary": "file_kfold5", "author": "stratified10"}
GRADIENTS = ("connected", "detached")
TRAIN_POLICIES = ("shared", "purge-exact")
# Fixed before the full runs. The paper describes learned graph features, so
# the connected arm on the shared folds is the number for comparison tables.
HEADLINE = ("file_kfold5", "connected")


def graph_epochs(gradient, requested):
    """Keep the first head update for the gradient audit in the frozen arm."""
    if gradient not in GRADIENTS or requested < 1:
        raise ValueError("invalid graph training configuration")
    return 1 if gradient == "detached" else requested


def partitions(bench, category, protocol, subset=None, *, train_policy="shared"):
    """Freeze tests first. The optional sensitivity run filters only training IDs."""
    if protocol not in PROTOCOLS or bench.protocol != PROTOCOLS["primary"]:
        raise ValueError("expected the frozen benchmark and primary or author protocol")
    if train_policy not in TRAIN_POLICIES:
        raise ValueError("unknown training policy")
    doc = bench.split(category, "contract")
    names = doc["files"]
    if subset is not None:
        if not set(subset) <= set(names):
            raise ValueError("unknown smoke files")
        names = sorted(subset)
    if protocol == "primary":
        tests = [sorted(set(r["test"]).intersection(names)) for r in doc["repeats"]]
        split_hash = digest(doc)
    else:
        # Class labels are used here only for stratification, as with cv=10.
        from sklearn.model_selection import StratifiedKFold
        y = [bench.data.labels[category, n].target for n in names]
        if set(y) != {0, 1} or min(Counter(y).values()) < 10:
            raise ValueError("ten-fold evaluation requires ten files per class")
        tests = [[names[i] for i in test] for _, test in
                 StratifiedKFold(n_splits=10, shuffle=False).split(names, y)]
        split_hash = digest([bench.name, category, PROTOCOLS[protocol], tests])
    if sorted(n for test in tests for n in test) != names:
        raise ValueError("invalid outer test coverage")
    sources = bench.data.sources[category]
    rows = []
    for k, test in enumerate(tests):
        held = {sources[n].sha256 for n in test}
        train = sorted(set(names).difference(test))
        if protocol == "primary" and train != sorted(set(doc["repeats"][k]["train"]).intersection(names)):
            raise ValueError("training membership differs from the shared split")
        if {sources[n].origin for n in train} & {sources[n].origin for n in test}:
            raise ValueError("shared source identity")
        # Record both sides before filtering. In a group with three copies
        # the number of affected test files can differ from the train count.
        duplicates = [n for n in train if sources[n].sha256 in held]
        shared_hashes = {sources[n].sha256 for n in duplicates}
        matched_test = [n for n in test if sources[n].sha256 in shared_hashes]
        if train_policy == "purge-exact":
            train = [n for n in train if sources[n].sha256 not in held]
        if not train:
            raise ValueError("empty train fold")
        rows.append(dict(fold=k, train=train, duplicates=duplicates, matched_test=matched_test, test=test))
    return dict(protocol=PROTOCOLS[protocol], split_sha256=split_hash,
                train_policy=train_policy, effective_sha256=digest(rows), folds=rows)


def overlap_counts(plan):
    """Counts across a category's folds, before parse failures are applied."""
    train = sum(len(r["duplicates"]) for r in plan["folds"])
    test = sum(len(r["matched_test"]) for r in plan["folds"])
    return dict(overlap_train=train, overlap_test=test,
                removed_train=train if plan["train_policy"] == "purge-exact" else 0)


def author_metrics(counts):
    """Accuracy and two-class macro P/R/F1, with zero for undefined ratios."""
    tp, fp, fn, tn = (counts[k] for k in ("tp", "fp", "fn", "tn"))
    pos, neg = _metrics(tp, fp, fn), _metrics(tn, fn, fp)
    return dict(accuracy=(tp + tn) / (tp + fp + fn + tn),
                **{"macro_" + k: (pos[k] + neg[k]) / 2 for k in pos})


def score(bench, category, protocol, role, index, predictions):
    """Read test targets after validating an exact set of sealed predictions."""
    test = role["test"]
    expected = {n for n in test if index[n]["status"] == "ok"}
    if set(predictions) != expected or any(
            type(p) is not float or not math.isfinite(p) or not 0 <= p <= 1
            for p in predictions.values()):
        raise ValueError("missing, extra or invalid probabilities")
    flags = {name: p > .5 for name, p in predictions.items()}
    k = role["fold"]
    if protocol == "primary":
        result = common.score_fold(bench, category, "contract", k, flags, index, {})
    else:
        records = {(category, n): Prediction(index[n]["status"], flags.get(n, False)) for n in test}
        result = dict(fold=k, **_fold(bench.data.labels, records, category, "contract", test, common.masks))
    result["author_metrics"] = author_metrics(result)
    return result


def summarize(protocol, folds):
    size = 5 if protocol == "primary" else 10
    if [r["fold"] for r in folds] != list(range(size)):
        raise ValueError("expected exactly one ordered result per fold")
    counts = {k: sum(f[k] for f in folds) for k in ("files", "analyzed", "tp", "fp", "fn", "tn")}
    pooled = _metrics(*(counts[k] for k in ("tp", "fp", "fn", "tn")))
    success = [f["success_counts"] for f in folds]
    success_pooled = (_metrics(*(sum(f[k] for f in success) for k in ("tp", "fp", "fn", "tn")))
                      if counts["analyzed"] else None)
    if protocol == "primary":
        base = common.summary("contract", folds)
        metrics = base["metrics"]
        success_mean = base["success_only"]
    else:
        metrics = {k: mean(f["metrics"][k] for f in folds) for k in pooled}
        success_mean = ({k: mean(f["success_only"][k] for f in folds) for k in pooled}
                        if all(f["success_only"] for f in folds) else None)
    def native(fn):
        return {k: fn(f["author_metrics"][k] for f in folds) for k in folds[0]["author_metrics"]}
    return dict(**counts, unit="file", coverage=counts["analyzed"] / counts["files"],
                aggregation="mean%d" % size, metrics=metrics, success_only=success_mean,
                author_mean=native(mean), author_std=native(pstdev), pooled_metrics=pooled,
                pooled_success_only=success_pooled, author_pooled=author_metrics(counts), folds=folds)
