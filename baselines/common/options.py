"""Consistent fold selection for inspection and benchmark commands."""
import json
from pathlib import Path

from .inputs import BUILTIN_PROTOCOLS, DEFAULT_PROTOCOL, Benchmark


def add_splits(parser):
    parser.add_argument("--protocol", default=DEFAULT_PROTOCOL,
                        help=", ".join(BUILTIN_PROTOCOLS) + " or a custom name with --fold-map")
    parser.add_argument("--fold-map", type=Path, help="JSON object from origin to fold 0..4")


def _unique(pairs):
    mapping = dict(pairs)
    if len(mapping) != len(pairs):
        raise ValueError("duplicate origin in --fold-map")
    return mapping


def benchmark(args, dataset=None):
    mapping = None
    if args.fold_map is not None:
        mapping = json.loads(args.fold_map.read_text(encoding="utf-8"), object_pairs_hook=_unique)
        if not isinstance(mapping, dict) or args.dataset == "ALL":
            raise ValueError("--fold-map requires one dataset and a JSON object")
    return Benchmark(dataset or args.dataset, protocol=args.protocol, fold_by_origin=mapping)
