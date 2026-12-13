"""Render EP0 evidence and bounded conclusions; no change to the design template."""
import ast
import re
from collections import Counter,defaultdict
from .common import ROOT,OUT,ref,read,write

def references():
    rows=[]
    selected={
      "scripts/DFG/dfg_v2/benchmark_v2/runtime_model.py":["make_placebo","validate_registration"],
      "scripts/DFG/dfg_v2/benchmark_v2/checkpoint.py":["build_binding","validate_binding"],
      "scripts/DFG/dfg_v2/diagnostics8c/placebo.py":["copy_common_layer_parameters"],
      "scripts/DFG/dfg_v2/model.py":["_construct","validate_registration"],
      "scripts/DFG/dfg_v2/benchmark_v2/support.py":["gradient_audit","model_support"],
      "scripts/node_sem/facts_guards.py":["_guard","_modifiers","for_node"],
      "scripts/node_sem/facts_ast.py":["resolve_callable"],
      "scripts/DFG/projection.py":["__init__"],
    }
    for name,functions in selected.items():
        tree=ast.parse((ROOT/name).read_text())
        for node in ast.walk(tree):
            if isinstance(node,ast.FunctionDef)and node.name in functions:
                # ast.end_lineno is absent in the mandated Python 3.7 runtime.
                ends=[getattr(n,"lineno",node.lineno)for n in ast.walk(node)]
                rows.append(dict(file=ref(ROOT/name),function=node.name,start=node.lineno,end=max(ends)))
    return rows

def source_table():
    """One row for each of the 73 proposed slots, not a feature encoder."""
    mapping=[
      (0,1,"semantic CFG dominance/postdominance","conditional","Only supported functions and mapped endpoints; preserve unknown CFG."),
      (2,2,"branch AST scope + external.kinds","conditional","Needs branch-specific scan; not a saved scalar."),
      (3,6,"dfg.defs/uses.kind + L2/L3 edge provenance","needs_design_decision","Observed kinds include return; no state/environment in L1 kind. A return-kind policy is missing."),
      (7,14,"exact declaration type / facts_schema.SHAPES","needs_source_join","dfg variable objects have no type/shape; declaration identity join is required."),
      (15,15,"L1 strong/weak metadata","unavailable_zero_as_specified","No such field in sealed L1 evidence; must stay zero, not guess."),
      (16,19,"definition AST + syntax","needs_source_join","syntax bag has assign/add_assign/sub_assign/compound_assign/delete but no declaration/parameter/incdec distinction."),
      (20,20,"CFG backedge path for exact def/use","conditional","Reachability alone does not distinguish a loop-carried reaching definition."),
      (21,21,"CFG path and external-call nodes","conditional","Must join exact endpoints. State declaration READS_STATE source is not an intra-function definition."),
      (22,26,"dfg.to[].sink for exact dependency","needs_source_join","Sink values exist; L2/L3 do not automatically have matching L1 to rows."),
      (27,29,"arith.ops","available","Group +,- / *,/,% / **; identify relevant use."),
      (30,33,"state.writes[].shape + AST access path","needs_design_decision","shape is declaration category (integer/address/mapping/struct_contract...), not scalar vs struct_member access."),
      (34,36,"syntax plus write AST","conditional","Simple/add/sub assignment exist; increment/decrement require explicit AST treatment."),
      (37,39,"external.kinds/value_attached","available","Endpoint facts; endpoint test decides eligibility."),
      (40,40,"external.return_handling","available","unknown is explicit; checked categories require no inference."),
      (41,42,"resolved callee fn_summary and unknown_fields","conditional","Use per-field unknown, not solely group status."),
      (43,48,"in-memory GuardAnalyzer kind and anchor","needs_design_decision","Modifier anchors are invocation nodes, not modifier-body condition nodes."),
      (49,54,"guards.operand_classes","conditional","loop_cond deliberately has empty operands in frozen analyzer; unknown must remain distinct."),
      (55,56,"external.kinds","available","Endpoint context only."),
      (57,58,"order.reachable_from_ext_call","conditional","Check order.status."),
      (59,59,"loop.bound","available","unknown loop bound still means syntactically inside a loop."),
      (60,60,"syntax exit/return","available","Context only."),
      (61,61,"arith.in_unchecked + pragma interval","conditional","Missing/unsupported pragma cannot be treated as pre-0.8."),
      (62,62,"function_ctx.visibility","available","Endpoint context only."),
      (63,63,"order.ext_call_in_loop","conditional","Honor order uncertainty."),
      (64,67,"env_source.code","conditional","Existing 14-key vocabulary; four proposed groups are not exhaustive."),
      (68,68,"semantic CFG support and projection","available","Computed support metadata."),
      (69,69,"dfg.status","available","Nonapplicable empty group is not unknown."),
      (70,70,"order.status","available","Nonapplicable empty group is not unknown."),
      (71,71,"state.status + field-level support","available","Nonapplicable empty group is not unknown."),
      (72,72,"guard_status","available","Unknown is separate from known absence.")
    ]
    result=[]
    for lo,hi,path,status,note in mapping:
        for i in range(lo,hi+1):result.append(dict(index=i,source=path,status=status,note=note))
    assert [r["index"]for r in result]==list(range(73))
    return result

