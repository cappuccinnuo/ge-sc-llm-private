"""Audit the three cached N3 pilot categories without loading model weights.

Local by default. With --publish, create one count-only JSON document on
the dedicated public audit branch. No teacher calls, model fitting, review
edits, candidate exports, or changes to the pilot gate.
"""
import argparse
import base64
from collections import Counter, defaultdict
import csv
import getpass
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
import warnings

import numpy as np

REPO = "cappuccinnuo/ge-sc-llm-private"
BRANCH = "audit/n3-phase0a-cb272af09bfe7720"
DEST = "n3-phase0a/summary.json"
API = "https://api.github.com/repos/" + REPO + "/contents/" + DEST
PILOT = "cb272af09bfe7720d4b245caf11f025456574129d621de6b555736b4d885056c"
BASE = "semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090/semgraph/stage2"
RUN = "semgraph-stage2-n3-v1"
# e146500a manifest and the original preflight log: fields, LLM-only fields.
EXPECTED = {
    "arithmetic": ("491d98a67a396556903ef6c9102737daddb5ca32a4b280f95ae91e6c9659d29d", 987, 310),
    "denial_of_service": ("f359a8f809952308dd7c8680315cc59e32ee3614fa828c84b1ffbf94bbe33402", 1004, 347),
    "front_running": ("9d89f2c754c1f6d15066af822fdd94ea657587ac709c3043ce4cac8c7a964f6e", 608, 221),
}
# Public AI-assisted verdicts at 21e7405f (items 1..34). No private mapping.
REVIEW = {
    "arithmetic": "ciscscscccisisscciscsisssiisicicci",
    "denial_of_service": "sssciiscsssccciisissiciisiscssssii",
    "front_running": "isssiicsscsiiicscssiiissssssssccic",
}
VERDICT = {"s": "supported", "c": "contradicted", "i": "indeterminate"}
# Public vocabulary only. Do not allow raw record values into a histogram.
VOCAB = {
    "role": ("amount", "scale_factor", "bound", "counter", "time_point", "account", "flag",
             "running_total", "identifier", "other"),
    "purpose": ("proportional_adjustment", "increment", "decrement", "comparison_guard",
                "authorization_check", "time_check", "value_transfer", "state_update",
                "iteration", "lookup", "other"),
    "effect": ("changes_stored_value", "gates_execution", "sends_value", "calls_external",
               "emits_record", "returned"),
}
FIELDS = tuple(VOCAB)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(obj):
    return sha(json.dumps(obj, sort_keys=True, default=str).encode())


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def preflight(root, pilot):
    for path in sorted((root / "pilot-train/runs").glob("*/preflight.json")):
        p = read(path)
        if (p.get("study") == "n3-pilot-inner-v1" and p.get("pilot") == digest(pilot)
                and p.get("input_sha256") == pilot["input_sha256"] and p.get("cache") == pilot["cache_sha256"]
                and p.get("train_folds") == [2, 3, 4] and p.get("dev_fold") == 1
                and p.get("sealed_fold") == 0 and p.get("generated") == 0 and set(p["categories"]) == set(EXPECTED)):
            return p["categories"]
    raise ValueError("Original pilot preflight.json not found under " + str(root / "pilot-train/runs"))


def selected(path, ids):
    # Keep only the 89-135 pilot requests per category, even on a 2 GB host.
    with path.open("rb") as stream:
        for line in stream:
            row = json.loads(line)
            if row["request"] in ids:
                yield row


def selected_units(path, wanted):
    # nodes.json is a flat array. Never materialize the whole graph.
    if not wanted:
        return {}
    decoder, out, buf, i = json.JSONDecoder(), {}, "", 0
    with path.open(encoding="utf-8") as src:
        while len(out) < len(wanted):
            chunk = src.read(1 << 20)
            if not chunk:
                break
            buf += chunk
            pos = 0
            while pos < len(buf):
                if buf[pos] in " \n\t\r,[]":
                    pos += 1
                    continue
                try:
                    node, end = decoder.raw_decode(buf, pos)
                except json.JSONDecodeError:
                    break  # a node crosses the next chunk boundary
                if i in wanted:
                    out[i] = node["unit"]
                i += 1
                pos = end
            buf = buf[pos:]
    check(len(out) == len(wanted), "Missing evidence nodes")
    return out


