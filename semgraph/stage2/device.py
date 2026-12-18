"""Resolve one visible CUDA device per Stage 2 process, before loading any data.

Use the runtime's logical device indices so scheduler visibility and ordering
are preserved. CPU-only steps never import this module or a CUDA dependency.
"""
import re
import sys


def _graph_probe(torch, dgl, device):
    """Use the same subgraph, edge softmax and reduction kernels as the student."""
    import dgl.function as fn
    from dgl.nn.functional import edge_softmax

    graph = dgl.heterograph({("u", "rel", "v"): ([0, 1], [0, 0])}).to(device)
    sub = dgl.node_subgraph(graph, {"u": torch.arange(2, device=device),
                                    "v": torch.arange(1, device=device)})["rel"]
    sub.srcdata["x"] = torch.tensor([[2.0], [4.0]], device=device)
    sub.edata["w"] = edge_softmax(sub, torch.zeros(2, 1, device=device))
    sub.update_all(fn.u_mul_e("x", "w", "m"), fn.sum("m", "out"))
    torch.testing.assert_close(sub.dstdata["out"].cpu(), torch.tensor([[3.0]]))


def _probe(torch, dgl, index):
    """Exercise actual kernels without consuming any training random numbers."""
    torch.cuda.set_device(index)
    device = f"cuda:{index}"
    a = torch.ones(32, 32, dtype=torch.float32, device=device)
    torch.testing.assert_close((a @ a).cpu(), torch.full((32, 32), 32.0))
    if dgl is not None:
        _graph_probe(torch, dgl, device)


def _select(torch, dgl, request, log):
    count = torch.cuda.device_count()
    if count == 0:
        raise RuntimeError("No CUDA device visible to PyTorch. CPU extraction is available without a GPU. "
                           "Check CUDA_VISIBLE_DEVICES or choose --device cpu explicitly.")
    auto = request == "auto"
    indices = range(count) if auto else [0 if request == "cuda" else int(request[5:])]
    if not auto and indices[0] >= count:
        raise ValueError(f"{request} is outside the {count} visible CUDA devices")
    candidates, failures = [], []
    for i in indices:
        try:
            free, total = torch.cuda.mem_get_info(i)
            name = torch.cuda.get_device_name(i)
            major, minor = torch.cuda.get_device_capability(i)
            desc = f"cuda:{i} {name}, sm_{major}{minor}, {free / 2**30:.1f}/{total / 2**30:.1f} GiB free"
            candidates.append((-free, i, desc))
        except Exception as exc:
            failures.append(f"cuda:{i} memory query: {exc}")
    # Prefer free memory at launch, then the lowest visible index on a tie.
    for _, i, desc in sorted(candidates):
        try:
            _probe(torch, dgl, i)
        except Exception as exc:
            failures.append(f"{desc}: {exc}")
            continue
        for reason in failures:
            log("Skipped " + reason)
        log(f"Stage 2 device {desc} (FP32" + (" + DGL" if dgl is not None else "") + ")")
        return f"cuda:{i}"
    raise RuntimeError("No requested CUDA device passed the workload probe. " + " | ".join(failures))


def resolve(request="auto", *, graph=False, log=print):
    """Keep CPU explicit. Only training and the optional GPU diagnostic need DGL."""
    if request == "cpu":
        return "cpu"
    if not re.fullmatch(r"auto|cuda(?::[0-9]+)?", request):
        raise ValueError(f"Bad device {request!r}. Choose auto, cuda, cuda:N or cpu.")
    try:
        import torch
    except (ImportError, OSError) as exc:
        raise RuntimeError(f"Cannot load PyTorch in {sys.executable}: {exc}") from exc
    dgl = None
    if graph:
        try:
            import dgl
        except Exception as exc:
            raise RuntimeError(f"Cannot load DGL in {sys.executable} (torch {torch.__version__}, "
                               f"CUDA {torch.version.cuda}): {exc}. Set STAGE2_TRAIN_PREFIX to a compatible "
                               "training environment.") from exc
    return _select(torch, dgl, request, log)
