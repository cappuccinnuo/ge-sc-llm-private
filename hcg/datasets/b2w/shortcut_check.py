"""How much of DAppSCAN-positive versus negative can be told without vulnerability knowledge?

    python -m hcg.datasets.b2w.shortcut_check --label-root DATA --out shortcut_check.json

Bag of token 1-2-grams (comments, pragmas and imports removed) with logistic regression, five
folds grouped by project, on the original sources. AUC 0.5 is chance. ``size_auc`` uses only the
CFG node count. ``called_vulnerable`` is the share of B2R's DAppSCAN-clean files, from projects
outside the training folds, that a model trained on B2W's pairs calls vulnerable. Needs scikit-learn.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np

from hcg.datasets import dataset_b2w as b2w
from hcg.datasets.b2w.screen import blank
from hcg.sources import composition
from hcg.sources.english_paths import upstream_path


def main():
    from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold
    from sklearn.pipeline import make_pipeline
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--label-root", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    old, old_ov = b2w.parent()
    doc, ov = b2w.document(), b2w.overlay()
    vectorizer = HashingVectorizer(token_pattern=r"\w+|[^\w\s]", ngram_range=(1, 2), n_features=2 ** 18, lowercase=False,
                                   alternate_sign=False, norm=None)
    cache = {}

    def load(row, overlay):
        if row["origin"] not in cache:
            data = composition.normalize((Path(a.label_root) / upstream_path(row["origin"])).read_bytes())
            code = blank(data.decode("utf8", "replace"))
            cache[row["origin"]] = dict(
                x=vectorizer.transform([re.sub(r"pragma[^;]*;|import[^;]*;", " ", code)]),
                token=bool(re.search(r"function\s+transferFrom\b[^;{]*\{", code)),
                n=overlay["files"][row["origin"]]["graph_nodes"]["cfg"], g=row.get("project") or row["split_group"])
        return cache[row["origin"]]

    def score(pos, neg, extra=()):
        from scipy.sparse import vstack
        rows = pos + neg
        x, y = vstack([r["x"] for r in rows]).tocsr(), np.array([1] * len(pos) + [0] * len(neg))
        size = np.log([[r["n"]] for r in rows])
        s, z, called = np.zeros(len(rows)), np.zeros(len(rows)), []
        groups = [r["g"] for r in rows]
        for train, test in GroupKFold(5).split(x, y, groups):
            m = make_pipeline(TfidfTransformer(sublinear_tf=True), LogisticRegression(C=10, max_iter=1000)).fit(x[train], y[train])
            s[test] = m.predict_proba(x[test])[:, 1]
            z[test] = LogisticRegression().fit(size[train], y[train]).predict_proba(size[test])[:, 1]
            known = {groups[i] for i in train}
            held = [r for r in extra if r["g"] not in known]
            if held:
                called += list(m.predict_proba(vstack([r["x"] for r in held]))[:, 1] >= .5)
        return round(roc_auc_score(y, s), 3), round(roc_auc_score(y, z), 3), round(float(np.mean(called)), 3) if called else None

    result = {}
    for c in b2w.CATEGORIES:
        rows = doc["categories"][c]["contracts"]
        pos = [load(r, ov) for r in rows if r["target"] and r["source"] == "DAppSCAN"]
        neg = [load(r, ov) for r in rows if not r["target"] and r["pairs_with"] == "DAppSCAN"]
        before = old["categories"][c]["contracts"]
        pos0 = [load(r, old_ov) for r in before if r["source"] == "DAppSCAN"]
        neg0 = [load(r, old_ov) for r in before if r["source"] == "DAppSCAN-clean"]
        t, z, called = score(pos, neg, neg0)
        t0, z0, _ = score(pos0, neg0)
        result[c] = dict(b2w_token_auc=t, b2w_size_auc=z, called_vulnerable=called, b2r_token_auc=t0, b2r_size_auc=z0,
                         positives_with_transferFrom=round(np.mean([r["token"] for r in pos]), 3),
                         negatives_with_transferFrom=round(np.mean([r["token"] for r in neg]), 3))
        print(c, result[c], flush=True)
    result["mean"] = {k: round(float(np.mean([result[c][k] for c in b2w.CATEGORIES])), 3) for k in result["arithmetic"]}
    print("mean", result["mean"])
    Path(a.out).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
