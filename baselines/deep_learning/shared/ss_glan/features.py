"""SS-GLAN line features, with PCA fitted on the full category or the training partition."""
from functools import lru_cache
import hashlib

import numpy as np
from sklearn.decomposition import PCA

from baselines.common.inputs import digest
from .data import HERE, inputs, load_graph


@lru_cache(maxsize=1)
def syntax_table():
    result = {}
    for line in (HERE / "types.tsv").read_text(encoding="ascii").splitlines():
        kind, values = line.split("\t")
        row = np.fromstring(values, dtype=np.float32, sep=" ")
        if row.shape != (300,) or not np.isfinite(row).all() or kind in result:
            raise ValueError(f"invalid syntax vector: {kind}")
        result[kind] = row
    return result


def syntax(types):
    table = syntax_table()
    # SplitDataset.TyepEmbedding includes repeated nodes of the same type.
    return np.stack([sum(table[kind] for kind in row) / len(row) for row in types])


def read_category(bench, category, view, work, cache=None, *, prepare=False):
    index, texts, graphs = {}, {}, {}
    for name, _, lines, item in inputs(bench, category, view):
        graph, _ = load_graph(work, item)
        # The author CG uses sets. Canonicalize order while preserving parallel edges.
        graph["edges"].sort()
        item["graph_sha256"] = digest(graph)
        item["nodes"] = len(graph["nodes"])
        item["edges"] = len(graph["edges"])
        index[name], texts[name], graphs[name] = item, lines, graph
    vocabulary = {t for graph in graphs.values() for types in graph["types"] for t in types}
    missing = vocabulary.difference(syntax_table())
    if missing:
        raise ValueError(f"missing FastText node types: {sorted(missing)}")
    if cache is None:
        return index, None
    vectors = cache.read((text for lines in texts.values() for text in lines), prepare=prepare)
    features = {}
    for name, lines in texts.items():
        graph = graphs.pop(name)
        sem = np.stack([vectors[t][0] for t in lines])
        syn = syntax(graph["types"])
        index[name]["long_rows"] = sum(vectors[t][1] > 510 for t in lines)
        index[name]["semantic_sha256"] = hashlib.sha256(sem).hexdigest()
        features[name] = sem, syn, graph["nodes"], graph["edges"]
    return index, features


def fit_pca(features, names):
    """Compress CodeBERT rows from 768 to 300, counting every repeated row."""
    semantic = np.concatenate([features[n][0] for n in names], dtype=np.float64)
    return PCA(n_components=300, svd_solver="covariance_eigh").fit(semantic)


def fold_features(features, train, test, pca=None):
    """Project one fold. Without a fitted ``pca``, fit it on the training rows only.

    The caller passes the category-wide PCA for the paper's original pipeline and
    nothing for its Train-PCA variant. Labels are never used in either case.
    """
    if not train or not test or set(train).intersection(test):
        raise ValueError("invalid PCA partition")
    if pca is None:
        pca = fit_pca(features, train)

    def project(names):
        result = {}
        for name in names:
            sem, syn, nodes, edges = features[name]
            values = np.concatenate([pca.transform(sem), syn], axis=1, dtype=np.float32)
            result[name] = values, nodes, edges
        return result

    info = dict(fit_rows=int(pca.n_samples_), components_sha256=hashlib.sha256(
        np.ascontiguousarray(pca.components_)).hexdigest())
    return project(train), project(test), info
