"""Generate EP5 UTF-8 documents from completed CPU receipts."""
import hashlib
import re
from .common import ROOT,read,write,ref,checked
from .ep5_common import OUT,TASKS

def table(headers,rows):
    def cell(x):return str(x).replace("|","/").replace("\n"," ")
    return "\n".join(["| "+" | ".join(headers)+" |","| "+" | ".join("---" for _ in headers)+" |"]+
                     ["| "+" | ".join(cell(x) for x in r)+" |" for r in rows])+"\n"

def main():
    before=read(OUT/"before.json")
    anon_path=OUT/"anonymous_gate_attempt3/summary.json"
    topo_path=OUT/"topology_attempt2/summary.json"
    anon=read(anon_path);topo=read(topo_path);delta=read(OUT/"attribute_delta.json")
    assert anon["passed"] and topo["passed"] and delta["passed"]
    tests=[]
    for name,title in [("edge_tests","EdgeSem"),("nodesem_tests","NodeSem"),("dfg_tests","DFG v2")]:
        r=read(OUT/"execution"/(name+".json"));assert r["exit_code"]==0
        count=int(re.findall(r"(\d+) passed",checked(r["log"]).read_text())[-1])
        tests.append([title,count,round(r["seconds"],2),name+".json"])
    total=sum(t[1] for t in tests)
    selection=read(OUT/"attributes/selection.json")
    cases=read(checked(topo["reachability"]))
    stats={t:read(checked(topo["tasks"][t]["graph_statistics"])) for t in TASKS}
    attrs={t:read(OUT/"attributes"/t/"manifest.json") for t in TASKS}
    random={t:read(checked(topo["tasks"][t]["placebo_audit"])) for t in TASKS}
    permutations={t:read(OUT/"topology_attempt2"/t/"permutation_audit.json") for t in TASKS}
    names={"reentrancy_node":"Reentrancy nodes","access_control_node":"Access control nodes"}
    attr_table=table(["Task","Forward attribute rows","Old bit 20=1","New bit 20=1","Loop-header exceptions"],
        [[names[t],attrs[t]["rows"],delta["tasks"][t]["per_relation_bit20"]["DATA_DEF_USE"]["old"],
          delta["tasks"][t]["per_relation_bit20"]["DATA_DEF_USE"]["new"],len(delta["tasks"][t]["ctx_in_loop_zero"])] for t in TASKS])
    anon_table=table(["Task","File instances","Actual renamings passed","Original-text fallbacks passed"],
        [[names[t],anon["tasks"][t]["files"],anon["tasks"][t]["statuses"]["renamed"],anon["tasks"][t]["statuses"]["fallback"]] for t in TASKS])
    graph_table=table(["Task","Profile","Nodes","Edges after reflection","Canonical relations","Relation names"],
        [[names[t],p,s["nodes"],s["edges"],s["canonical_relations"],s["relation_names"]] for t in TASKS for p,s in stats[t].items()])
    reach_table=table(["Task","File / first 12 characters of source SHA","Graph node ID","G3R","G3R-T","G4R","Increase"],
        [[names[c["task_id"]],c["file"]+" / "+c["source_sha256"][:12],c["original_graph_node_id"],
          c["profiles"]["G3R"]["total_unique"],c["profiles"]["G3R-T"]["total_unique"],
          c["profiles"]["G4R"]["total_unique"],c["delta_total_unique"]] for c in cases])
    placebo_table=table(["Task","E1 edges","Edges ultimately changed","Groups without rewiring / total","Rows with changed attributes / total"],
        [[names[t],random[t]["total_edges"],random[t]["changed_edges"],
          str(random[t]["zero_switch_partitions"])+"/"+str(len(random[t]["partitions"])),
          str(sum(v["changed_vectors"] for v in permutations[t]["per_relation"].values()))+"/"+str(attrs[t]["rows"])] for t in TASKS])
    report="# EdgeSem EP5 results (2026-11-11)\n\n"
    report+="Based on PROMPTS r12, HEAD "+before["head"]+". This round covered CPU diagnostics and attribute corrections for both node tasks only. It involved no training or GPU use and stopped before EP6.\n\n"
    report+="## EP4 corrections and mandatory conditions\n\n"+attr_table
    report+="""
Natural loops retain the definition under which the target of a back edge dominates its source. After removing all back edges, forward reachability for any def/use block pair rules out a loop-carried flag, except for the approved self-dependency case involving a single graph node. For both tasks, edge_keys matched row by row and the 73 columns other than bit 20 matched bit for bit. The set of active entries for the new bit 20 is a subset of the old set. Bit 20 remains all 0 for other relations. EP4 attributes_attempt3 and its seal retain their original bytes. EP6–EP9 must read both manifests in ep5_v1/attributes.

All-zero candidates 6/14/33/38 entered the core with no_local_support. Bit 15 remains disabled. The core grew from 46 to 50 bits, context stayed at 26 and the original vector retains 74 dimensions. The groups share 69/71/72, so their lengths cannot simply be added. selection.json also stores each task verdict. Endpoint tests for bit 20 found constant values in 26 of 29 source groups (0.896552) and 0 of 49 target groups for reentrancy, and in 27 of 30 source groups (0.9) and 0 of 56 target groups for access control. Both retained the bit in the core. Bit 68 remains in the core with its group.

use_context and its dependent fields remain applicable only to DATA_DEF_USE. Other data relations without a corresponding sink are marked inapplicable. Context is never inferred from a different edge. This diagnostic clarification left the other 73 columns unchanged.

## User-approved decisions and recovery

1. Same-statement loop self-dependencies. Under the explicit exception in §3.3, a self-dependency of the same graph node within a natural loop receives 1. All other edges strictly follow the multiblock reachability rule in §4.7. Distinct nodes in the same block remain forward-reachable.
2. Loop-header context. Exact AST checks identified all 24 reentrancy and 25 access control cases with bit 20=1 and bit 59=0 as outermost for/while headers. Frozen loop.bound considers enclosing loops only, excluding the header itself. The user approved retaining bit 20 and the other 73 bits. The unexplained field in the initial attribute_delta.json retains its historical value. See loop_context_audit.json and the approval record for the final explanation. These cases are resolved and no edges were removed.
3. State initialization callables. The first name-invariance check failed at LogFile state initialization. Frozen L2 also treats state_variable_declaration as callable. The user approved adding this interface type using full AST coordinates and continuing with a new attempt after regression testing.
4. Repeated end_if text. The second check stopped at three end_if nodes in the reentrancy file buggy_15.sol. Identical original text referred to different declarations after anonymization. The user approved inheriting identity only from a unique neg_next parent with an exact if AST anchor and a complete match to the original text. Ordinary nodes still use frozen node_code_view. Other ambiguities still fail. Negative tests cover missing parents, multiple parents and incorrect parent roles.
5. Historical case digests. The first topology run incorrectly compared feature_view.graph_fingerprint with the historical store fingerprint. Original graph file SHA digests already agreed. Diagnostics confirmed that graph_audit.fingerprint and integration.computation_fingerprint both matched the historical value. The entry point now uses those original algorithms and reserves feature_view for before/after invariance checks. After 4 tests passed, the user approved continuation in topology_attempt2.

Both initial anonymization failures, the initial statistics failure, source snapshots and logs remain available. See decisions.json, loop_context_decision.json, anonymous_resume1/2.json and topology_resume1.json for approvals. Frozen modules, original graphs, labels and attribute selection rules were left unchanged throughout these checks.

## Name invariance and coverage

"""+anon_table+"""
Actual renaming covered 54/128 file instances. The original anonymizer fell back to the original text in 74. These fallbacks provide identity controls only. They supply no evidence of nontrivial invariance and cannot establish name independence for all Solidity syntax or complete anonymization coverage. See anonymous_gate_attempt3 for file-level fallback reasons and binding records.

The adapter translates L1 symbols/functions/events, L2 state names and callables, L3 anchors and F3 state_vars strictly through occurrence→declaration→new name mappings. It uses no global name substitution or nearby-line heuristics. Source SHA updates affect only in-memory verification copies. Passing original_names to extract_source preserves legacy constructor identification. Unused diagnostic names are explicitly retained for historical reference and excluded from anonymized linkage.

Under frozen anon_parity, anonymized in-memory source cannot reuse compiler records bound to the original on-disk SHA. Actual renamings use only unchanged pragmas. Fallbacks retain the original records. First verify that recomputation with original names matches the sealed F4/EP5 matrices. Then compare anonymized edge sets and attributes by original graph node identity and edge_key, excluding AST byte offsets that necessarily change. Original-name production inputs remain unchanged. No formal anonymized graphs or training inputs were written.

## Two-hop reachability

All 21 persistent false-negative nodes in the historical persistent_cases.json were aligned by task, file, source SHA, original graph node ID, type and both graph digests. Counts cover directed shortest distances of 1 to 2 hops after production materialize reflection. They exclude the starting node, deduplicate by node and use the union of the four evidence types for the total.

Evidence is fixed to original-name facts. It includes statements/conditions with nonempty external.kinds, statements/conditions with nonempty state.writes, sealed GUARDS source nodes and definitions with node_kind equal to modifier. Only confirmed facts count. Empty lists for unknown cases cannot establish the absence of a vulnerability. Historical predictions select only the documented diagnostic cases and play no role in constructing edges or attributes.

"""+reach_table+"""
Counts increased in 2/6 reentrancy cases. In modifier_reentrancy.sol, node 8498 rose from 5 to 7 with the addition of 8501/8504 (8501 is both an external call and a guard). In reentrancy_bonus.sol, node 12 rose from 3 to 5 with external call 7 and state write 6. Access control showed increases in 0/15 cases. The remaining 19 cases were unchanged. The positive increments prevent the global warning for no increase in any case. The absence of gains for access control remains a limitation.

These changes do not establish detection gains. Equal counts for G3R and G3R-T cannot establish equality of relation parameters or model outputs. See topology_attempt2/reachability.json and the CSV for category counts, node sets, distances and full SHA digests. No labels changed and no difficult cases were removed.

## Edge statistics after reflection

"""+graph_table+"""
See topology_attempt2/<task>/graph_statistics.json for complete edge counts by canonical relation and relation name, and in-degree records by node type. In-degree statistics include parallel edges and nodes of the given type with zero in-degree.
"""
    degree_rows=[]
    for t in TASKS:
        for typ in sorted(stats[t]["G3R"]["indegree_by_node_type"]):
            ss=[stats[t][p]["indegree_by_node_type"][typ] for p in ("G3R","G3R-T","G4R")]
            degree_rows.append([names[t],typ,ss[0]["nodes"]]+["{:.6f}".format(s["mean_indegree"]) for s in ss])
    report+="\n"+table(["Task","Node type","Nodes","G3R mean in-degree","G3R-T mean in-degree","G4R mean in-degree"],degree_rows)
    report+="\nEdge counts after reflection by relation name\n"
    for t in TASKS:
        rels=sorted({r for s in stats[t].values() for r in s["by_relation"]})
        report+="\n"+names[t]+" — \n\n"+table(["Relation","G3R","G3R-T","G4R","G4R-P"],
            [[r]+[stats[t][p]["by_relation"].get(r,0) for p in ("G3R","G3R-T","G4R","G4R-P")] for r in rels])
    report+="""
## Two placebo controls

The fixed seed is 1729. G4R-P rewires only the three E1 edge types by double-edge swaps within files and canonical relations. Swaps preserve each node’s in-degree and out-degree, file membership and source/target types exactly while avoiding self-loops and duplicates. Each group has a fixed attempt budget of edge count ×10. Bounded swaps make no uniform-sampling claim. Randomized edges are marked topology-only to prevent inappropriate reuse of original AST evidence.

G4R-Aπ permutes complete 74-dimensional rows within each relation, allowing cross-file permutations and preserving the multiset. Future reverse edges must copy the corresponding permuted forward vectors. EP6 integration is outside this round. Changes in position and numeric vector values are recorded separately.

"""+placebo_table+"""
After reflection, randomized edges match G4R in canonical edge counts and per-node degrees. All groups with zero swaps, including single-edge groups and stars, are disclosed. Some edges remain unchanged. All-zero recursive_method_call attributes remain zero after permutation. See topology_attempt2 for the complete randomized edges, mappings, group-level change rates and NPZ files.

## Regression and integrity

"""+table(["Suite","Passed","Duration (s)","Receipt"],tests)
    report+="\nAcross the three suites, "+str(total)+" tests passed. The final independent verifier recon/ep5_verify.py records results in artifacts/ep5_v1/verification.json. It checks frozen source and historical artifacts, read-only 8H load, DFG references, attribute differences, all anonymized rows, placebo controls and original document prefixes.\n"
    report+="\nTwo additional development records were retained. A multiblock loop fixture omitted a forward exit edge and passed after correction. A read-only projection diagnostic initially failed to serialize graph feature arrays directly. The partial JSON was retained. Subsequent export to projection_diagnostic_details.json covered only relevant structural fields. Neither case changed frozen inputs.\n"
    commands=[]
    for p in sorted((OUT/"execution").glob("*.json")):
        if p.name.endswith(".started.json"):continue
        r=read(p)
        if "command" in r:commands.append([p.stem,r["exit_code"],round(r["seconds"],2)," ".join(r["command"])])
    report+="\nActual commands (empty CUDA_VISIBLE_DEVICES, other environment settings as in §4.1, log SHA digests in execution receipts)\n\n"+table(["Run","exit","Seconds","Command"],commands)
    report+="""
## Tool failures during finalization

The automated approval service timed out on both initial attempts to write the report generator. The file had yet to be created. No explicit policy rejection was received. Direct WSL access from the sandbox separately returned E_ACCESSDENIED. Short WSL commands and temporary file write/read/delete operations succeeded via normal approval. Work resumed after writing in sections and verifying the complete source. Approval, sandbox and proxy settings remained unchanged. No evidence identified a server-side root cause, and no claim is made that the approval service itself was repaired.

## Stopping point

This round involved no training or GPU use and supports no conclusions about F1 or GPU memory gains. Guards are existing bounded structural facts. Renaming fallbacks and groups that cannot be rewired remain limitations. Stop at EP5 without automatically running EP6 or changing the training protocol. Subsequent batches require authorization under their respective prompts.

The final experiment will use a separate batch on a server with sufficient GPU memory. The current RTX3050 4GiB limit applies only to local development. Artifacts remain in the WSL project directory. No additional large cache was written to drive C. Commit locally without an automatic push to GitHub.
"""
    report_path=ROOT/"scripts/edge_sem/EP5_REPORT.md"
    with report_path.open("x",encoding="utf8") as f:f.write(report)
    write(OUT/"summary.json",dict(passed=True,scope="EP5 CPU-only diagnostics",training_executed=False,gpu_executed=False,
        checks=dict(attributes=ref(OUT/"attributes/summary.json"),delta=ref(OUT/"attribute_delta.json"),
        loop=ref(OUT/"loop_context_audit.json"),anonymous=ref(anon_path),topology=ref(topo_path)),
        tests={n:ref(OUT/"execution"/(n+".json")) for n in ("edge_tests","nodesem_tests","dfg_tests")},
        decisions={n:ref(OUT/(n+".json")) for n in ("decisions","loop_context_decision","anonymous_resume1","anonymous_resume2","topology_resume1")},
        test_total=total,report=ref(report_path),stage6_started=False))
    intro="\n\n## 2026-11-11 EdgeSem EP5 complete — Invariance, reachability and placebo controls (editing AI — Codex)\n\n"
    short=("EP5 completed without training or GPU use. Counts for bit 20 changed from 311→61 for reentrancy and 322→68 for access control. edge_keys and the other 73 columns remained identical. The core grew from 46→50 with all-zero candidates 6/14/33/38. Context stayed at 26 dimensions. EP6–EP9 will read ep5_v1/attributes.\n\n"
        "All 128 instances passed, with 54 actual renamings and 74 original-text fallbacks. Fallbacks provide no evidence of nontrivial invariance. The user approved adaptations for state initialization callables and end_if anchored by a unique neg_next/AST match. Frozen modules remain intact. The 49 loop-header context exceptions were retained. Statistics resumed in a new directory after restoring both historical store digests. All failures, snapshots and approvals remain available.\n\n"
        "Of 21 cases, reentrancy nodes 8498 in modifier_reentrancy.sol and 12 in reentrancy_bonus.sol each gained 2 evidence nodes within two hops. The other 19 were unchanged, including all 15 access control cases. This path diagnostic does not establish detection improvements. The two placebo controls preserve per-node canonical degrees and within-relation attribute multisets, respectively. All unchanged groups and vectors are disclosed.\n\n"
        "Across the three CPU regression suites, "+str(total)+" tests passed. See EP5_REPORT.md, §108 of the training change log and ep5_v1/verification.json. The final experiment will use a separate batch on a server with sufficient GPU memory. The RTX3050 4GiB limit applies only locally. Artifacts remain in WSL. Stop at EP5 and commit locally without an automatic push.\n")
    progress=intro+short+"\n"+attr_table+"\n"+anon_table+"\n"+reach_table+"\n"+graph_table+"\n"+placebo_table+"\n"+table(["Suite","Passed","Seconds","Receipt"],tests)
    progress+="\nImplementation decisions include the same-node self-dependency exception in loops, retaining bit 59 for outermost headers, translating initialization callables by exact AST identity, requiring unique neg_next anchors for ambiguous end_if nodes and using both store digests for historical graphs. See ep5_v1 for approvals, initial failures and new attempts. The report contains full explanations and commands.\n"
    progress+="\nFiles include attrs.py, attr_sources.py, placebo.py, recon/ep5_common, ep5_run, ep5_delta, ep5_loop_context, ep5_anon, ep5_anon_run, ep5_projection_diagnostic, ep5_topology, ep5_verify, ep5_report, test_attrs.py, test_ep5_anon.py, test_ep5_topology.py and test_placebo.py. See the report and topology_attempt2/<task>/graph_statistics.json for per-relation statistics and mean in-degree by node type.\n"
    for name,text in [("HANDOVER.md",intro+short),("scripts/edge_sem/PROGRESS.md",progress),
                      ("docs/training_changes_2026-10-07.md","\n\n# 108. 2026-11-11 EdgeSem EP5 (editing AI — Codex)\n\n"+report)]:
        p=ROOT/name;old=p.read_bytes();r=before["documents"][name]
        assert len(old)==r["bytes"] and hashlib.sha256(old).hexdigest()==r["sha256"]
        with p.open("ab") as f:f.write(text.encode("utf8"))
    print("EP5 report and three append-only records written",flush=True)
if __name__=="__main__":main()
