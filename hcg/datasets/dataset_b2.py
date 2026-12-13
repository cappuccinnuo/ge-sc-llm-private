"""Build Dataset B2 from immutable B and LLMAV evidence.

Retain all buildable original B positives. Draw same-family negative counterparts
as in the original composition; original negatives first, then verified eligible
members of the same source pool. Never infer a clean LLMAV label from absence of
one target category. Preserve all original line labels and record line eligibility
separately. Revalidate the initial DAppSCAN exclusions with the current graph
stack, not MANDO-LLM's legacy front end.
"""
from hcg.sources.english_paths import upstream_path
import argparse
import bisect
import collections
import copy
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from hcg.compiled import build as compiled, check, sources
from hcg.datasets import dataset_b as legacy, dedup
from hcg.datasets.registry import DATASET_A
from hcg.sources import composition, repos
from mandohgt import config

ROOT = compiled.REPO
DIR = ROOT / "hcg/datasets"
POOL = DIR / "llmav_semgraph_candidate_pool.json"
BASE = "07e1de7648c400fe85bcdd4a79f1d582b9ae661b"
AUDIT = "ba8db13e171e788b260f3bccd33da456640ce05d"
CATEGORIES = tuple(config.CATEGORIES)
FAMILY = {"SolidiFI": "SolidiFI", "SmartBugs-Wild-clean": "SolidiFI",
          "DAppSCAN": "DAppSCAN", "DAppSCAN-clean": "DAppSCAN",
          "LLMAV": "LLMAV", "LLMAV-clean": "LLMAV"}