def aggregate(task):
    g=defaultdict(Counter);mods=Counter();audit=Counter();guards_dist=Counter()
    fns=[]
    for row in task["files"]:
        mods.update(row["modifiers"]);audit.update(row["guard_analyzer_audit"])
        guards_dist.update(row["guards_per_statement"])
        fns.extend(row["cfg_functions"])
        for kind,counts in row["guards"].items():g[kind].update(counts)
    return dict(modifiers=dict(mods),modifier_audit=dict(audit),
        guards={k:dict(v)for k,v in g.items()},guards_per_statement=dict(guards_dist),
        cfg_total=len(fns),cfg_supported=sum(f["status"]=="supported"for f in fns),
        postdom_full=sum(f.get("postdominance_full",False)for f in fns),
        semantic_backedges=sum(f.get("semantic_backedges",0)for f in fns),
        unmapped_event_anchors=sum(f.get("unmapped_event_anchors",0)for f in fns),
        unmapped_ast_statements=sum(f["unmapped_ast_statements"]for f in task["files"]),
        anonymous_code_view_pass=sum(f["anonymous_projection"]["code_view_same_ast_to_hcg"]for f in task["files"]),
        anonymous_direct_pass=sum(f["anonymous_projection"]["direct_original_graph"]["passed"]for f in task["files"]),
        pragma_pre08=sum(f["pragma_interval"].get("pre_08")is True for f in task["files"]),
        pragma_unknown=sum(f["pragma_interval"].get("pre_08")is None for f in task["files"]))

