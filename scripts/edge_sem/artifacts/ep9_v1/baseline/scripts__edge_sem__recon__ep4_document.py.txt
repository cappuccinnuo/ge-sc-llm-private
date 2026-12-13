"""Append-only UTF-8 EP4 documentation from successful run receipts."""
import hashlib
import json
from pathlib import Path
from .ep4_common import OUT
from scripts.edge_sem.io import read, ref, write, ROOT
from scripts.edge_sem.attrs import EDGE_FEATURE_NAMES, GROUPS

def pct(x):
    return "-" if x is None else "{:.3f}%".format(x*100)

def table(headers,rows):
    return "\n".join(["| "+" | ".join(headers)+" |","|"+"|".join(["---"]*len(headers))+"|"]+
        ["| "+" | ".join(str(x) for x in row)+" |" for row in rows])+"\n"

def document():
    data=read(OUT/"summary.json");before=read(OUT/"before.json")
    tests=data["execution"]
    for name in ("edge_tests_final","nodesem_tests","dfg_tests","attrs_target_complete","attributes_build_attempt3"):
        assert tests[name]["exit_code"]==0,name
    intro="""EP4 under PROMPTS.md r11 completed generic F4 construction, 74-dimensional edge attributes, endpoint tests on both tasks and shared core bit selection. Attributes derive from original-name source code, frozen facts and sealed L1–L3 evidence. At model integration, reverse edges will copy forward vectors. This round involved no training or GPU use and supports no conclusions about detection performance or GPU memory. Existing graphs, labels, folds, features, initial values, checkpoints and plans remain intact."""
    sections=["# EP4 completion report (2026-11-10, editing AI — Codex)",intro,
        "## Generic construction and consistency with historical results",
        "Production build_f4/guard_edges no longer depends on recon or EP2/EP0 at runtime. Historical comparisons moved to recon/ep4_rebuild.py. The new manifest version is edgesem-f4-v1. Loading rejects earlier versions by default. Historical artifacts require explicit read-only verification. The new edges in both node tasks match EP3 byte for byte. Guard classifications and mapping counts are unchanged."]
    build=[]
    for task,r in data["rebuild"].items():
        c=r["counts_by_relation"];g=r["guards"]["counts"]
        build.append([task,c["MOD_APPLY"],c["CALL_SITE"],c["GUARDS"],g["records"],
            str(g["nonmodifier_mapped"])+"/"+str(g["nonmodifier_records"]),
            str(g["modifier_mapped"])+"/"+str(g["modifier_records"]),g["unknown_targets"]])
    sections.append(table(["Task","MOD_APPLY","CALL_SITE","GUARDS","Guard records","Ordinary mappings","Modifier mappings","Unknown targets"],build))
    sections.append("""The contract tasks test only the generic build entry point and remain outside local E-A/E-B. Deduplication reduced 549 modifier applications to 547 edges for reentrancy contracts and 527 to 526 for access control. The historical EP0 access control count of 528 included one additional fallback_receive_definition. Formal MOD_APPLY covers only function_definition/constructor_definition. The file is 0x0d689d1d3ef39e379329d9fc88eabceccc1215a0.sol, with source SHA ac6e70721c9d4ff51c6c6653195b62892672321253cf38883bd5d4d771bb82de, fallback offset 3383 and modifier span 3409–3418. The rules were not extended to reproduce historical counts. Guard records (10274/8165) agree with EP0, with 0 missing mappings. See development/contract_scope.py and execution/contract_scope.log.""")
    sections.append("## Attribute artifacts and endpoint screening")
    totals=[]
    for task,r in data["tasks"].items():
        t=r["totals"];totals.append([task,t["edges"],t["all_zero_edges"],pct(t["all_zero_fraction"]),r["diagnostic_edges"]])
    sections.append(table(["Task","Attribute rows","All-zero rows","All-zero proportion","Rows with missing or unknown field diagnostics"],totals))
    root=Path(read(OUT/"resume2.json")["out_dir"])
    sel=data["selection"]
    sections.append("Valid directory — "+str(root.relative_to(ROOT))+". Each task has attrs.npz, manifest/seal, stats.json, diagnostics.json, fact_provenance.json and endpoint_test.json. The shared layout/selection seals the 74-dimensional layout and joint screening results. The binary uint8 matrix aligns exactly by file, endpoints, relation and parallel-edge ordinal. Source SHA, row order and numeric_digest were verified.")
    sections.append("Core, "+str(len(sel["core_indices"]))+" dimensions — "+str(sel["core_indices"])+".")
    sections.append("Context, "+str(len(sel["context_indices"]))+" dimensions — "+str(sel["context_indices"])+". Unknown bits may appear in both groups.")
    sections.append("Candidates excluded from the core because they were all zero in both tasks — "+str(sel["all_zero_candidates"])+". Bit 15 remains disabled.")
    sections.append(table(["Core bit","Name","Joint decision"],[
        [b,EDGE_FEATURE_NAMES[b],sel["decisions"].get(str(b),"Unknown bit grouped with its qualifying field")] for b in sel["core_indices"]]))
    sections.append("Fixed thresholds apply. A group qualifies with at least 2 edges on the same side of the same relation and at least one value of 1. Move a bit to context if the aggregate qualifying count is ≥30 and the constant proportion is ≥99%. An endpoint designation in either task excludes the bit from the shared core. If both sides have fewer than 30, retain the bit as undetermined. This status does not establish independent edge information. Group unknown bits with their qualifying fields and exclude them from endpoint tests. Screening uses neither labels nor model scores.")
    unresolved=sum(v=="undetermined" for v in sel["decisions"].values())
    sections.append("A substantive limitation remains. The shared core contains "+str(unresolved)+" known attribute bits with insufficient samples for a determination. The preregistered rules retain these bits, but their independent information content remains unverified. For relations such as READS_STATE/ENV_FLOW, use_context has no exact dfg.to source. An all-0 vector cannot establish the absence of context. Missing mappable semantic CFG endpoints for end_if and some control edges yield high unk_cfg rates. Subsequent interpretation and rule-based baselines must consult the corresponding unknown and gap records. This round leaves the frozen facts unchanged.")
    sections.append("## Nonzero proportions by relation and group")
    groups=list(GROUPS)
    for task,r in data["tasks"].items():
        sections.append("### "+task)
        sections.append(table(["Relation","Edges","All zero"]+groups,[
            [rel,v["edges"],pct(v["all_zero_fraction"])]+[pct(v["groups"][g]["fraction"]) for g in groups]
            for rel,v in r["by_relation"].items()]))
        sections.append(table(["Relation","unk_cfg","unk_dfg","unk_order","unk_state","unk_guard"],[
            [rel]+[str(v["bits"][EDGE_FEATURE_NAMES[i]]["ones"])+" / "+pct(v["bits"][EDGE_FEATURE_NAMES[i]]["fraction"]) for i in range(68,73)]
            for rel,v in r["by_relation"].items()]))
        sections.append("Source gaps — "+json.dumps(r["source_gaps"],ensure_ascii=False,sort_keys=True)+".")
    sections.append("stats.json also records the prevalence of each bit among incoming edges to target nodes labeled positive or negative by the original authors. Labels follow the original node_info_vulnerabilities rule (None maps to 0, non-None to 1, env excluded), independently of L-audit. Labels were read only after attribute computation, screening and sealing and played no role in feature, sample, threshold or core-bit decisions.")
    sections.extend(["## Approved adjustments and limitations",
    """1. call_3ed2f55f68424011a5631df0cab83e86 — A single data edge may carry multiple variables. var_kind/value_shape uses a multi-hot union of all evidence, retaining 74 dimensions without splitting edges or arbitrarily selecting a variable. Other one-hot groups remain unchanged.
2. Under the same approval, use_context takes its sink only from dfg.to matching the current src/dst exactly. READS_STATE/ENV_FLOW sources lack that field. WRITES_STATE and parameter entries may have no match. In such cases, use 0 and record source_gaps without inventing context. Known use_context still constrains the corresponding call/arith bits.
3. call_ce3526a147bb49c0bb210e8a9c1349a6 — The five unk bits do not cover all unknown sources. Unknown function summaries, return handling, version intervals and similar fields receive 0. Record reasons per edge in unknown_fields without adding dimensions or repurposing other unk bits. These 0 values cannot establish confirmed absence.
4. call_52397237416e41b3baa8612deb0ad2b4 — The first attempt failed when sorting int original node IDs alongside str environment IDs. Digest calculation now uses an array of fact rows preserving types and order. The original attributes directory, failure logs and old source remain available. After approval, attributes_attempt2 was created. No NPZ was generated and no training occurred.
5. call_fa5c42293d4747daa5a6ad5932843d4d — The second attempt found 22 dependencies per task targeting i++ in a for header. Frozen NodeSem classifies the raw update_expression as other, leaving the entire dfg group empty. In this case alone, derive var_kind from the precisely verified sealed L1 symbol and record provenance. Inconsistent nonempty facts still trigger failure. NodeSem, DFG, graphs and facts remain unchanged. After approval, attributes_attempt3 was created. The 44 evidence records appear in development/dfg_target_diagnosis.json.
6. MOD_APPLY retrieves guards through the calling function F and filters to inner_anchor locations within M. Empty function bodies remain valid. A lock-only modifier without guards receives 0 and is considered known. GUARDS takes the union of all evidence, retaining 12 unknown targets per task.
7. Frozen loop_cond operands are empty, so bits 49–54 remain 0. Record x=x+1 as assign. Other unlisted writes remain 0. The 14 reserved env keys map only to the four listed classes. recursive_method_call is all zero. Record semantic CFG or type gaps via unk and sidecars. No claim of complete program semantics is made."""])
    sections.append("## Verification and preserved failures")
    for name in ("edge_tests_final","nodesem_tests","dfg_tests","attrs_target_complete"):
        r=tests[name];log=Path(r["log"]["path"]).read_text()
        result=next((l for l in reversed(log.splitlines()) if " passed" in l),"See log")
        sections.append("- "+name+" — "+result+" / exit 0.")
    sections.append("""Targeted tests cover 74 dimensions, multiple evidence types, loop/call paths, call return checks, independent modifier sources, guard operands, unknowns, endpoint thresholds, rapid renaming, invariance to label perturbation, rejection of incorrect sources/layouts/graphs/arrays, mixed-ID digests and empty dfg sources.
Development failure logs are retained. A selector matched the entire function text. A parameter entry lacked dfg.to. A tuple-call selector required the full prefix. Testing inheritance for an all-zero unknown required a positive example. The old fixture for the new loop test lacked a raw update node and passed after adding the actual node role. Running the diagnostic script by path caused a package import failure, resolved by using the -m entry point. These changes left the frozen analyzer intact and involved no training or repeated seeds.
The final ep4_verify rechecked frozen source, historical artifacts, read-only 8H load, DFG_code_refs, original graph fingerprints/nodes/edges, EP3 edge bytes, attribute row order and digests, guard unions, library and unknown bits, endpoint screening and recomputed statistics. The three documents retained their original byte prefixes. The commit followed successful UTF-8 and Chinese-text checks. The machine-readable receipt is artifacts/ep4_v1/verification.json.""")
    sections.append("## Files and commands executed")
    sections.append("""Production code includes io.py, attrs.py, attr_sources.py, attr_batch.py, attr_stats.py and minimal decoupling of build_f4/guard_edges. Tests include tests/test_f4_generic.py, test_attrs.py, test_attr_store.py and ep4_attributes.sol. recon/ep4_* covers the baseline, read-only historical comparisons, logging, reporting and verification.
The production entry point is python -B -m scripts.edge_sem.attr_batch --out <new_directory>. Likewise, write_attributes(task_id,out_dir) performs joint screening for both tasks before returning the specified task manifest. All directories reject overwrites. The following commands include failed runs and diagnostics. Do not rerun them at the original paths and overwrite the evidence.""")
    for name,r in tests.items():
        sections.append("- "+name+" (exit="+str(r["exit_code"])+") — "+" ".join(r["command"]))
    sections.extend(["## Next steps and stopping point",
    """EP4 completed attribute preparation. Detection improvements remain unproven. The EP5 full-scale renaming and reachability gate, EP6 edge-aware layer and planning/training from EP7 onward have yet to run. A quick fixture-based renaming test cannot substitute for EP5.
D1 (anonymized primary view), D2 (P2 protocol) and D3 (seven-class freeze) still require confirmation before training. Attribute computation with original names and historical fixtures confer no authorization. The final experiment will use a separate batch on a server with sufficient GPU memory. The RTX3050 4GiB limit applies only to local development. This round involved no server deployment or training configuration changes. Artifacts remain in WSL, with no additional large cache on drive C. Follow the shared workflow, commit locally and stop at EP4 without an automatic push."""])
    report="\n\n".join(sections)+"\n"
    target=ROOT/"scripts/edge_sem/EP4_REPORT.md"
    with target.open("x",encoding="utf8") as f:f.write(report)
    detail=report[report.index("## Generic construction"):]
    handover="\n\n## 2026-11-10 EdgeSem EP4 complete — Generic F4 and 74-dimensional attributes (editing AI — Codex)\n\n"+intro+"\n\n"+table(["Task","Attribute rows","All-zero rows","All-zero proportion","Diagnostic rows"],totals)
    handover+="\nCore, "+str(len(sel["core_indices"]))+" dimensions. Context, "+str(len(sel["context_indices"]))+" dimensions. Unknown bits may overlap. F4 matches EP3 byte for byte in both node tasks. Both contract tasks served only as build smoke tests. Two failed attribute attempts were retained. After user approval, the third directory yielded a complete result. See scripts/edge_sem/EP4_REPORT.md and §107 of the training change log for adjustments, statistics and commands.\n\n"
    handover+="Frozen code and historical artifacts, 8H load and DFG references passed verification. Three CPU regression suites and document checks were completed. EP5/EP6 have yet to run. D1–D3 await confirmation before training. The final experiment will use a separate batch on a server with sufficient GPU memory. The RTX3050 4GiB limit applies only to the local machine. Artifacts remain in WSL. Commit locally without an automatic push.\n"
    additions={
        "HANDOVER.md":handover,
        "docs/training_changes_2026-10-07.md":"\n\n## 107. EdgeSem EP4 — Generic F4 and deterministic edge attributes (2026-11-10, editing AI — Codex)\n\n"+intro+"\n\n"+detail,
        "scripts/edge_sem/PROGRESS.md":"\n\n# EP4 — Generic F4, 74-dimensional attributes and endpoint tests (2026-11-10, editing AI — Codex)\n\n"+intro+"\n\n"+detail}
    for name,text in additions.items():
        p=ROOT/name;original=p.read_bytes();r=before["documents"][name]
        assert len(original)==r["bytes"] and hashlib.sha256(original).hexdigest()==r["sha256"]
        with p.open("ab") as f:f.write(text.encode("utf8"))
    write(OUT/"document_outputs.json",dict(report=ref(target),documents={n:ref(ROOT/n) for n in additions}))
    print("EP4 report and three records appended in UTF-8",flush=True)

if __name__=="__main__":document()
