"""A small synthetic feature store (two levels) with B2R-like rows and five folds."""
import json
from pathlib import Path

import numpy as np

from semgraph.stage2 import edges as R
from semgraph.stage2 import n1 as N1

TYPES = ("CONTRACT_FUNCTION", "ENTRY_POINT", "EXPRESSION", "IF", "BEGIN_LOOP")
SOURCES = ("SolidiFI", "DAppSCAN", "LLMAV")
N2_DIM = 8


def rows(n_pos=20):
    out = {}
    for i in range(n_pos):
        src = SOURCES[i % 3]
        out[f"p{i}.sol"] = {"name": f"p{i}.sol", "source": src, "family": src, "split_group": f"g{i // 2}",
                            "target": 1, "line_eligible": i != 0, "pairs_with": None}
        out[f"n{i}.sol"] = {"name": f"n{i}.sol", "source": src + "-clean", "family": src,
                            "split_group": f"h{i}", "target": 0, "line_eligible": False, "pairs_with": src}
    return out


def folds(files, k=5):
    files = sorted(files)
    held = [files[i::k] for i in range(k)]
    return [(sorted(set(files) - set(h)), sorted(h)) for h in held]


def store(folder, files, b2r, seed=0, with_n2=True):
    rng = np.random.default_rng(seed)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    nodes, n1, n1m, src, dst, et, attr, am = [], [], [], [], [], [], [], []
    edge_types = ["next", "ddep", "sread"]
    for f in files:
        positive = b2r[f]["target"] == 1
        start = len(nodes)
        n = 12
        for j in range(n):
            t = TYPES[j % len(TYPES)]
            label = int(positive and (t == "BEGIN_LOOP" or rng.random() < 0.05))
            nodes.append({"id": len(nodes), "file": f, "type": t, "kind": "function" if t == "CONTRACT_FUNCTION"
                          else "statement", "label": label, "scored": 1, "lines": [j], "unit": None, "span": None,
                          "n1_source": "extract", "key": f"{f}|{j}", "group": f"{f}|{t}|{j}"})
            bits = (rng.random(len(N1.BITS)) < 0.1).astype(np.uint8)
            bits[0] = label                                  # an informative bit
            n1.append(bits)
            n1m.append(np.ones(len(N1.GROUPS), np.uint8))
        state = len(nodes)
        nodes.append({"id": state, "file": f, "type": "STATE_VAR", "kind": "state", "label": 0, "scored": 0,
                      "lines": [], "unit": None, "span": None, "n1_source": "extract", "key": f"{f}|state",
                      "group": None})
        n1.append(np.zeros(len(N1.BITS), np.uint8))
        n1m.append(np.zeros(len(N1.GROUPS), np.uint8))
        for j in range(n - 1):
            src.append(start + j), dst.append(start + j + 1), et.append(0)
        for j in range(4):
            a, b = rng.integers(start, start + n, 2)
            if a != b:
                src.append(int(a)), dst.append(int(b)), et.append(1)
        src.append(state), dst.append(start + 4), et.append(2)
    n_ddep = 0
    for t in et:
        write = "partial" if n_ddep % 2 else "whole"
        vec, mask = R.encode({"var_type": {"integer"}, "write": {write}} if t == 1 else None)
        n_ddep += int(t == 1)
        attr.append(vec)
        am.append(mask)
    np.save(folder / "n1.npy", np.array(n1, np.uint8))
    np.save(folder / "n1_mask.npy", np.array(n1m, np.uint8))
    np.savez(folder / "edges.npz", src=np.array(src), dst=np.array(dst), type=np.array(et),
             attr=np.array(attr, np.uint8), attr_mask=np.array(am, np.uint8))
    (folder / "nodes.json").write_text(json.dumps(nodes))
    (folder / "units.jsonl").write_text("")
    manifest = {"version": "stage2-store-v1", "n1": N1.VERSION, "edges": R.VERSION, "normalize": "normalize-v1",
                "graph_sha256": "synthetic", "variant": "V2s", "level": "synthetic", "edge_types": edge_types,
                "n1_bits": [b for b, _ in N1.BITS], "n1_groups": list(N1.GROUPS)}
    if with_n2:
        labels = np.array([r["label"] for r in nodes], np.float32)
        n2 = rng.normal(size=(len(nodes), N2_DIM)).astype(np.float16)
        n2[:, 0] += labels.astype(np.float16)
        np.save(folder / "n2.npy", n2)
        np.save(folder / "n2_mask.npy", np.array([r["scored"] for r in nodes], np.uint8))
        manifest["n2"] = {"context": {"version": "n2-v1", "mode": "context", "encoder": "synthetic"}}
    (folder / "manifest.json").write_text(json.dumps(manifest))
    return folder