def main():
    inv=read(OUT/"inputs.json");attrs=read(OUT/"attribute_sources.json");calls=read(OUT/"call_classification.json")
    tasks={tid:read(OUT/(tid+".json"))for tid in inv["tasks"]}
    ag={tid:aggregate(t)for tid,t in tasks.items()}
    cpu={n:read(OUT/("cpu_"+n+".json"))for n in "ABC"}
    changes=[
      dict(id="D-01",impact="EP3 blocker",finding="Modifier _anchor is modifier_invocation, not the guard statement in its body; all modifier records unmapped.",
           proposal="Later add an EdgeSem-local read-only provenance resolver using frozen binding/guard logic; do not edit NodeSem. Requires approval before implementation."),
      dict(id="D-02",impact="EP1/checkpoint integration blocker",finding="Existing checkpoint.validate_binding imports frozen runtime registration; neither G3R nor G3R-T can pass typed deep validation.",
           proposal="An EdgeSem-local binding adapter must dispatch to its own registration. A profile string alone is insufficient. No bypass implemented."),
      dict(id="D-03",impact="EP4 source/schema blocker",finding="L1 kind includes return; variable facts lack declaration type; state.writes.shape describes root declaration type rather than scalar/member access.",
           proposal="Decide return-kind mapping and exact declaration/access joins before attribute implementation; do not silently coerce or broaden schemas."),
      dict(id="D-04",impact="EP4 applicability clarification",finding="READS_STATE starts at a state declaration; intra-function def-to-use path is not directly defined for that source.",
           proposal="Specify applicability/unknown handling for cross-call attribute on READS_STATE; do not invent a reaching definition."),
      dict(id="D-05",impact="EP5 integration prerequisite",finding="Renamed source cannot be checked against unchanged original code text by Projector.",
           proposal="Reuse existing temporary node_code_view for parity only; all 384 task/file identities pass; formal graph stays original."),
      dict(id="D-06",impact="documentation",finding="Section 1.4 gives contract LR values; node tasks use initial_lr=.0002/max_lr=.005/div_factor=25.",
           proposal="Bind future execution to task-specific sealed configuration; r3 introduction already acknowledges node max_lr."),
    ]
    result=dict(version="edgesem-ep0-recon-v1",scope="read-only evidence and bounded CPU probes",
        status="EP0 complete; design discrepancies prevent automatic EP1 continuation",
        inputs=ref(OUT/"inputs.json"),task_summaries=ag,attribute_slots=source_table(),
        interfaces=references(),discrepancies=changes,cpu=cpu,
        parameters=dict(cf_back={tid:dict(enable=t["cf_back_enable_threshold50"],mapped_next_line=t["cf_back_existing_next_line"])for tid,t in tasks.items()},
            bit15_available=False,typed_sparse_sharing=False),
        artifact_refs=[ref(p)for p in sorted(OUT.glob("*.json"))],
        no_formal_training=True,no_gpu=True,no_new_semantic_graph=True,
        final_server_intent="Final experiments will use a sufficiently provisioned server in a separate batch; RTX3050 4GiB is only the local development constraint.")
    write(ROOT/"scripts/edge_sem/recon.json",result)
    lines=["# EdgeSem EP0 preliminary investigation (Codex)","",
      "Dated 2026-11-10. Based on PROMPTS r3, shared context §4.1 and EP0 §4.2. Actual HEAD "+inv["head"]+".",
      "This round completed input verification, semantic and edge statistics for four tasks and three CPU probes. Formal training runs, optimizer steps and GPU runs numbered 0, 0 and 0 respectively. No F4, edge features or production models were generated. Completion of EP0 does not establish acceptance of all subsequent design decisions.",
      "All machine-readable evidence is in recon.json and artifacts/ep0_v1/. Every path derives from a verified historical manifest or plan. The probes loaded no historical pt weights. Regression tests retained existing synthetic serialization cases.","",
      "## 1. Input identity and historical configurations","",
      "8H plan SHA — "+inv["plan"]["sha256"]+" / plan.seal SHA — "+inv["seal"]["sha256"]+".",
      "Graph store SHA — "+inv["store"]["sha256"]+" / store.seal SHA — "+inv["store_seal"]["sha256"]+".",
      "inputs.json itemizes F0/F3, source code, L1–L3 evidence, anonymized feature manifests/NPZ files, grouped folds, label_view, zero-step preparation manifests and historical G3R receipts for all four tasks. SHA verification preceded use of every file. Anonymized inputs served only to verify historical 8H integration. User approval is still required for a new primary view.",
      "Historical node settings were initial_lr=0.0002, max_lr=0.005 and div_factor=25. Contract settings were 0.0005, 0.01 and 20. See inputs.json for the remaining fields, including schedule/max epoch 50/50, patience 7, delta 0.001, hidden 128, 2 layers, 8 heads, shared_projection and mean. Verification used actual task configurations independently of this abbreviated description.","",
      "| Task | Epochs completed (by fold, 1-based count) | Best epoch (1-based) |","|---|---|---|"]
    for tid,t in inv["tasks"].items():
        lines.append("|"+tid+"|"+str([r["epochs_completed"]for r in t["run_epochs"]])+"|"+str([r["best_epoch_one_based"]for r in t["run_epochs"]])+"|")
    lines+=["","The original best/last fields use 0-based indices. Receipts and final_result/history/effective_config were read to verify hashes and epoch counts. Model selection did not use predictions. Subtracting completed epochs from 50 estimates additional P2 epochs but cannot predict actual server runtime.","",
      "## 2. Edge types, direction and parameter counts","",
      "| Task | Stored canonical relations | G3R merge | typed | Additional parameters per layer | Typed relations with <20 edges |",
      "|---|---:|---:|---:|---:|---:|"]
    for tid,t in tasks.items():
        c=t["graph_counts"];lines.append("|{}|{}|{}|{}|{}|{}|".format(tid,len(c["raw"]),len(c["merge"]),len(c["typed"]),c["added_parameters_per_layer"],len(c["typed_sparse_lt20"])))
    lines+=["","Each task JSON lists canonical relations and edge counts before reflection, after basic reflection, under G3R and under typed. Same-type merges and reverse keys colliding with existing forward keys are listed separately. The typed variant exists only in probe memory. Stored graphs remain unchanged. The parameter difference is ΔR×(2×8×16²+8). The two-layer backbone difference is 2 times this value. Sparse relations remain distinct and intact.","",
      "## 3. CFGs, back edges and projection","",
      "| Task | Total with function bodies | CFG/dominance support | Full postdominance coverage of finite exit paths | Semantic back edges | Corresponding next_line | cf_back |",
      "|---|---:|---:|---:|---:|---:|---|"]
    for tid,t in tasks.items():
        a=ag[tid];lines.append("|{}|{}|{}|{}|{}|{}|Disabled|".format(tid,a["cfg_total"],a["cfg_supported"],a["postdom_full"],a["semantic_backedges"],t["cf_back_existing_next_line"]))
    lines+=["","The analysis reused the FileCFG legacy CFGBuilder→V2CFGBuilder path and version metadata because this path shares event anchors with sealed L1 and NodeSem. All CFG blocks were retained. Dominance was computed from entry. A natural back edge requires its target to dominate its source. Projection traverses only event-free blocks to find the nearest event, then matches HCG by exact AST anchor. Counts include only next_line edges already in the original graph. Source line numbers played no role in identifying back edges.",
      "Postdominance computation connects reachable real exits to a virtual exit for analysis. Coverage is limited to finite paths reaching an exit and does not prove termination of all executions. Unsupported functions, missing event anchors and unprojected AST statements are recorded per file. All tasks had fewer than 50 eligible next_line back edges, disabling cf_back under the predefined rule.",
      "Anonymized source was reconstructed in memory from sealed 8G replacement records without additional file writes. Projector rejects graphs paired directly with original code text. After using the existing node_code_view to adjust only the code in a temporary copy, AST ID mappings to original graph nodes agreed exactly for 384/384 task files. This check neither adds an anonymized experiment nor establishes full edge-semantic invariance.","",
      "## 4. Feasibility of new relations (counts only)","",
      "| Task | MOD_APPLY candidates/bindings/graph endpoints | CALL_SITE unique bindings/graph endpoints | GUARDS records/mappable records/deduplicated edges |",
      "|---|---|---|---|"]
    for tid,t in tasks.items():
        a=ag[tid];m=a["modifiers"];c=calls[tid]["total"];gr=a["guards"]
        lines.append("|{}|{}/{}/{}|{}/{}|{}/{}/{}|".format(tid,m.get("invocations",0),m.get("unique_definition",0),m.get("both_endpoints",0),c["resolved_internal"],c["projected_internal"],sum(x["records"]for x in gr.values()),sum(x.get("mapped",0)for x in gr.values()),t["prospective_relations"]["GUARDS"]["unique_forward"]))
    lines+=["","Expected counts including REV equal the deduplicated forward edge count ×2 per class. See prospective_relations for each task for canonical details. MOD_APPLY binding counts and GuardAnalyzer.audit are reported separately. The former covers definition identity binding only. The latter also checks placeholders, parameters and guards. They require distinct success criteria.",
      "CALL_SITE classifies all expressions by separating built-ins, events, type conversions, libraries and member calls before reporting internal function resolution. The initial coarse scan included built-ins such as require in unknown. Final denominators follow call_classification.json. Both node tasks had 13 unresolved overloads and 3 unresolved super calls each. The conditional projection rates of 180/182 and 186/188 cannot be interpreted as overall internal call recall.",
      "See JSON for complete GUARDS distributions by kind and count per statement. Modifier records numbered 616 for reentrancy nodes and 715 for access control nodes. Both currently have 0 mappings. The actual _anchor is modifier_invocation. Mappable ordinary guards cannot compensate for missing modifier sources. The estimated GUARDS size includes only the currently mappable set. The planned modifier edges remain incomplete.","",
      "## 5. Sources of the 73 attribute bits","",
      "recon.json.attribute_slots lists the source, status and limitations for each bit. attribute_sources.json documents fact fields, observed enumerations and L1 evidence keys for all four tasks.",
      "- L1 has no strong/weak update marker. Bit 15 remains 0 under the template, which does not prove that every edge represents a strong update.",
      "- Observed dfg variable kinds include local, parameter and return. The four template classes do not specify return. Objects contain only var/kind/from_offset, with no type field.",
      "- state.writes.shape represents declared types such as integer/address/mapping/array/struct_contract. It cannot directly represent scalar/mapping/array/struct_member access patterns. syntax also lacks explicit representations of all decl/param/incdec distinctions.",
      "- The READS_STATE source is a state declaration. Treating it directly as an intraprocedural def for cross-call path checks would require clarification of applicability.",
      "- env_source values and counts per file were recorded individually. Pragmas were parsed with frozen interval. Missing or unsupported cases remain unknown without guessing compiler versions.",
      "- AST identities in graph DOT labels serve only for exact Projector alignment. Vulnerability labels do not determine relations. CPU probe B reads frozen L-audit labels separately for supervised loss.","",
      "## 6. CPU integration probes","",
      "A — A fresh G3R anchor model for reentrancy nodes in fold0 was used to reconstruct the DGL graph and layers exactly and copy all parameters. State digests matched. Evaluation forward passes matched bit for bit, with maximum absolute difference 0.",
      "B — The typed model had 220 canonical relations and "+str(cpu["B"]["parameter_count"])+" parameters. A single cross-entropy backward pass used the "+str(cpu["B"]["inner_train_nodes"])+" nodes in frozen inner_train, with optimizer steps=0. All copied relation rows matched bit for bit. Finite forward/backward checks and frozen gradient_audit passed. Relations without training support were retained with 0 gradients.",
      "The shallow schema and gradient checks in B do not establish checkpoint acceptance. Deep verification reported Graph/schema mismatch for dfg_profile=G3R and Unknown DFG v2 profile for G3R-T. Historical checkpoint.validate_binding compares task/profile/reducer/layer_impl first, then calls frozen runtime_model.validate_registration and verifies canonical relations, auxiliary nodes, initial SHA, configuration and graph/folds/labels/label_view/feature_view/feature_npz references. EdgeSem requires an independent binding adapter. Leave the existing allowlist intact and do not misrepresent the profile as G0P.",
      "C — Random same-file endpoints approximate only the current mappable G4R scale of {} canonical relations, {} directed edges and {} parameters. A CPU train-mode forward pass with autograd took {:.3f} seconds. Pre-forward RSS was {:.2f} MiB, sampled peak {:.2f} MiB, increment {:.2f} MiB and process high-water mark {:.2f} MiB.".format(cpu["C"]["relations"],cpu["C"]["edges"],cpu["C"]["parameter_count"],cpu["C"]["seconds"],cpu["C"]["rss_before_forward_bytes"]/2**20,cpu["C"]["peak_sampled_rss_bytes"]/2**20,cpu["C"]["incremental_forward_rss_bytes"]/2**20,cpu["C"]["process_high_water_rss_bytes"]/2**20),
      "C excludes unmappable modifier guards, future edge attribute activations, backward passes and Adam state. Random new relations use ordinary constructor initialization for memory estimation alone. They provide no evidence of r3 initialization acceptance or predictive performance. CPU RSS cannot be converted into GPU memory usage. The formal GPU probe remains scheduled for EP7.",
      "See recon.json.interfaces for exact line ranges and file SHA digests of integration functions. No frozen entry point was monkeypatched.","",
      "## 7. Discrepancies requiring further decisions",""]
    for d in changes:lines.append("- **"+d["id"]+" "+d["impact"]+"** — "+d["finding"]+" "+d["proposal"])
    lines+=["","This round retains the discrepancies, leaves PROMPTS and the frozen analyzer unchanged and stops before EP1. D1 primary view, D2 training protocol and D3 seven-class freeze rules still await user confirmation. EP0 results confer no training authorization.","",
      "## 8. Execution, regression and limits","",
      "Commands ran in mando with CUDA_VISIBLE_DEVICES='', PYTHONDONTWRITEBYTECODE=1 and OMP/MKL=2. Each execution/*.started.json records the actual command. Corresponding *.json files record exit code, duration and log SHA.",
      "Execution order was python -B -m scripts.edge_sem.recon.inventory, semantic --task <four_tasks>, attributes, calls, model_probe --probe A/B/C, followed by pytest in three directories and doc_check. Exclusive output creation protects successful artifacts against overwrites.",
      "All development integration errors were retained. They concerned the original STATEMENTS import location, the -- separator in the run wrapper, an empty dfg group for auxiliary nodes, missing psutil in mando (Linux/proc used without installing dependencies), and metadata preventing treatment of split as a three-way list. Only the new investigation scripts were corrected. There were no production training failures or automatic retries. Successful probes were not repeated.",
      "See artifacts/ep0_v1/verification.json for verification results and acceptance of frozen source and document prefixes. Scripts and reports are committed locally without an automatic push.",
      "The final experiment will use a separate batch on a server with sufficient GPU memory. The RTX3050 4GiB limit applies only to local development. This round did not deploy or validate a server. Local and server results remain separate."]
    p=ROOT/"scripts/edge_sem/RECON.md"
    with p.open("x",encoding="utf8")as f:f.write("\n".join(lines)+"\n")
    print("EP0 report rendered",flush=True)

if __name__=="__main__":main()
