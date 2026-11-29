"""Faithful graph construction with upstream's own generators, and its verification.

The run directory mirrors the layout upstream's scripts expect (relative paths such as
.solc-select/artifacts/solc-<v> and experiments/ge-sc-data/source_code/...), so the
vendored generators and trainers run unmodified with the run directory as cwd.

Verification uses what upstream released: the node-embedding matrices fix the node
count of every graph the authors built, and the denial-of-service line-level graphs
were released as "<kind>_compressed_graphs.gpickle copy" files (exact content check).
"""
import contextlib
import hashlib
import io
import json
import os
import pickle
import sys
from collections import Counter
from pathlib import Path

from mandohgt import config, sources

SOURCE_CODE = Path("experiments/ge-sc-data/source_code")
MATRICES = SOURCE_CODE / "gesc_matrices_node_embedding"


# --------------------------------------------------------------------------- layout

def run_dir(work=None):
    return Path(work or config.WORK) / "run"


def prepare_run_dir(work=None):
    """Create <work>/run: compiler links (authors' set only), data link, source mirrors."""
    run, checkout, store = run_dir(work), sources.checkout_dir(work), sources.solc_dir(work)
    artifacts = run / ".solc-select" / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    wanted = {f"solc-{v}" for v in config.AUTHORS_COMPILERS}
    for link in artifacts.iterdir():          # only links outside the set are removed, so
        if link.name not in wanted:           # concurrent builds never see a missing compiler
            link.unlink()
    for name in sorted(wanted):
        _relink(artifacts / name, store / name)
    missing = sorted(n for n in wanted if not (store / n).exists())
    if missing:
        raise RuntimeError(f"compilers missing from {store}: {missing} (run fetch)")
    _relink(run / "data", checkout / "data")
    src_root = run / SOURCE_CODE
    src_root.mkdir(parents=True, exist_ok=True)
    _relink(run / MATRICES, checkout / MATRICES)
    for category in config.CATEGORIES:
        for subset in ("curated", config.node_level_set(category),
                       config.contract_level_set(category)):
            target = src_root / category / subset
            target.mkdir(parents=True, exist_ok=True)
            for sol in sorted((checkout / SOURCE_CODE / category / subset).glob("*.sol")):
                _relink(target / sol.name, sol)
    return run


def _relink(link, target):
    """Point link at target; safe when several builds prepare the run directory at once."""
    if link.is_symlink() and os.readlink(link) == str(target):
        return
    if link.is_symlink() or link.exists():
        link.unlink()
    try:
        link.symlink_to(target)
    except FileExistsError:                   # created meanwhile by a concurrent build
        if os.readlink(link) != str(target):
            raise


@contextlib.contextmanager
def _upstream_cwd(run):
    """Import upstream modules from mandohgt/upstream with the run directory as cwd."""
    previous = os.getcwd()
    sys.path.insert(0, str(config.UPSTREAM_CODE))
    os.chdir(run)
    try:
        yield
    finally:
        os.chdir(previous)
        sys.path.remove(str(config.UPSTREAM_CODE))


# --------------------------------------------------------------------------- build

