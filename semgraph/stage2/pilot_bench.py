"""Read-only speed and numerical checks on the first inner training split.

No test-set access for timing or batch selection. No predictions or fold results
are published. All GPU timings include synchronization on the selected device.
"""
import argparse
import gc
import statistics
import time

import torch
from torch.nn import functional as F

from semgraph.stage2 import data as D
from semgraph.stage2 import device, features, train
from semgraph.stage2.packed import Plan


def sync(dev):
    if torch.device(dev).type == "cuda":
        torch.cuda.synchronize(dev)


def compare(session, files):
    """Compare the same model, induced subgraph and BCE gradient, without dropout."""
    torch.manual_seed(1)
    model = train.build_model(session, session.spec).eval()
    g = session.subgraph(files)
    plan = g._stage2_plan
    pos = torch.cat([g.nodes[nt].data["pos"] for nt in g.ntypes])
    keep = session.scored[pos].nonzero(as_tuple=True)[0]
    y = session.label[pos[keep]]

    def step():
        model.zero_grad(set_to_none=True)
        out = model(g)
        scores = torch.cat([out[nt]["s"] for nt in g.ntypes])
        F.binary_cross_entropy_with_logits(scores.index_select(0, keep), y).backward()
        return scores.detach()

    def timed():
        step()  # warm up
        sync(session.device)
        t = time.perf_counter()
        scores = step()
        sync(session.device)
        seconds = time.perf_counter() - t
        grads = torch.cat([(p.grad if p.grad is not None else torch.zeros_like(p)).flatten()
                           for p in model.parameters()])
        return scores, grads, seconds

    try:
        g._stage2_plan = None
        s0, g0, t0 = timed()
    finally:
        g._stage2_plan = plan
    s1, g1, t1 = timed()
    torch.testing.assert_close(s1, s0, atol=2e-5, rtol=1e-4)
    torch.testing.assert_close(g1, g0, atol=2e-5, rtol=1e-4)
    gap = (g1 - g0).norm() / g0.norm().clamp_min(1e-8)
    if not torch.isfinite(gap) or gap > 1e-4:
        raise RuntimeError(f"Gradient mismatch: relative L2 {float(gap):.3g}")
    print(f"PARITY_OK {session.spec['name']} files={len(files)} nodes={pos.numel()} "
          f"logit_abs_max={float((s1-s0).abs().max()):.3g} grad_rel_l2={float(gap):.3g} "
          f"dgl_step_ms={1000*t0:.2f} packed_step_ms={1000*t1:.2f} step_ratio={t0/t1:.2f}x",
          flush=True)


def benchmark(data, files, arm, dev, sizes):
    spec = dict(train.arm_spec(arm), engine="packed-v1")
    print(f"CHECK {arm} inner_train={len(files)}", flush=True)
    session = train.Session(data, spec, dev, train_files=files)
    compare(session, files[:16])
    cuda = torch.device(dev).type == "cuda"
    for size in sizes:
        session._batches.clear()
        gc.collect()
        if cuda:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats(dev)
        print(f"PROBE {arm} batch={size}", flush=True)
        try:
            model, audit = train.train_model(session, spec, files, 1, size, probe_epochs=3)
            del model
        except torch.cuda.OutOfMemoryError:
            if not cuda or size == sizes[0]:
                raise
            print(f"OOM {arm} batch={size}, skipping this size", flush=True)
            continue
        times = audit["probe_seconds"]
        rate = statistics.mean(times[1:])
        peak = f"peak_allocated_GiB={torch.cuda.max_memory_allocated(dev)/2**30:.2f}" if cuda else "cpu"
        print(f"BENCH {arm} batch={size} first_s={times[0]:.3f} steady_s_per_epoch={rate:.3f} "
              f"inner_50_est_min={(times[0]+49*rate)/60:.2f} {peak}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work-line", required=True)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--batches", nargs="+", type=int, default=[16, 64])
    args = ap.parse_args()
    if min(args.batches) < 1:
        ap.error("Batch sizes must be positive")
    dev = device.resolve(args.device, graph=True)
    category = "denial_of_service"
    doc, folds = D.folds(category, "node")
    data = D.CategoryData(features.store_dir(args.work_line, "V2s", category, "node"), category, "node")
    if set(data.files) != set(doc["files"]):
        raise RuntimeError("Store and official file split differ")
    files, _ = train.inner_split(folds, 0, folds[0][0])
    for arm in ("P0", "P1"):
        benchmark(data, files, arm, dev, args.batches)
    print("BENCH_DONE no pilot results written, no job queued")


if __name__ == "__main__":
    main()