def graph(store, info, ids):
    for name in ("manifest.json", "edges.npz", "nodes.json", "n2_units.json"):
        if name == "n2_units.json" and name not in info["inputs"] and not (store / name).exists():
            continue
        check(file_sha(store / name) == info["inputs"][name], "Changed graph input " + name)
    manifest = read(store / "manifest.json")
    check(manifest["normalize"] == "normalize-v1" and manifest["variant"] == "V2s"
          and manifest["level"] == "contract" and manifest["graph_sha256"] == info["attrition"]["store_graph_sha256"],
          "Unexpected feature store")
    # A two-hop path is a shared neighbour. Only its endpoints need adjacency sets.
    adj = {i: set() for i in ids}
    n = manifest["coverage"]["nodes"]
    check(ids and min(ids) >= 0 and max(ids) < n, "Evidence nodes out of range")
    keep = np.zeros(n, dtype=bool)
    keep[list(ids)] = True
    with np.load(store / "edges.npz", allow_pickle=False) as arr:
        src, dst = arr["src"], arr["dst"]
        for u, v in ((src, dst), (dst, src)):
            mask = keep[u]
            for a, b in zip(u[mask], v[mask]):
                adj[int(a)].add(int(b))
    single = set(read(store / "n2_units.json")["single_window_units"]) if "n2_units.json" in info["inputs"] else set()
    units = selected_units(store / "nodes.json", ids) if single else {}
    return adj, units, single


def visibility(a, evidence, adj, units, windows):
    far = [e for e in evidence if a != e and e not in adj[a] and adj[a].isdisjoint(adj[e])]
    if not far:
        return "graph"
    u = units.get(a)
    if u is not None and u in windows and all(units[e] == u for e in far):
        return "n2"
    return "unavailable"


def extract(rows, producer, refs, expected, view):
    # Same visibility, value merging and masking as teacher/targets.py at 943aba6f.
    values, uses, hidden, seen = defaultdict(set), defaultdict(set), set(), set()
    raw, visible, audit = {}, {}, Counter()
    for row in rows:
        r = row["request"]
        anchor, operand = row["use"]
        use = (r, anchor, operand)
        check(row["producer"] == producer and use in expected and use not in seen, "Unpaired or duplicate use")
        seen.add(use)
        audit["uses"] += 1
        rec = row["record"]
        if rec is None:
            audit["abstained_or_rejected"] += 1
            continue
        check((rec["anchor"], rec["operand"]) == (anchor, operand), "Wrong operand")
        a = refs[r][anchor]
        for field, obj in rec["fields"].items():
            check(field in FIELDS, "Unknown field")
            v = obj["value"]
            if v == "unknown":
                audit[field + ":unknown"] += 1
                continue
            key = a, field
            unit = use + (field,)
            if field == "effect":
                check(isinstance(v, list) and v and all(x in VOCAB[field] for x in v), "Invalid effect")
                v = tuple(v)
            else:
                check(v in VOCAB[field], "Unexpected categorical value")
            raw[unit] = v
            vis = visibility(a, [refs[r][x] for x in obj["evidence"]], *view)
            audit[field + ":" + vis] += 1
            if vis == "unavailable":
                hidden.add(key)
                continue
            visible[unit] = v
            values[key].add(v)
            uses[key].add((r, operand))
    check(seen == expected, "Missing uses")
    ambiguous = {k for k, vs in values.items() if len(vs) > 1}
    for _, field in ambiguous:
        audit[field + ":ambiguous_masked"] += 1
    kept = {k: next(iter(vs)) for k, vs in values.items() if len(vs) == 1}
    audit["targets"] = len(kept)
    return dict(raw=raw, visible=visible, kept=kept, uses=uses, hidden=hidden, ambiguous=ambiguous, audit=dict(audit))


def classify(k, rule, llm):
    if k in rule["ambiguous"]:
        return "rule_conflict"
    if k not in rule["kept"]:
        return "rule_invisible" if k in rule["hidden"] else "rule_missing"
    if not (rule["uses"][k] & llm["uses"][k]):
        return "different_operand"
    return "agree" if rule["kept"][k] == llm["kept"][k] else "disagree"


