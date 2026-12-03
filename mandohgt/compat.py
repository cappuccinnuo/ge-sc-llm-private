"""Running upstream's training code on newer stacks, without modifying it.

The RTX 5080 needs CUDA >= 12.8, so it trains in NVIDIA's DGL image (Python 3.12,
PyTorch 2.x, DGL 2.x, networkx 3), while the graphs are still built in the faithful
environment (Python 3.7/3.8, Slither 0.8.0, networkx 2.x): see docs/migration_5080.md.

Each patch fills in only what the running stack lacks, so on the faithful stack
``install`` changes nothing. ``applied()`` lists what was patched; ``training`` records
it with the software stack of every run.

* networkx >= 3 removed ``read_gpickle`` / ``write_gpickle``. Upstream reads every graph
  with ``nx.read_gpickle``; the replacement is the plain pickle load those functions
  wrapped (graphs pickled by networkx 2.x load unchanged in networkx 3: same nodes,
  edges and attributes; tests/mandohgt/test_compat.py).
"""
import pickle

_APPLIED = []


def install():
    """Apply every patch the running stack needs (idempotent)."""
    _networkx_gpickle()


def applied():
    return list(_APPLIED)


def _networkx_gpickle():
    import networkx as nx
    if hasattr(nx, "read_gpickle") or "networkx.read_gpickle" in _APPLIED:
        return

    def read_gpickle(path):
        with open(path, "rb") as handle:
            return pickle.load(handle)

    def write_gpickle(graph, path, protocol=pickle.HIGHEST_PROTOCOL):
        with open(path, "wb") as handle:
            pickle.dump(graph, handle, protocol)

    nx.read_gpickle, nx.write_gpickle = read_gpickle, write_gpickle
    _APPLIED.append("networkx.read_gpickle")