def build(categories, levels=("node", "contract"), work=None, log=print):
    """Build cfg, cg and cfg_cg graphs for each category and level; returns manifests."""
    run = prepare_run_dir(work)
    manifests = []
    with _upstream_cwd(run):
        import networkx as nx
        from process_graphs import call_graph_generator as cg_gen
        from process_graphs import combination_call_graph_and_control_flow_graph_helper as comb
        from process_graphs import control_flow_graph_generator as cfg_gen
        checkout = sources.checkout_dir(work)
        for category in categories:
            for level in levels:
                subset = (config.node_level_set if level == "node" else
                          config.contract_level_set)(category)
                out = SOURCE_CODE / category / subset
                contracts = sorted(str(out / f.name) for f in out.glob("*.sol"))
                labels = cfg_gen.merge_data_from_vulnerabilities_json_files(
                    [str(checkout / f) for f in config.label_files(category)])
                log(f"{category} {level}: {len(contracts)} contracts")
                record = io.StringIO()
                with contextlib.redirect_stdout(record), contextlib.redirect_stderr(record):
                    cfg_gen.compress_full_smart_contracts(
                        contracts, None, str(out / "cfg_compressed_graphs.gpickle"),
                        vulnerabilities=labels)
                    cg_gen.compress_full_smart_contracts(
                        contracts, str(out / "cg_compressed_graphs.gpickle"),
                        vulnerabilities=labels)
                (out / "build.log").write_text(record.getvalue())
                cfg = nx.read_gpickle(out / "cfg_compressed_graphs.gpickle")
                cg = nx.read_gpickle(out / "cg_compressed_graphs.gpickle")
                mapping = comb.mapping_cfg_and_cg_node_labels(cfg, cg)
                merged = comb.add_new_cfg_edges_from_call_graph(cfg, mapping, cg)
                comb.update_cfg_node_types_by_call_graph_node_types(merged, mapping)
                nx.write_gpickle(merged, out / "cfg_cg_compressed_graphs.gpickle")
                manifest = _manifest(category, level, out, contracts, nx)
                if level == "contract":
                    (out / "graph_labels.json").write_text(
                        json.dumps(contract_labels(category, work), indent=2))
                (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
                manifests.append(manifest)
                log(f"  compiled {manifest['compiled']}/{manifest['contracts']}, "
                    + ", ".join(f"{k} {v['nodes']} nodes" for k, v in manifest["graphs"].items()))
    return manifests


def _manifest(category, level, out, contracts, nx):
    graphs, compiled = {}, set()
    for kind in config.GRAPH_KINDS:
        path = out / f"{kind}_compressed_graphs.gpickle"
        g = nx.read_gpickle(path)
        files = {d["source_file"] for _, d in g.nodes(data=True)}
        compiled |= files
        graphs[kind] = {"nodes": g.number_of_nodes(), "edges": g.number_of_edges(),
                        "labeled_nodes": sum(1 for _, d in g.nodes(data=True)
                                             if d.get("node_info_vulnerabilities")),
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    names = [Path(c).name for c in contracts]
    return {"category": category, "level": level, "set": out.name,
            "upstream_commit": config.UPSTREAM_COMMIT,
            "compilers": list(config.AUTHORS_COMPILERS), "label_files": list(config.label_files(category)),
            "contracts": len(names), "compiled": len(compiled),
            "not_compiled": sorted(set(names) - compiled), "graphs": graphs}


def contract_labels(category, work=None):
    """Contract-level targets: 1 for the category's buggy_curated contracts, else 0."""
    root = run_dir(work) / SOURCE_CODE / category
    buggy = {p.name for p in (root / config.node_level_set(category)).glob("*.sol")}
    files = sorted(p.name for p in (root / config.contract_level_set(category)).glob("*.sol"))
    missing = buggy - set(files)
    if missing:
        raise RuntimeError(f"{category}: buggy contracts absent from the contract-level set: "
                           f"{sorted(missing)[:5]}")
    return [{"contract_name": f, "targets": int(f in buggy)} for f in files]


# --------------------------------------------------------------------------- verify

class _AllowlistUnpickler(pickle.Unpickler):
    """Upstream's pickles need only these classes; anything else is refused."""
    ALLOWED = {("numpy", "matrix"), ("numpy", "ndarray"), ("numpy", "dtype"),
               ("numpy.core.multiarray", "_reconstruct"), ("builtins", "dict"),
               ("builtins", "set"), ("builtins", "frozenset"), ("builtins", "list")}

    def find_class(self, module, name):
        if (module, name) in self.ALLOWED or module.startswith("networkx.classes"):
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"refused {module}.{name}")


def _load(path):
    with open(path, "rb") as f:
        return _AllowlistUnpickler(f).load()


def _matrix_suffix(category, level):
    return ("buggy_curated" if level == "node"
            else f"clean_{config.CATEGORIES[category]}_0")


def _canonical(graph):
    """Node and edge multisets keyed by attributes (independent of node numbering)."""
    key = {n: json.dumps({k: str(v) for k, v in sorted(d.items())}) for n, d in graph.nodes(data=True)}
    nodes = Counter(key.values())
    edges = Counter((key[u], key[v], json.dumps({k: str(x) for k, x in sorted(d.items())}))
                    for u, v, d in graph.edges(data=True))
    return nodes, edges


def verify(categories, levels=("node", "contract"), work=None, log=print):
    """Check every built graph against upstream's released evidence; returns failures."""
    run = run_dir(work)
    failures = []
    mismatched = sources.vendored_code_matches()
    if mismatched:
        failures.append(f"vendored code differs from {config.UPSTREAM_COMMIT[:12]}: {mismatched}")
    for category in categories:
        for level in levels:
            subset = (config.node_level_set if level == "node" else
                      config.contract_level_set)(category)
            out = run / SOURCE_CODE / category / subset
            checked = []
            for kind in config.GRAPH_KINDS:
                graph = _load(out / f"{kind}_compressed_graphs.gpickle")
                n = graph.number_of_nodes()
                for feat in ("gae", "line", "node2vec"):
                    matrix = run / MATRICES / (f"matrix_{feat}_dim128_of_core_graph_of_{category}_"
                                               f"{kind}_{_matrix_suffix(category, level)}.pkl")
                    if not matrix.exists():
                        continue
                    rows = _load(matrix).shape[0]
                    checked.append(f"{kind}/{feat}")
                    if rows != n:
                        failures.append(f"{category} {level} {kind}: {n} nodes, "
                                        f"authors' {feat} matrix has {rows}")
                reference = sources.checkout_dir(work) / SOURCE_CODE / category / subset / \
                    f"{kind}_compressed_graphs.gpickle copy"
                if reference.exists():
                    checked.append(f"{kind}/exact")
                    if _canonical(_load(reference)) != _canonical(graph):
                        failures.append(f"{category} {level} {kind}: content differs from "
                                        "the authors' released graph")
            log(f"{category} {level}: checked {len(checked)} ({', '.join(checked) or 'no reference'})")
    return failures