def counts(rule, llm, refs, requests, folder, sheet, verdicts, info):
    for name, obj in (("llm", llm), ("rule", rule)):
        check(obj["audit"] == info["attrition"][name], "Mismatch with original preflight: " + name)
    r, l = rule["kept"], llm["kept"]
    groups = {k: classify(k, rule, llm) for k in l}
    totals = Counter(groups.values())
    same = totals["agree"] + totals["disagree"]
    overlap = info["attrition"]["intersection"]
    check(same == overlap["fields"] and totals["different_operand"] == overlap["different_use"]
          and (totals["agree"] / same if same else None) == overlap["agreement"]
          and len(l.keys() - r.keys()) == info["attrition"]["llm_only_fields"]
          and len(l) == info["coverage"]["entries"], "Target overlap mismatch")
    files = {refs[rid][u["anchor"]]: req["file"] for rid, req in requests.items() for u in req["uses"]}
    extra = l.keys() - r.keys()
    result = {"uses": llm["audit"]["uses"], "retained_llm": len(l), "retained_rule": len(r),
              "llm_only": len(extra), "llm_only_nodes": len({n for n, f in extra}),
              "llm_only_files": len({files[n] for n, f in extra}), "fields": {}}
    for field in FIELDS:
        stats = dict(Counter(group for (_, f), group in groups.items() if f == field))
        stats["rule_only"] = sum(f == field for _, f in r.keys() - l.keys())
        hist = Counter()
        for k in extra:
            if k[1] == field:
                hist["+".join(l[k]) if field == "effect" else l[k]] += 1
        stats["llm_only_values"] = dict(hist)
        for stage in ("raw", "visible"):
            x, y = ({k: v for k, v in obj[stage].items() if k[-1] == field} for obj in (rule, llm))
            stats[stage + "_uses"] = dict(llm_only=len(y.keys() - x.keys()), rule_only=len(x.keys() - y.keys()),
                shared=len(x.keys() & y.keys()), agree=sum(x[k] == y[k] for k in x.keys() & y.keys()))
        result["fields"][field] = stats
    # Link the pinned, published G4 votes locally. Never export the key or sample rows.
    mapping = read(folder / "audit-key.json")
    with (folder / "audit-sample.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    items = {row["item"]: {k: v for k, v in row.items() if k not in ("verdict", "note")} for row in rows}
    check(len(rows) == len(items) == len(verdicts) and digest([mapping, items]) == sheet, "Different G4 sheet")
    table = defaultdict(Counter)
    for i, code in enumerate(verdicts, 1):
        item = items[str(i)]
        m = mapping[str(i)]
        rid = m["request"]
        anchor, op = m["use"]
        field = item["field"]
        unit = (rid, anchor, op, field)
        k = refs[rid][anchor], field
        check(m["producer"] == "llm" and unit in llm["raw"] and field in FIELDS, "G4 linking failed")
        value = json.loads(item["value"])
        check((tuple(value) if field == "effect" else value) == llm["raw"][unit], "Changed review value")
        group = "llm_invisible" if unit not in llm["visible"] else groups.get(k, "llm_conflict")
        table[group][VERDICT[code]] += 1
    result["g4_samples"] = dict(table)
    return result


def category(home, c, pilot, info):
    root = home / BASE
    folder = root / "teacher/V2s" / c
    store = root / "features/V2s" / (c + "-contract")
    checksum, n, extra = EXPECTED[c]
    llm_path = folder / "records-llm.jsonl"
    check(file_sha(llm_path) == checksum, c + ": normalized responses differ from the pilot")
    ids = set(pilot["requests"][c])
    requests = {}
    for req in selected(folder / "requests.jsonl", ids):
        check(req["request"] not in requests, "Repeated request")
        requests[req["request"]] = req
    check(requests.keys() == ids and len(ids) == info["requests"], "Pilot membership mismatch")
    refs = {r: {s["id"]: s["node"] for name in ("statements", "related", "declarations") for s in req[name]}
            for r, req in requests.items()}
    expected = {(r, u["anchor"], u["operand"]) for r, req in requests.items() for u in req["uses"]}
    check(len(expected) == info["uses"] and all(refs[r][u["anchor"]] == u["anchor_node"]
          for r, req in requests.items() for u in req["uses"]), "Mismatched pilot uses")
    view = graph(store, info, {v for mapping in refs.values() for v in mapping.values()})
    rule = extract(selected(folder / "records-rule.jsonl", ids), "rule", refs, expected, view)
    llm = extract(selected(llm_path, ids), "llm", refs, expected, view)
    result = counts(rule, llm, refs, requests, folder, pilot["sheets"][c], REVIEW[c], info)
    check((result["retained_llm"], result["llm_only"]) == (n, extra), c + ": different pilot totals")
    print("PHASE0A_CHECK", c, "fields", n, "llm_only", extra, flush=True)
    return result


def audit(home):
    path = home / BASE / "teacher/V2s/n3-pilot.json"
    check(file_sha(path) == PILOT, "Different N3 pilot")
    pilot = read(path)
    meta = preflight(home / RUN, pilot)
    cats = {c: category(home, c, pilot, meta[c]) for c in EXPECTED}
    tally = Counter()
    for summary in cats.values():
        for row in summary["g4_samples"].values():
            tally.update(row)
    check(tally == {"supported": 45, "contradicted": 26, "indeterminate": 31}, "G4 tally mismatch")
    return (json.dumps({"format": "n3-phase0a-v1", "pilot_sha256": PILOT, "categories": cats,
                        "review": "AI-assisted G4 at 21e7405f", "generated": 0, "fits": 0},
                       indent=1, sort_keys=True) + "\n").encode()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def github(token, payload=None, ref=BRANCH):
    headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
               "Cache-Control": "no-cache", "Content-Type": "application/json"}
    if payload is None:
        req = Request(API + "?" + urlencode({"ref": ref}), headers=headers)
    else:
        # No sha: GitHub refuses to replace any file already at this path.
        body = json.dumps({"branch": BRANCH, "message": "Record aggregate N3 phase 0a counts",
                           "content": base64.b64encode(payload).decode()}).encode()
        req = Request(API, data=body, method="PUT", headers=headers)
    try:
        with build_opener(NoRedirect()).open(req, timeout=45) as response:
            obj = json.load(response)
    except HTTPError as exc:
        if payload is None and exc.code == 404:
            return None
        raise
    return obj["commit"]["sha"] if payload is not None else base64.b64decode(obj["content"])


