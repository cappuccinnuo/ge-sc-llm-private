"""One new model, vocabulary and optimizer per outer fold."""
import hashlib
import math
import time

import torch
from torch.nn import functional as F

from baselines.common.inputs import digest
from . import graphs, model
from .protocol import PAPER


def _number(graph, vocab, training):
    """Allocate IDs only while encoding training examples. Zero is unknown."""
    nodes, relations = vocab

    def number(table, token):
        return table.setdefault(token, len(table) + 1) if training else table.get(token, 0)

    for fn in graph["functions"]:
        fn["nodes"] = [number(nodes, t) for t in fn["nodes"]]
        for edge in fn["edges"]:
            edge[2] = number(relations, edge[2])
    return model.prepare_graph(graph)


def _hash(module):
    h = hashlib.sha256()
    for name, param in module.named_parameters():
        h.update(name.encode())
        h.update(param.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def _batches(items):
    size = PAPER["batch_size"]
    for i in range(0, len(items), size):
        yield items[i:i+size]


def fit(work, index, targets, heldout, *, device, seed, epochs, tag, block_nodes=None):
    """The only label argument is the training map supplied by the parent."""
    if (not targets or not heldout or set(targets).intersection(heldout)
            or set(index) != set(targets).union(heldout) or len(heldout) != len(set(heldout))):
        raise ValueError("invalid fold membership")
    if (model.LAYERS, model.HEADS, model.DROPOUT) != (
            PAPER["egcn_layers"], PAPER["attention_heads"], PAPER["dropout"]):
        raise RuntimeError("model differs from Table 3")
    start = time.monotonic()
    train = sorted(n for n in targets if index[n]["status"] == "ok")
    if {targets[n] for n in train} != {0, 1} or epochs < 1:
        raise ValueError("training requires both classes and at least one epoch")
    # Keep IDs independent of names and labels. Fix a seeded permutation,
    # avoiding category-directory order with the release's shuffle=False.
    order = sorted(train, key=lambda n: index[n]["sha256"])
    vocab = ({}, {})
    cache = {n: _number(graphs.load(work, index[n]), vocab, True) for n in order}
    gen = torch.Generator().manual_seed(seed)
    order = [order[i] for i in torch.randperm(len(train), generator=gen).tolist()]
    torch.manual_seed(seed)
    net = model.MRNGCN(*(len(v) + 1 for v in vocab)).to(device)
    initial = _hash(net.convs)
    opt = torch.optim.SGD(net.parameters(), lr=PAPER["learning_rate"], momentum=PAPER["momentum"])
    batches = [(names, torch.tensor([targets[n] for n in names], device=device))
               for names in _batches(order)]
    print("MRN_TRAIN", tag, "train", len(train), "batches", len(batches), "device", device,
          "epochs", epochs, "block_nodes", block_nodes or "auto", flush=True)
    net.train()
    for epoch in range(1, epochs + 1):
        total = torch.zeros((), device=device)
        for i, (names, y) in enumerate(batches):
            opt.zero_grad(set_to_none=True)
            batch = model.pack([cache[n] for n in names], device, block_nodes=block_nodes)
            loss = F.cross_entropy(net(batch), y)
            loss.backward()
            if epoch == 1 and i == 0:
                missing = [k for k, v in net.named_parameters() if v.grad is None]
                if missing:
                    raise RuntimeError(f"disconnected parameters {missing}")
            opt.step()
            total += loss.detach() * len(names)
            del batch, loss
        avg = float(total) / len(train)
        if not math.isfinite(avg):
            raise FloatingPointError(f"nonfinite loss at {tag} epoch {epoch}")
        if epoch == 1 or epoch % 5 == 0 or epoch == epochs:
            print(f"MRN_EPOCH {tag} {epoch}/{epochs} train_loss={avg:.7g} "
                  f"seconds={time.monotonic()-start:.2f}", flush=True)
    del cache, opt
    updated = _hash(net.convs)
    if updated == initial:
        raise RuntimeError("no edge convolution weights changed")
    audit = dict(fit_ids_sha256=digest(train), fit_files=len(train), epochs=epochs,
                 optimizer_steps=epochs * len(batches), vocab_sha256=digest(vocab),
                 vocab_sizes=[len(v) for v in vocab], initial_egcn_sha256=initial,
                 final_egcn_sha256=updated, model_sha256=_hash(net), block_nodes=block_nodes)
    net.eval()
    predictions = {}
    with torch.inference_mode():
        for names in _batches([n for n in heldout if index[n]["status"] == "ok"]):
            items = [_number(graphs.load(work, index[n]), vocab, False) for n in names]
            batch = model.pack(items, device, block_nodes=block_nodes)
            p = net(batch).softmax(dim=1)[:, 1].cpu().tolist()
            predictions.update(zip(names, p, strict=True))
    return predictions, audit