GOOD = {"as-is", "pragma", "imports", "pragma-outside", "imports-relaxed"}
SOURCE_NAMES = ("SolidiFI-benchmark", "DASP-DAppSCAN-datasets", "ge-sc", "LLMAV")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def write(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf8")


def raw_source(root, row):
    data = (root / upstream_path(row["origin"])).read_bytes()
    if sha(data) != row["origin_sha256"]:
        raise ValueError("origin hash mismatch " + row["origin"])
    data = composition.normalize(data)
    if sha(data) != row["sha256"]:
        raise ValueError("normalized hash mismatch " + row["origin"])
    return data.decode("utf8")


def patch_view(text, record):
    """Recreate the exact verified view, not another compiler-search result."""
    lines = text.split("\n")
    protected = {n for m in (record["labels"], record["other_labels"])
                 for ns in m.values() for n in ns}
    seen = set()
    for p in record["line_patches"]:
        n = p["line"]
        if n in seen or n in protected or not 1 <= n <= len(lines):
            raise ValueError("unsafe patch " + record["name"])
        if lines[n-1] != p["before"] or "\n" in p["after"]:
            raise ValueError("patch precondition " + record["name"])
        lines[n-1] = p["after"]
        seen.add(n)
    fixed = "\n".join(lines)
    if sha(fixed.encode("utf8")) != record["compiled_sha256"]:
        raise ValueError("compiled hash mismatch " + record["name"])
    if check.label_safe(text, fixed, protected, record["original_edits"]):
        raise ValueError("unsafe compiled view " + record["name"])
    return fixed


def pass_graph(entry):
    g = entry.get("graph_nodes", {})
    return entry["step"] in GOOD and g.get("cfg", 0) > 0 and g.get("cg", 0) > 0


def dapp_path(origin):
    rel = Path(origin.split("/cleaned_SWCsource/", 1)[1])
    if not rel.name.startswith("cleaned_"):
        raise ValueError(origin)
    return "DAppSCAN-source/contracts/" + str(rel.parent / rel.name[8:])


def negative_order(rows, category, family):
    ordered = sorted(rows, key=lambda r: (r["name"], r["origin"]))
    random.Random("B2:%s:%s:1" % (category, family)).shuffle(ordered)
    return ordered


def labels_of(entry):
    return entry.get("labels", {})


def selection_family(row):
    return FAMILY[row["source"]]


class Union:
    def __init__(self, names):
        self.parent = {n: n for n in names}

    def root(self, name):
        while self.parent[name] != name:
            self.parent[name] = self.parent[self.parent[name]]
            name = self.parent[name]
        return name

    def join(self, x, y):
        a, b = self.root(x), self.root(y)
        if a != b:
            self.parent[max(a, b)] = min(a, b)


class Similarity:
    """Exact Jaccard at .90 after a lossless cardinality filter, both source views."""
    def __init__(self):
        self.cache = {}
        self.views = {}
        self.keys = {}

    def add(self, name, raw, fixed=None):
        views = []
        for variant, text in (("raw", raw), ("compiled", fixed)):
            if text is None:
                continue
            h = sha(text.encode("utf8"))
            if h not in self.cache:
                self.cache[h] = (dedup.code_key(text), dedup.shingles(text))
            key, grams = self.cache[h]
            if not any(v[2] == h for v in views):
                views.append((name, variant, h, key, grams))
        self.views[name] = views
        self.keys[name] = {v[3] for v in views}

    def pairs(self, allowed):
        flat = sorted((v for vs in self.views.values() for v in vs),
                      key=lambda v: (len(v[4]), v[0], v[1]))
        sizes = [len(v[4]) for v in flat]
        exact = collections.defaultdict(list)
        for i, v in enumerate(flat):
            exact[v[3]].append(i)
        found = {}
        def record(v, w, similarity, equal):
            x, y = sorted((v[0], w[0]))
            if x == y or not allowed(x, y):
                return
            prev = found.get((x, y))
            if prev is None or (equal, similarity) > (prev["exact"], prev["similarity"]):
                found[x, y] = dict(a=x, b=y, similarity=similarity, exact=equal,
                                   variants=[v[1], w[1]] if x == v[0] else [w[1], v[1]])
        for i, v in enumerate(flat):
            for j in exact[v[3]]:
                if j > i:
                    record(v, flat[j], 1.0, True)
            n = sizes[i]
            hi = bisect.bisect_right(sizes, 10*n//9)
            for j in range(i+1, hi):
                w = flat[j]
                if v[0] == w[0] or v[3] == w[3] or not allowed(v[0], w[0]):
                    continue
                common = len(v[4] & w[4])
                total = n + sizes[j] - common
                if 10*common >= 9*total:
                    record(v, w, common/total if total else 1.0, False)
        return list(found.values())


def initial_dappscan(base, root, store, work, workers):
    """Retest all 17 category exclusions / 15 independent files, including imports."""
    document = dict(version=composition.VERSION, dataset="B2", categories={})
    exclusions = []
    for cat, group in base["categories"].items():
        rows = []
        for excluded in group["excluded"]:
            if excluded["source"] != "DAppSCAN":
                continue
            origin = excluded["origin"]
            info, records = legacy._dappscan_file(root, dapp_path(origin), group["swc"], cat)
            if not records or info["origin"] != origin:
                raise ValueError("excluded DAppSCAN label mismatch " + origin)
            row = dict(name=info["name"], origin=origin, source="DAppSCAN", target=1,
                       labels=[info["label"]], swc=info["swc"], project=info["project"],
                       **legacy._hashes(root / origin))
            rows.append(row)
            exclusions.append(dict(category=cat, origin=origin, previous_reason=excluded["reason"]))
        document["categories"][cat] = dict(contracts=rows)
    assert len(exclusions) == 17 and len(compiled.units(document)) == 15
    corpus = work / "dappscan-corpus"
    for cat in CATEGORIES:
        composition.assemble(document, cat, root, corpus / cat)
    projects = {upstream_path(row["project"]) for row, _ in compiled.units(document).values()}
    dapp = sources.dappscan_checkout(root, projects)
    ov, texts = compiled.compose(document, root, corpus, dapp, store, work/"dependency-cache",
                                  faithful=(Path(sys.executable), work/"solc"), workers=workers)
    outcomes = {}
    for origin, (row, uses) in sorted(compiled.units(document).items()):
        e = ov["files"][origin]
        record = dict(origin=origin, categories=[c for c,_ in uses], compile=e,
                      eligible=False, reason=None)
        text = raw_source(root, row)
        fixed = texts[e["file"]] if "file" in e else text
        if not pass_graph(e):
            record["reason"] = "compilation_or_generator_failure"
        else:
            if sha(fixed.encode("utf8")) != e["sha256"]:
                raise ValueError("DAppSCAN compiled hash mismatch")
            protected = {n for ns in labels_of(e).values() for n in ns}
            before, after = text.split("\n"), fixed.split("\n")
            if len(before) != len(after) or any(before[n-1] != after[n-1] for n in protected):
                record["reason"] = "original_label_line_changed"
            else:
                try:
                    with tempfile.TemporaryDirectory() as td:
                        tmp = Path(td)
                        p = tmp / row["name"]
                        p.write_text(fixed, encoding="utf8")
                        job = dict(name=row["name"], source=str(p), store=str(work/"solc"),
                                   sem=str(ROOT), compiler=e["compiler"],
                                   expected_counts=[e["graph_nodes"]["cfg"],e["graph_nodes"]["cg"]],
                                   labels=labels_of(e))
                        write(tmp/"job.json",job)
                        import os
                        proc = subprocess.run([sys.executable,"-m","hcg.datasets.b2_graph_check",
                                               str(tmp/"job.json"),str(tmp/"graph.json")],
                                              cwd=tmp, env=dict(os.environ,PYTHONPATH=str(ROOT)),
                                              capture_output=True,text=True,timeout=300)
                        if proc.returncode:
                            raise RuntimeError(proc.stderr[-2000:])
                        evidence = read(tmp/"graph.json")
                    record["graph"] = evidence
                    if not (evidence["same_graph_counts"] and evidence["semgraph_pass"]
                            and evidence["per_file_99_percent_gate"]):
                        record["reason"] = "semgraph_gate"
                    elif any(x["broad_missing"] for x in evidence["line_coverage"].values()):
                        record["reason"] = "missing_label_projection"
                    elif e["step"] in ("pragma-outside", "imports-relaxed"):
                        record["reason"] = "compiler_or_import_semantics_hold"
                    else:
                        record["eligible"] = True
                except Exception as ex:
                    record["reason"] = "verification_error: " + repr(ex)
        outcomes[origin] = record
        print("initial DAppSCAN", row["name"], record["eligible"], record["reason"], flush=True)
    return document, ov, texts, outcomes, exclusions


def verify_manifests(doc, ov):
    """All sets balanced by the same-family rule, immutable targets and line subsets."""
    assert doc["version"] == composition.VERSION and doc["dataset"] in ("B2", "B2R")
    assert ov["dataset"] == doc["dataset"] and set(doc["categories"]) == set(CATEGORIES)
    used = set()
    for cat, group in doc["categories"].items():
        rows = group["contracts"]
        assert len({r["name"] for r in rows}) == len(rows)
        assert len({r["origin"] for r in rows}) == len(rows)
        totals = collections.Counter((selection_family(r), r["target"]) for r in rows)
        for family in ("SolidiFI", "DAppSCAN", "LLMAV"):
            assert totals[family,1] == totals[family,0], (cat, family, totals)
        for r in rows:
            origin = r["origin"]
            used.add(origin)
            e = ov["files"][origin]
            assert pass_graph(e) and r.get("split_group"), (cat,origin)
            if r["target"]:
                assert labels_of(e).get(cat), (cat,origin)
            else:
                assert not labels_of(e).get(cat), (cat,origin)
            if r["source"] == "LLMAV-clean":
                assert not labels_of(e) and not e.get("other_labels"), origin
        counts = group["counts"]
        assert counts["contracts"] == len(rows)
        assert counts["vulnerable_contracts"] == sum(r["target"] for r in rows)
        assert counts["line_contracts"] == sum(r["target"] and r.get("line_eligible",True) for r in rows)
    assert used == set(ov["files"])


def build(root, work, out, workers):
    root, work, out = (Path(p).resolve() for p in (root,work,out))
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    store = {v:(work/"solc"/("solc-"+v)) for v in config.compilers("B2")}
    for v,p in store.items():
        if sha(p.read_bytes()) != config.solc_build(v)[1]:
            raise ValueError("compiler pin mismatch " + v)
    pins = repos.verify(root,SOURCE_NAMES)
    base = composition.load(DIR/"dataset_b.json")
    overlay = compiled.load()
    pool = read(POOL)
    assert pool["version"] == "llmav-semgraph-candidate-pool-v1"
    assert pool["source_commit"] == pins["LLMAV"]
    assert pool["summary"]["semgraph_commit"] == BASE
    assert pool["summary"]["all_graph_validated"] == 1904
    core = [r for r in pool["contracts"] if r["conservative_supervised_candidate"]]
    assert collections.Counter(r["kind"] for r in core) == {"buggy":1088,"clean":573}
    old_units = compiled.units(base)
    assert len(old_units) == 1190
    assert sum(pass_graph(e) for e in overlay["files"].values()) == 1133
    newdoc, newov, newtexts, recovered, old_exclusions = initial_dappscan(base,root,store,work,workers)
    # Originals, compiled overlays, and same-project records are grouped together.
    index = Similarity()
    rows_by_origin = {}
    overlay_by_origin = {}
    original_texts = {}
    new_overlays = {}
    old_pass = set()
    for origin,(row,_) in sorted(old_units.items()):
        txt = raw_source(root,row)
        e = overlay["files"][origin]
        fixed = None
        if pass_graph(e):
            old_pass.add(origin)
            fixed = (compiled.FILES/e["file"]).read_text(encoding="utf8") if "file" in e else txt
            assert sha(fixed.encode("utf8")) == e["sha256"],origin
            entry = copy.deepcopy(e)
            if "file" in entry:
                entry["file"] = "../dataset_b_compiled/" + entry["file"]
            overlay_by_origin[origin] = entry
            rows_by_origin[origin] = row
        original_texts[origin] = txt
        index.add(origin,txt,fixed)
    for cat in DATASET_A.categories:
        fs = sorted(DATASET_A.corpus(ROOT,cat.name).glob("*.sol"))
        if not fs:
            raise ValueError("Dataset A reference missing "+cat.name)
        for p in fs:
            index.add("A:"+cat.name+"/"+p.name,composition.normalize(p.read_bytes()).decode("utf8"))
    llmav = {}
    for r in sorted(core,key=lambda r:r["name"]):
        assert r["in_unique_graph_pool"] and not r["supervision_review_hold"]
        origin = r["origin"]
        row = dict(name=r["name"],source="LLMAV" if r["kind"]=="buggy" else "LLMAV-clean",
                   origin=origin,origin_sha256=r["original_sha256"],sha256=r["normalized_sha256"],
                   target=int(r["kind"]=="buggy"),cohort=r["cohort"],
                   original_label_file="LLMAV/csvs/sample_of_interest.csv")
        assert origin not in rows_by_origin
        txt = raw_source(root,row)
        fixed = patch_view(txt,r)
        assert r["graph"]["cfg_nodes"]>0 and r["graph"]["cg_nodes"]>0
        assert r["graph"]["matched_nodes"]==r["graph"]["statement_nodes"]
        if not row["target"]:
            assert not r["labels"] and not r["other_labels"]
            row["pairs_with"]="LLMAV"
        else:
            assert r["labels"]
            row["labels"]=[row["original_label_file"]]
        e = dict(source=row["source"],name=row["name"],step=r["compile_step"],compiler=r["compiler"],
                 edits=r["original_edits"],sources=[],sha256=r["compiled_sha256"],
                 graph_nodes=dict(cfg=r["graph"]["cfg_nodes"],cg=r["graph"]["cg_nodes"]),
                 labels=r["labels"],other_labels=r["other_labels"])
        assert pass_graph(e)
        if fixed!=txt:
            e["file"]=e["sha256"][:12]+"_"+row["name"]
            new_overlays[e["file"]]=fixed
        llmav[origin]=r
        original_texts[origin]=txt
        rows_by_origin[origin]=row
        overlay_by_origin[origin]=e
        index.add(origin,txt,fixed)
    new_origins = set()
    for origin, (row,_) in sorted(compiled.units(newdoc).items()):
        if not recovered[origin]["eligible"]:
            continue
        e = newov["files"][origin]
        txt = raw_source(root,row)
        fixed = newtexts[e["file"]] if "file" in e else txt
        index.add(origin,txt,fixed)
        new_origins.add(origin)
        original_texts[origin]=txt
        rows_by_origin[origin]=row
        overlay_by_origin[origin]=e
        if "file" in e:
            new_overlays[e["file"]]=fixed
    # LLMAV versus A/B and within LLMAV already checked exhaustively in the pinned
    # prior workflow. Reuse that evidence; check every missing old-B/old-B and
    # restored-DAppSCAN pair including every raw/compiled variant.
    def allowed(a,b):
        if a in new_origins or b in new_origins:
            return True
        return a in old_pass and b in old_pass
    pairs=index.pairs(allowed)
    for p in pairs:
        a,b=p["a"],p["b"]
        if a in new_origins and b in new_origins:
            if p["exact"]:
                for origin in (a,b):
                    recovered[origin]["eligible"]=False
                    recovered[origin]["reason"]="restored_DAppSCAN_exact_duplicate_requires_review"
                    recovered[origin].setdefault("overlaps",[]).append(p)
        else:
            origin=a if a in new_origins else b if b in new_origins else None
            if origin is not None:
                recovered[origin]["eligible"]=False
                recovered[origin]["reason"]="overlap_with_existing_corpus"
                recovered[origin].setdefault("overlaps",[]).append(p)
    admitted_new={o for o in new_origins if recovered[o]["eligible"]}
    eligible=old_pass|set(llmav)|admitted_new
    uf=Union(eligible)
    for p in pairs:
        if p["a"] in eligible and p["b"] in eligible:
            uf.join(p["a"],p["b"])
    near={}
    projects={}
    for o in sorted(eligible):
        if o in llmav:
            key=llmav[o]["near_group"]
            if key in near: uf.join(o,near[key])
            else: near[key]=o
        key=rows_by_origin[o].get("project")
        if key:
            if key in projects: uf.join(o,projects[key])
            else: projects[key]=o
    official=read(root/legacy.DASP_SOURCE/"dasp_categories/DASP_smart_contract_metadata.json")
    categories={}
    negative_pool=collections.defaultdict(list)
    for o in sorted(old_pass):
        r=rows_by_origin[o]
        if r["source"].startswith("DAppSCAN"):
            negative_pool["DAppSCAN"].append(r)
        elif r["source"]=="SmartBugs-Wild-clean":
            negative_pool["SolidiFI"].append(r)
    negative_pool["LLMAV"]=[rows_by_origin[o] for o in sorted(llmav) if not rows_by_origin[o]["target"]]
    for cat in CATEGORIES:
        old=base["categories"][cat]
        positives=[copy.deepcopy(r) for r in old["contracts"] if r["target"] and r["origin"] in old_pass]
        negatives=[copy.deepcopy(r) for r in old["contracts"] if not r["target"] and r["origin"] in old_pass]
        excluded=[dict(name=r["name"],origin=r["origin"],source=r["source"],reason="original_B_compile_or_graph_failure")
                  for r in old["contracts"] if r["origin"] not in old_pass]
        for r in newdoc["categories"][cat]["contracts"]:
            o=r["origin"]
            if o not in admitted_new:
                excluded.append(dict(name=r["name"],origin=o,source=r["source"],reason=recovered[o]["reason"]))
                continue
            r=copy.deepcopy(r)
            r["cohort"]="restored_initial_DAppSCAN"
            r["line_eligible"]=not recovered[o]["graph"]["line_coverage"][cat]["statement_missing"]
            positives.append(r)
        for origin,record in sorted(llmav.items()):
            if cat not in record["labels"]:
                continue
            row=copy.deepcopy(rows_by_origin[origin])
            row["line_eligible"]=not record["line_coverage"][cat]["statement_missing"]
            positives.append(row)
        # Existing exact-positive duplicates remain as legacy records, but are
        # grouped and cannot cross splits. A new negative may not duplicate a positive.
        occupied=set()
        chosen_origins=set()
        for row in positives:
            o=row["origin"]
            if o in chosen_origins:raise ValueError("duplicate positive origin "+o)
            occupied.update(index.keys[o])
            chosen_origins.add(o)
        result=list(positives)
        for family in ("SolidiFI","DAppSCAN","LLMAV"):
            need=sum(selection_family(r)==family for r in positives)
            preferred=negative_order([r for r in negatives if selection_family(r)==family],cat,family)
            supplemental=negative_order(negative_pool[family],cat,family)
            selected=0
            for row in preferred+supplemental:
                if selected==need:break
                o=row["origin"]
                if o in chosen_origins or occupied.intersection(index.keys[o]):
                    continue
                if labels_of(overlay_by_origin[o]).get(cat):
                    continue
                if family=="DAppSCAN":
                    path=dapp_path(o)
                    if path in official[cat]:continue
                    info,records=legacy._dappscan_file(root,path,old["swc"],cat)
                    if info["origin"]!=o or records:continue
                if family=="LLMAV":
                    if llmav[o]["kind"]!="clean":continue
                row=copy.deepcopy(row)
                row["target"]=0
                row["source"]={"SolidiFI":"SmartBugs-Wild-clean","DAppSCAN":"DAppSCAN-clean",
                               "LLMAV":"LLMAV-clean"}[family]
                row["pairs_with"]=family
                row.pop("labels",None);row.pop("swc",None);row.pop("line_eligible",None)
                result.append(row)
                chosen_origins.add(o)
                occupied.update(index.keys[o])
                selected+=1
            if selected!=need:
                raise ValueError("same-family negative shortage %s/%s: %d/%d" %(cat,family,selected,need))
        for r in negatives:
            if r["origin"] not in chosen_origins:
                excluded.append(dict(name=r["name"],origin=r["origin"],source=r["source"],
                                     reason="surplus_or_duplicate_negative_in_rebalanced_B2"))
        for r in result:
            r["split_group"]=uf.root(r["origin"])
        result.sort(key=lambda r:r["name"])
        n=sum(r["target"] for r in result)
        count=dict(contracts=len(result),vulnerable_contracts=n,clean=len(result)-n,
                   line_contracts=sum(r["target"] and r.get("line_eligible",True) for r in result),
                   by_source=dict(collections.Counter(r["source"] for r in result)))
        categories[cat]=dict(swc=old["swc"],counts=count,contracts=result,excluded=excluded)
        print(cat,count,flush=True)
    used={r["origin"] for g in categories.values() for r in g["contracts"]}
    doc=dict(version=composition.VERSION,dataset="B2",seed=1,
             rules=["Preserve all buildable original B positives; retest initial DAppSCAN exclusions on current MANDO-HGT/SemGraph.",
                    "LLMAV: author-labelled conservative supervised candidates only; no disputed R2 or unverified legacy syntax migrations.",
                    "Balance each category 1:1 independently within SolidiFI, DAppSCAN and LLMAV source families. Reuse verified old negatives first; no duplicate code added within a category.",
                    "Do not use an unlabelled LLMAV category as a negative. LLMAV negatives have no original labels.",
                    "Node sets exclude newly added positive category rows without exact statement projection; contract targets remain positive.",
                    "Grouped splits bind raw/compiled exact/near duplicates and DAppSCAN projects; legacy duplicates retained in the same split group."],
             sources=pins,builder=base["builder"],categories=categories,
             provenance=dict(base_commit=BASE,llmav_audit_commit=AUDIT,graph_run=48013668838,dedup_run=48013890497,
                             base_manifest_sha256=sha((DIR/"dataset_b.json").read_bytes()),
                             base_overlay_sha256=sha(compiled.DOCUMENT.read_bytes()),
                             llmav_pool_sha256=sha(POOL.read_bytes())))
    ov=dict(version=compiled.VERSION,dataset="B2",composition=composition.VERSION,
            compilers=overlay["compilers"],dappscan=overlay["dappscan"],generators=overlay["generators"],
            rules=overlay["rules"],files={o:overlay_by_origin[o] for o in sorted(used)})
    verify_manifests(doc,ov)
    b2files=out/"dataset_b2_compiled"
    b2files.mkdir(exist_ok=True)
    for e in ov["files"].values():
        if "file" in e and not e["file"].startswith("../"):
            (b2files/e["file"]).write_text(new_overlays[e["file"]],encoding="utf8")
    write(out/"dataset_b2.json",doc)
    write(out/"dataset_b2_compiled.json",ov)
    pos={r["origin"] for g in categories.values() for r in g["contracts"] if r["target"]}
    source_unique=collections.Counter("LLMAV" if o in llmav else "restored_DAppSCAN" if o in admitted_new else "original_B" for o in used)
    groups=collections.Counter(uf.root(o) for o in used)
    summary=dict(provenance=doc["provenance"],original_B_usable=len(old_pass),
                 original_B_still_excluded=57,llmav_supervised_pool=len(llmav),
                 llmav_unique_selected=sum(o in llmav for o in used),
                 llmav_selected_buggy=sum(o in llmav for o in pos),
                 llmav_selected_clean=sum(o in llmav for o in used-pos),
                 llmav_hold_count=1904-len(llmav),initial_dappscan={"checked_files":len(recovered),
                     "checked_category_rows":len(old_exclusions),"admitted_files":len(admitted_new),
                     "admitted_category_rows":sum(o["origin"] in admitted_new for o in old_exclusions),
                     "outcomes":recovered,"original_exclusions":old_exclusions},
                 counts={c:g["counts"] for c,g in categories.items()},
                 unique_origins=len(used),positive_any=len(pos),negative_only=len(used-pos),
                 source_unique=dict(source_unique),split_groups=len(groups),largest_group=max(groups.values()),
                 new_overlap_pairs=len(pairs),negative_policy="same-family",full_set_graph_validation="pending")
    write(out/"dataset_b2_report.json",summary)
    md=["# Dataset B2 composition","", "Original B and Dataset A are unchanged. All seven categories use same-family 1:1 positive/negative pairing.","",
        "| Category | SolidiFI +/- | DAppSCAN +/- | LLMAV +/- | Contract positives | Line positives |",
        "|---|---:|---:|---:|---:|---:|"]
    for c,g in categories.items():
        n=g["counts"];s=n["by_source"]
        md.append("| %s | %d/%d | %d/%d | %d/%d | %d | %d |"%(c,s.get("SolidiFI",0),s.get("SmartBugs-Wild-clean",0),
                  s.get("DAppSCAN",0),s.get("DAppSCAN-clean",0),s.get("LLMAV",0),s.get("LLMAV-clean",0),
                  n["vulnerable_contracts"],n["line_contracts"]))
    md+=["","- Original B usable files: 1133; 57 excluded under the unchanged Slither 0.8.0 baseline.",
         "- LLMAV supervision pool: 1088 positives, 573 author-labelled clean; selected unique origins: %d."%summary["llmav_unique_selected"],
         "- Initial DAppSCAN exclusions: 15 files / 17 category rows checked; admitted %d files / %d rows."%(len(admitted_new),summary["initial_dappscan"]["admitted_category_rows"]),
         "- Selected independent source origins: %d; positive in at least one category: %d; negative-only: %d."%(len(used),len(pos),len(used-pos)),
         "- Exact/near clone and project groups: %d; largest group: %d."%(len(groups),max(groups.values())),
         "- All historical compiler and R2 holds remain outside supervised B2.",
         "- Full assembled graph and split validation is a separate release gate.",""]
    (out/"DATASET_B2_REPORT.md").write_text("\n".join(md),encoding="utf8")
    print(json.dumps({k:v for k,v in summary.items() if k!="initial_dappscan"},indent=2),flush=True)


def verify_category(category, work, out, processes, dataset="B2"):
    """Build actual category sets and V0-V3; check the recorded split protocol."""
    from mandohgt import dataset_b, graphs, splits
    from semgraph import build as sem
    import networkx as nx
    work,out=Path(work).resolve(),Path(out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    doc,ov=dataset_b.document(dataset),dataset_b.overlay(dataset)
    verify_manifests(doc,ov)
    rows=doc["categories"][category]["contracts"]
    graphs.build([category],("node","contract"),"category",work,dataset=dataset)
    failures=graphs.verify([category],("node","contract"),"category",work,dataset=dataset)
    if failures:raise ValueError(failures)
    results=sem.build(dataset,[category],("node","contract"),"category",["V1","V2","V3","P"],work,processes)
    for a in results:
        assert not a["files_without_facts"],a["files_without_facts"]
        assert (a["matched_share"] or 0)>=.99,(category,a["level"],a["matched_share"])
    evidence={}
    for level in ("node","contract"):
        chosen=[r for r in rows if level=="contract" or (r["target"] and r.get("line_eligible",True))]
        names={r["name"] for r in chosen}
        actual=graphs.graph_root("category",work,dataset)/graphs.SOURCE_CODE/category
        actual=actual/(config.node_level_set(category,dataset) if level=="node" else config.contract_level_set(category,dataset))
        graph=nx.read_gpickle(actual/"cfg_cg_compressed_graphs.gpickle")
        assert {d["source_file"] for _,d in graph.nodes(data=True)}==names
        # Exact original line coverage for every newly added line-eligible category.
        direct=collections.defaultdict(set)
        broad=collections.defaultdict(set)
        for _,d in graph.nodes(data=True):
            ns=set(d.get("node_source_code_lines") or [])
            for v in d.get("node_info_vulnerabilities") or []:
                assert v["category"]==category
                broad[d["source_file"]].update(ns.intersection(v["lines"]))
                if str(d.get("label","")).startswith("Node Type:") and (d.get("node_expression") or d.get("node_irs")):
                    direct[d["source_file"]].update(ns.intersection(v["lines"]))
        for r in chosen:
            if r["target"] and r.get("cohort"):
                ls=set(ov["files"][r["origin"]]["labels"][category])
                assert ls<=broad[r["name"]],(category,level,r["name"],"missing broad")
                if level=="node":
                    assert ls<=direct[r["name"]],(category,level,r["name"],"missing statement")
        split=splits.draw(sorted(names),dataset,"grouped",level,category)
        byname={r["name"]:r for r in chosen}
        for rep in split["repeats"]:
            train,test=set(rep["train"]),set(rep["test"])
            assert train and test and not train&test and train|test==names
            assert not {byname[n]["split_group"] for n in train}&{byname[n]["split_group"] for n in test}
            if level=="contract":
                assert {byname[n]["target"] for n in train}=={0,1}
                assert {byname[n]["target"] for n in test}=={0,1}
        write(out/(level+"-splits.json"),split)
        evidence[level]={"baseline":read(actual/"manifest.json"),"audit":next(a for a in results if a["level"]==level),
                         "split_repeats":len(split["repeats"]),"split_group_leakage":False}
    write(out/"verification.json",dict(category=category,complete=True,levels=evidence,
                                       composition_sha256=sha((DIR/("dataset_"+dataset.lower()+".json")).read_bytes()),
                                       overlay_sha256=sha((DIR/("dataset_"+dataset.lower()+"_compiled.json")).read_bytes())))
    print("Verified",category,"both levels and V0-V3/P, 20 grouped splits each",flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    b=sub.add_parser("compose")
    b.add_argument("--label-root",type=Path,required=True);b.add_argument("--work",type=Path,required=True)
    b.add_argument("--out",type=Path,required=True);b.add_argument("--workers",type=int,default=4)
    v=sub.add_parser("verify-category")
    v.add_argument("--category",choices=CATEGORIES,required=True);v.add_argument("--work",type=Path,required=True)
    v.add_argument("--out",type=Path,required=True);v.add_argument("--processes",type=int,default=4)
    a=p.parse_args()
    if a.command=="compose":build(a.label_root,a.work,a.out,a.workers)
    else:verify_category(a.category,a.work,a.out,a.processes)

if __name__=="__main__":
    main()
