"""Independently rebuild the masks from the pinned MANDO and SmartBugs research artifacts."""
import csv
import hashlib
import io
import json
import pickletools
import time
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

ARCHIVE = Path(__file__).with_suffix(".json")
ORIGIN = "https://raw.githubusercontent.com"
ALIASES = {"unchecked_low_level_calls": "unchecked_low_calls", "denial_of_service": "denial_service"}


def read_blob(url, oid, mirror):
    if mirror is not None:
        raw = (mirror / oid).read_bytes()
    else:
        for retry in range(3):
            try:
                with urlopen(url, timeout=45) as stream:
                    raw = stream.read(10_000_000)
                break
            except OSError:
                if retry == 2:
                    raise
                time.sleep(2 ** retry)
    # Git blob identity, checked before parsing any input.
    header = f"blob {len(raw)}\0".encode()
    if hashlib.sha1(header + raw).hexdigest() != oid:
        raise ValueError(f"Git blob mismatch for {url}")
    return raw


def graph_nodes(raw):
    """Read only primitive data from the pinned graphs. Never unpickle or import their classes."""
    stack, marks, memo = [], [], []
    for op, arg, _ in pickletools.genops(raw):
        name = op.name
        if name in ("PROTO", "FRAME"):
            continue
        if name in ("SHORT_BINUNICODE", "BINUNICODE", "BININT1", "BININT2", "NONE"):
            stack.append(arg)
        elif name == "MARK":
            marks.append(len(stack))
        elif name == "MEMOIZE":
            memo.append(stack[-1])
        elif name in ("BINGET", "LONG_BINGET"):
            stack.append(memo[arg])
        elif name == "EMPTY_DICT":
            stack.append({})
        elif name == "EMPTY_LIST":
            stack.append([])
        elif name == "EMPTY_TUPLE":
            stack.append(())
        elif name == "SETITEM":
            value, key = stack.pop(), stack.pop()
            stack[-1][key] = value
        elif name in ("SETITEMS", "APPENDS"):
            start = marks.pop()
            items = stack[start:]
            del stack[start:]
            if name == "APPENDS":
                stack[-1].extend(items)
            else:
                stack[-1].update(zip(items[::2], items[1::2]))
        elif name == "APPEND":
            value = stack.pop()
            stack[-1].append(value)
        elif name == "STACK_GLOBAL":
            stack[-2:] = [None]  # discard module and class name
        elif name == "NEWOBJ":
            stack[-2:] = [{}]    # inert attribute dictionary
        elif name == "BUILD":
            attrs = stack.pop()
            stack[-1].update(attrs)
        elif name == "STOP":
            return stack[0]["_node"].values()
        else:
            raise ValueError(f"Unexpected archive opcode {name}")
    raise ValueError("Incomplete archive")


def categories(raw):
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    header = next(rows)
    mapping = {}
    for row in rows:
        for mark in ("TRUE", "MAYBE"):
            if mark in row:
                mapping[row[1]] = header[row.index(mark)]
                break
    return mapping


def project(nodes, reports, mapping, category):
    """Reconstruct two node masks using identical locations with and without a type check."""
    files, locations = {}, {}
    checks = Counter()
    for name, report in reports.items():
        hits, typed = set(), set()
        if report is not None:
            for finding in report["analysis"]:
                check = finding["check"].strip()
                kind = mapping.get(check)
                if kind in (None, "Ignore"):
                    continue
                lines = finding["elements"][0].get("source_mapping", {}).get("lines", [])
                hits.update(lines)
                checks[(check, kind)] += 1
                if kind == ALIASES.get(category, category):
                    typed.update(lines)
        locations[name] = (hits, typed)
        files[name] = {"nodes": 0, "gold": [], "alert": [], "typed": []}
    for node in nodes:
        name = node["source_file"].split("/")[-1]
        if name not in files:
            continue
        row = files[name]
        idx = row["nodes"]
        row["nodes"] += 1
        if node["node_info_vulnerabilities"] is not None:
            row["gold"].append(idx)
        lines = node["node_source_code_lines"]
        for key, flagged in zip(("alert", "typed"), locations[name]):
            if not flagged.isdisjoint(lines):
                row[key].append(idx)
    if any(row["nodes"] == 0 for row in files.values()):
        raise ValueError(f"Missing archived nodes in {category}")
    return files, checks


def score(files, field="alert"):
    """Local ordinals are valid within one file only. Pool counts before computing F1."""
    tp = fp = fn = tn = 0
    for row in files.values():
        n = row["nodes"]
        gold, alert, typed = (set(row[k]) for k in ("gold", "alert", "typed"))
        if n <= 0 or not typed <= alert or not (gold | alert) <= set(range(n)):
            raise ValueError("Inconsistent archived node masks")
        predicted = {"alert": alert, "typed": typed}[field]
        tp += len(gold & predicted)
        fp += len(predicted - gold)
        fn += len(gold - predicted)
        tn += n - len(gold | predicted)
    buggy = 2 * tp / (2 * tp + fp + fn)
    clean = 2 * tn / (2 * tn + fp + fn)
    return tp, fp, fn, tn, 100 * buggy, 50 * (buggy + clean)


def read_masks():
    """Load node populations and labels without any tool predictions."""
    rows = json.loads(ARCHIVE.read_bytes())["population"]
    for files in rows.values():
        for row in files.values():
            row.update(alert=[], typed=[])
    return rows