def publish(payload, token):
    pin = None
    for attempt in range(4):
        try:
            existing = github(token, ref=pin or BRANCH)
            if existing is None and not pin:
                pin = github(token, payload)
                existing = github(token, ref=pin)
            if existing is not None:
                check(existing == payload, "Remote counts differ. No overwrite.")
                cats = json.loads(payload)["categories"].values()
                print("PHASE0A_UPLOAD_OK", "fields=" + str(sum(c["retained_llm"] for c in cats)),
                      "llm_only=" + str(sum(c["llm_only"] for c in cats)), sha(payload))
                return
        except HTTPError as e:
            if e.code not in (408, 409, 422, 429, 500, 502, 503, 504):
                raise
        except (URLError, TimeoutError, ConnectionError):
            pass
        if attempt < 3:
            print("PHASE0A_RETRY", attempt + 1, flush=True)
            time.sleep(2 ** (attempt + 1))
    raise RuntimeError("No verified upload. Run the same command again.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Publish counts only to " + BRANCH)
    args = parser.parse_args()
    home = Path(os.environ.get("B2R_HOME", "/root/autodl-tmp/b2r4090"))
    data = audit(home)
    output = home / RUN / ("phase0a-" + sha(data)[:16] + ".json")
    if output.exists():
        check(output.read_bytes() == data, "Local result conflict")
    else:
        with output.open("xb") as out:
            out.write(data)
    print("PHASE0A_LOCAL_OK", output, len(data), "bytes, generated=0 fits=0", flush=True)
    if args.publish:
        check(sys.stdin.isatty(), "Run interactively in the AutoDL terminal")
        print("Public counts only:", REPO, BRANCH, DEST, flush=True)
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            token = getpass.getpass("GitHub Token: ").strip()
        check(token, "Empty token")
        publish(data, token)


if __name__ == "__main__":
    main()
