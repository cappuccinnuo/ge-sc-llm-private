"""Append EP0b measurements while preserving EP0 and frozen evidence."""
import hashlib
from collections import defaultdict
from .common import ROOT, ref, read, write, checked
from .ep0b_common import OUT, TASKS


def pct(value):
    return "Not estimable" if value is None else "{:.2%}".format(value)


def append_checked(name, addition, baseline):
    path=ROOT/name
    raw=path.read_bytes()
    expected=baseline["documents"][name]
    assert len(raw)==expected["bytes"] and hashlib.sha256(raw).hexdigest()==expected["sha256"],name
    with path.open("a",encoding="utf8") as stream:
        stream.write(addition)


def describe():
    before=read(OUT/"before.json")
    guards={t:read(OUT/("guards_"+t+".json"))for t in TASKS}
    calls={t:read(OUT/("calls_refined_"+t+".json"))for t in TASKS[:2]}
    attrs={t:read(OUT/("attributes_"+t+".json"))for t in TASKS[:2]}
    summary=dict(version="ep0b-v1",input_head=before["head"],prompt=before["prompt"],
        status="EP0b measurements complete; registered CALL_SITE gate failed",
        next_stage_authorized=False,training_runs=0,graphs_written=0,attribute_vectors_written=0,
        guard_equivalence=dict(passed=True,function_instances=sum(r["counts"]["functions_checked"]for r in guards.values())),
        guards={},calls={},attributes={},tests={},revisions=ref(OUT/"revisions/call_diagnostic_revision.json"))
    modifiers={}
    for task,report in guards.items():
        summary["guards"][task]={k:report[k]for k in ("counts","unique_modifier","unique_nonmodifier","unique_combined","with_reverse","incoming_distribution")}
        detailed=[]
        for row in report["files"]:
            groups={}
            for fn in row["functions"]:
                for record in fn["records"]:
                    group=groups.setdefault(tuple(record["modifier"]),dict(anchors=set(),mapped=set(),sources=set(),applications=0))
                    ident=tuple(record["inner_anchor"])
                    group["anchors"].add(ident)
                    group["applications"]+=1
                    if record["graph_node"] is not None:
                        group["mapped"].add(ident)
                        group["sources"].add(record["graph_node"])
            for k,g in groups.items():
                detailed.append(dict(file=row["file"],source=row["source"],modifier=list(k),
                    distinct_inner_anchors=len(g["anchors"]),mapped_inner_anchors=len(g["mapped"]),
                    applied_guard_records=g["applications"],
                    prospective_modifier_edges=sum(p["modifier"] and p["source"] in g["sources"]for p in row["prospective_pairs"])))
        modifiers[task]=detailed
    write(OUT/"modifier_mapping_summary.json",modifiers)
    changes,examples={},{}
    for task,report in calls.items():
        summary["calls"][task]=report["summary"]
        old=read(OUT/("calls_"+task+".json"))
        assert old["ep0_call_sites"]==report["ep0_call_sites"]
        delta=[];grouped=defaultdict(list)
        for a,b in zip(old["edges"],report["edges"]):
            keys=("file","relation","source_node","target_node","edge_key")
            assert all(a[k]==b[k]for k in keys) and a["covered"]==b["covered"]
            if a["category"]!=b["category"]:
                delta.append(dict(identity={k:b[k]for k in keys},old=a["category"],new=b["category"],new_candidates=b["expression_candidates"]))
            if not b["covered"]:
                grouped[(b["relation"],b["category"])].append(b)
        changes[task]=delta
        examples[task]={r+":"+c:rows[:3]for (r,c),rows in grouped.items()}
        for relation in ("internal_call","external_call"):
            rows=[e for e in report["edges"]if e["relation"]==relation]
            summary["calls"][task][relation]["unique_function_pairs"]=len({(e["source_node"],e["target_node"])for e in rows})
            summary["calls"][task][relation]["covered_unique_function_pairs"]=len({(e["source_node"],e["target_node"])for e in rows if e["covered"]})
        summary["calls"][task]["unique_ep0_statement_pairs"]=len({(r["source_node"],r["target_node"])for r in report["ep0_call_sites"]if r["projected"]})
    write(OUT/"call_category_changes.json",changes)
    write(OUT/"call_gap_examples.json",examples)
    for task,report in attrs.items():
        part=dict(counts=report["counts"],shape_differences=report["all_shape_differences"],rates={})
        for relation in ("DATA_DEF_USE","READS_STATE","WRITES_STATE"):
            c=report["counts"][relation+"_value_shape"];total=sum(c.values())
            part["rates"][relation]=dict(total=total,resolved=c.get("resolved",0),multiple=c.get("multiple_declarations",0),success_rate=c.get("resolved",0)/total if total else None)
        summary["attributes"][task]=part
    for name,count in (("regression_edge_sem2",34),("regression_node_sem",1353),("regression_dfg_v2",2653)):
        receipt=read(OUT/"execution"/(name+".json"))
        assert receipt["exit_code"]==0
        checked(receipt["log"])
        summary["tests"][name]=dict(passed=count,receipt=ref(OUT/"execution"/(name+".json")))
    summary["test_total"]=sum(r["passed"]for r in summary["tests"].values())
    names=["guards_"+t+".json"for t in TASKS]
    names+=["calls_refined_"+t+".json"for t in TASKS[:2]]
    names+=["attributes_"+t+".json"for t in TASKS[:2]]
    summary["evidence_refs"]=[ref(OUT/n)for n in names]
    summary["measurement_limits"]=[
        "Coverage counts HCG multigraph edges, not call expressions; exact source-owner and target identity are required.",
        "Spelling locates gap candidates only; uncertain matching expressions remain in the denominator.",
        "No expression means no corresponding parsed callee after frozen postfix inspection, not proof the HCG is wrong.",
        "Library, super, modifier and unresolved expressions remain in the registered adjusted denominator.",
        "source_lines/target_lines are frozen HCG coordinates; expression lines and byte anchors are raw-source coordinates.",
        "No production graph or attribute vector is built. Modifier equivalence is within frozen analyzer support.",
        "Final experiments will run on a sufficiently provisioned server; local RTX3050 4GiB is development only; no server deployed here."]
    write(OUT/"summary.json",summary)

    lines=["\n\n## 9. EP0b — Review of modifier provenance and call coverage (Codex, 2026-11-10)\n",
      "Based on PROMPTS r4, input HEAD "+before["head"][:8]+". EP0 inputs and artifacts remain intact. New outputs are in ep0b_v1. The final analysis uses summary.json and calls_refined_*. Initial calls_* files and revised source were retained. Work covered parsing and counting only, without graph construction or training.\n",
      "### 9.1 Sources within modifiers\n",
      "guard_source.py reproduces the binding and filtering steps of frozen _modifiers and calls _scope/_bindings/_lexical/_require/_guard. The required list interface returns record, invocation and inner_anchor. The auxiliary inspect_modifier_guards returns unresolved/audit for acceptance checks without changing the frozen audit or modifier cache. The file header identifies the source line range and SHA.\n",
      "Across 12285 function instances in the four tasks, including bodyless declarations, per-function record sequences, order, unresolved counts and audit increments matched exactly. Expansion by statements protected under for_node yielded the following counts.\n",
      "|Task|Function instances|Modifier record mappings|Deduplicated modifier edges|Non-modifier edges|Total forward GUARDS|Estimated including REV|\n|---|---:|---:|---:|---:|---:|---:|"]
    for task in TASKS:
        r=guards[task];c=r["counts"]
        lines.append("|{}|{}|{}/{}|{}|{}|{}|{}|".format(task,c["functions_checked"],c.get("modifier_mapped",0),c.get("modifier_records",0),r["unique_modifier"],r["unique_nonmodifier"],r["unique_combined"],r["with_reverse"]))
    lines+=["\nAll inner_anchor mapping rates were 100%, with no failures. See modifier_mapping_summary.json for distinct anchors, application records and estimated edges by modifier. See summary.json.guards for the per-statement distribution of incoming edges including 0. The maximum across the two node tasks was 13. Record counts are separate from deduplicated edge counts. Cases with multiple placeholders, missing bindings or argument mismatches retain the original fallback behavior without extending semantic coverage.\n",
      "### 9.2 CALL_SITE coverage and stopping threshold\n",
      "Each HCG multiedge (f,g,key) counts as covered only if an (s→g) edge exists under the original EP0 criteria and s belongs exactly to f. Counts of function-level multiedges, unique function pairs, call expressions and statement-level edges cannot be subtracted directly from one another.\n",
      "|Task|internal_call edges|Covered|Raw coverage|Excluded without expression|Adjusted coverage|80% threshold|\n|---|---:|---:|---:|---:|---:|---|"]
    for task in TASKS[:2]:
        r=summary["calls"][task]["internal_call"]
        lines.append("|{}|{}|{}|{}|{}|{}/{} = {}|Failed|".format(task,r["edges"],r["covered"],pct(r["coverage"]),r["no_expression_excluded"],r["covered"],r["adjusted_denominator"],pct(r["adjusted_coverage"])))
    lines+=["\nUncovered internal_call counts by category follow. Representative files, line numbers and expressions appear only in artifacts.\n","|Category|Reentrancy nodes|Access control nodes|\n|---|---:|---:|"]
    categories=[("overload","Overload"),("super","super"),("modifier","Modifier endpoint"),("library_using","Library/using"),("no_call_expression","No matching expression found"),("multiple_declarations","Same-name candidate with multiple declarations"),("state_initializer","State variable initialization"),("modifier_argument","Modifier invocation argument"),("other","Other")]
    for k,label in categories:
        lines.append("|{}|{}|{}|".format(label,summary["calls"][TASKS[0]]["internal_call"]["categories"].get(k,0),summary["calls"][TASKS[1]]["internal_call"]["categories"].get(k,0)))
    lines+=["\nSame-name expressions locate gaps without establishing binding to HCG targets. In particular, same-name external member calls may belong to different objects. Uncertain items remain in the denominator. The frozen AST wraps unary/binary context into the callee. Frozen _postfix localization reclassified 66 reentrancy and 55 access control cases, including external_call, from the initial no-expression category to other. Of these, 30/31 were internal_call cases. Coverage flags and EP0 candidates remain identical. See revisions and call_category_changes.json for revised SHA digests and individual changes.\n",
      "external_call is reported separately. EP0 candidates correspond to 7/707 reentrancy calls and 6/688 access control calls. Most remaining cases are library or external member calls outside the current internal call subset and do not enter the internal call threshold. Unique internal_call function pairs total 396/530, of which 146/164 are covered. EP0 has 180/186 unique statement-level edges. Parallel edges and multiple statements invoking one function account for differences in counts.\n",
      "**CALL_SITE missed the preregistered threshold. Stop and report without automatically advancing to EP1/EP2.** The metric measures correspondence between the restricted subset and the original authors’ HCG. It cannot estimate true internal call recall. Do not remove library, super or unknown cases to reach 80%. Missing expressions do not prove errors in the original graph. Review scope exclusions, uniquely bindable calls with unsupported AST shapes and disputed HCG correspondences before deciding on EP2 revisions. This round makes recommendations only. The threshold remains unchanged.\n",
      "### 9.3 Feasibility of r4 attribute sources\n",
      "The denominator counts variable evidence on existing data edges. A single edge may carry multiple evidence records. L1 variables come from the frozen declaration table via full symbol identities. Under r4, match identifiers at the target statement and apply root_binding. L2 uses sealed variable names. Resolve WRITES_STATE at the source statement. Missing matches or any unresolved match remain unknown without type inference by guesswork.\n",
      "|Task|Relation|Type resolved|Success rate|Multiple declarations|\n|---|---|---:|---:|---:|"]
    for task in TASKS[:2]:
        for relation,r in summary["attributes"][task]["rates"].items():
            lines.append("|{}|{}|{}/{}|{}|{}|".format(task,relation,r["resolved"],r["total"],pct(r["success_rate"]),r["multiple"]))
    lines+=["\n|Task|decl_or_param|assign|compound|incdec_or_delete|unknown|\n|---|---:|---:|---:|---:|---:|"]
    for task in TASKS[:2]:
        c=attrs[task]["counts"]["def_kind_edge_evidence"]
        lines.append("|{}|{}|{}|{}|{}|{}|".format(task,*[c.get(k,0)for k in ("decl_or_param","assign","compound","incdec_or_delete","unknown")]))
    lines+=["\nUnknown def_kind counts are 47/4200 (1.12%) and 49/5168 (0.95%). Unique definition-node and variable pairs are reported separately to avoid repeated counting at high fan-out.\n",
      "|Task|write_access plain|indexed|member|other/unknown|\n|---|---:|---:|---:|---:|"]
    for task in TASKS[:2]:
        c=attrs[task]["counts"]["write_access_event"]
        lines.append("|{}|{}|{}|{}|{}|".format(task,c.get("plain",0),c.get("indexed",0),c.get("member",0),c.get("other",0)+c.get("unknown",0)))
    lines+=["\nToken-based write counts for assign/increase/decrease/other were 1783/236/209/26 for reentrancy and 680/36/36/15 for access control. The expression x = x + 1 remains assign. Other compound operators receive no inferred increase/decrease classification. The sets of actual type differences under shape_safe were empty for both tasks. Negative tests such as addressBook passed. This batch showed no actual type classification changes. See attributes_* for all type names and individual evidence records. No 73-dimensional vectors were generated.\n",
      "### 9.4 Acceptance and limits\n",
      "CPU tests passed for EdgeSem 34, NodeSem 1353 and DFG v2 2653, totaling 4040. See execution for actual commands, environment, timings, exit codes and log SHA digests. verification.json checks frozen source, _code_refs, 8H archive loading, inputs/EP0 artifacts and original byte prefixes of four documents. No HGT training, GPU execution, historical model weight loading, new graphs or attribute vectors were involved.\n",
      "The final experiment will use a separate batch on a server with sufficient GPU memory. The RTX3050 4GiB constraint applies only to local development. This round did not deploy or validate a server. This read-only task granted no approval for the primary view D1, P2 or related decisions.\n"]
    append_checked("scripts/edge_sem/RECON.md","\n".join(lines),before)

    handover="""\n\n## 2026-11-10 EdgeSem EP0b complete, CALL_SITE threshold missed (editing AI — Codex)

Under PROMPTS r4, completed analysis of sources within modifiers, call coverage and attribute counts. guard_source.py and frozen _modifiers agreed exactly on record sequences and unresolved/audit across 12285 function instances in four tasks. All 616/715 modifier guards in the two node tasks mapped exactly. Estimated forward GUARDS totals were 6921/4502 (counts only).

internal_call coverage was 178/464 and 197/591. Excluding 76/76 cases without expressions yielded 45.88%/38.25%, below the preregistered 80%. Stop at EP0b without automatically implementing subsequent call edges or training. Review scope exclusions, AST shapes and HCG correspondence. Diagnostic classification corrected localization of calls in negated or compound contexts. Initial outputs, source and individual changes remain available. EP0 candidates and thresholds are unchanged.

Type resolution under r4 succeeded in 89.57%–99.03% of cases. Unconfirmed cases remain unknown. No actual shape_safe differences were observed. Negative tests passed. All 34+1353+2653=4040 tests passed. Frozen code/inputs and EP0 artifacts remain intact. See RECON.md §9, ep0b_v1/summary.json and verification.json.

The final experiment will use a separate batch on a server with sufficient GPU memory. The local RTX3050 4GiB constraint applies only to development. This round involved neither server deployment nor training. Commit locally without an automatic push.
"""
    append_checked("HANDOVER.md",handover,before)
    progress="""\n\n## EP0b — Modifier provenance and CALL_SITE coverage (Codex, 2026-11-10)

Based on r4/§4.1 and input HEAD 0ddbb07e. The authorized fast-forward synchronization found the remote already up to date. Added guard_source.py, recon/ep0b_{common,run,guards,calls,attributes,report,verify}.py and two test files. Created a separate ep0b_v1. Only §9 was appended to RECON. Existing ep0_v1 and recon.json remain intact.

The list API returns record/invocation/inner_anchor. Auxiliary inspect_modifier_guards supports unresolved/audit verification without changing the original audit/cache. All 12285 function instances matched individually. Node modifier mappings were 616/616 and 715/715, with 6921/4502 total deduplicated GUARDS. Contract mappings were 1346/1346 and 1398/1398, with totals of 10172/8098. Per-modifier results and per-statement incoming-edge distributions were retained.

Internal call coverage was 178/464 and 197/591. Excluding 76/76 cases without expressions yielded 45.88%/38.25%, below 80%. External calls are separate at 7/707 and 6/688. Initial diagnostics missed unary/binary callee suffixes. Only candidate localization changed via frozen _postfix, moving 121 cases from no expression to other. Historical outputs, source and changes remain available. Exact coverage and the 180/186 EP0 statement edges are unchanged. Neither resolution scope nor threshold changed.

Attribute counts follow r4. Success rates range from 89.57%–99.03%, with 0 multiple declarations and no guesses for unknown cases. Unknown def_kind counts were 47/4200 and 49/5168. All write_access cases were plain/indexed/member. No actual shape_safe differences occurred. Negative tests passed. No attribute vectors were generated.

Actual test commands appear in execution. CPU pytest -q -p no:cacheprovider ran separately for edge_sem/tests, node_sem/tests and DFG/dfg_v2/tests, with 34+1353+2653=4040 passing. See verification.json for doc_check, frozen SHA, _code_refs, 8H.load, EP0 artifacts and original document prefix checks.
EP0b is complete. CALL_SITE missed its threshold. Stop further implementation and submit for review without independently changing EP2 or starting training. The final experiment will use a server with sufficient GPU memory. The local 4GiB machine serves development only. Commit locally without an automatic push.
"""
    append_checked("scripts/edge_sem/PROGRESS.md",progress,before)
    training="""\n\n## 100. 2026-11-10 EdgeSem EP0b provenance equivalence and call coverage (editing AI — Codex)

### Version, authorization and scope

The user requested completion of EP0b. PROMPTS r4, the shared context and individual requirements were reviewed first. Input was edge-sem@0ddbb07e. The previously approved git pull --ff-only origin edge-sem via Windows Git and the existing proxy returned Already up to date. The status of primary view D1, training protocol D2 and D3 remained unchanged. Independent ep0b_v1 uses exclusive writes. Historical EP0, DFG, NodeSem, original authors’ code and sealed inputs remain intact. Only §9 was appended to RECON. No HGT fitting, GPU use, historical weight loading, new graphs or attribute vectors were involved.

### Guard provenance implementation and acceptance criteria

The guard_source.py header cites facts_guards.py lines 333–383 and SHA bb2bad3e65aab2e35a88955b7cc33d53ec324471156cca2f6987b377d24fbda5. Only the _modifiers control steps were copied, calling frozen _scope, _bindings, _lexical, _require, _guard and children/unwrap/walk. Rules 1/2/3 are retained and 5/5p are constructed under the original rules. Internal fields are removed from record. The additional outputs are invocation and inner_anchor. The required list interface carries no global counts. Separate inspect_modifier_guards returns unresolved/audit without writing to the original analyzer.audit or modifier cache. The original semantics are retained.

Per-function comparisons covered order, fields and counts of public records, unresolved values and audit increments. All matched for 2283 reentrancy node, 2206 access control node, 4035 reentrancy contract and 3761 access control contract instances, totaling 12285. The modifier subsequence for each for_node also matched in order. Using inner anchors as specified mapped all 616/715/1346/1398 records. Combining 616/715/1344/1397 unique forward modifier edges with 6305/3787/8828/6701 non-modifier edges yielded 6921/4502/10172/8098. Records retain distinct anchors, application records and estimated edges per modifier and distributions of incoming edges per statement. The maximum for node tasks was 13. Multiple placeholders, missing bindings and argument mismatches retain their original fallbacks.

### CALL_SITE diagnostics, revisions and threshold

The analysis reused EP0 STATEMENTS, owned_nodes and classify/resolve_callable without expanding the internal call set. The 182/188 uniquely bound expressions yielded 180/186 statement-level edges, matching EP0. Each HCG multiedge (f,g,key) was checked by exact owner and callee graph identities. Name matches alone were insufficient.

Initial gap diagnostics read callee names directly. Source spot checks showed that the frozen grammar embeds negated or compound contexts in the callee, causing some real expressions to be classified as missing. call_diagnostic_v1.py and calls_*.json were retained. Only diagnostic localization switched to frozen sem._postfix. New tests passed before calls_refined_* generation. In all, 66 reentrancy and 55 access control cases, including external_call, moved from no expression to other, including 30/31 internal_call cases. Coverage flags, EP0 candidates and thresholds remain unchanged. Old and new source SHA digests and individual changes are sealed in revisions and call_category_changes.json. The correction affected measurement only. Production bindings were unchanged and no model was rerun.

Final reentrancy coverage was 178 of 464 internal_call edges (38.36%). Gaps comprised 18 overloads, 2 super, 10 modifier, 38 library/using, 76 missing expressions, 75 multiple same-name declarations and 67 other cases. Access control covered 197 of 591 (33.33%), with corresponding gaps of 18/2/8/27/76/150/113. State initialization and modifier argument categories both had 0 in this batch. Excluding only missing expressions yielded 178/388=45.88% and 197/515=38.25%, both below the preregistered 80%. External calls are reported separately at 7/707 and 6/688. Most lie outside the internal call subset and cannot measure internal resolution accuracy.

The 396/530 unique function-level pairs, with 146/164 covered, use different denominators from the 180/186 statement-level counts. Parallel edges and multiple statements invoking the same function affect counts. Same-name candidates serve diagnostics only. Member calls need not refer to same-name HCG targets. Uncertain cases remain in the denominator. No expression means that AST/frozen suffix localization found no corresponding callee. This does not establish an error in the original HCG. Representative source, files and line numbers appear only in artifacts. Raw byte anchors and source SHA digests are verifiable. Stored HCG line coordinates are explicitly distinguished from actual expression line coordinates.

### Feasibility and limitations of r4 attributes

DATA_DEF_USE looks up the complete FileCFG.symbol identity in the frozen symbol table without inferring variables from substrings. Under r4, it then matches same-name identifiers in the use statement and applies root_binding. L2 obtains variable names from sealed evidence. Write edges use the source statement. Multiple declarations or any unresolved match remain unknown. This batch had 0 multiple declarations.
Resolution by variable evidence succeeded for DATA_DEF_USE 4150/4200, READS_STATE 3042/3187 and WRITES_STATE 2142/2254 in reentrancy, and 5118/5168, 1105/1185 and 687/767 in access control. Rates ranged from 89.57%–99.03%. Denominators count variable evidence on edges, so a graph edge may contribute multiple records. No guesses were made for aliases, missing same-name occurrences or unknown binding types. Success rates cannot establish full correctness of alias analysis or the type system.

def_kind counts (decl_or_param/assign/compound/incdec_or_delete/unknown) were 3770/263/73/47/47 for reentrancy and 4857/200/7/55/49 for access control. Unique definition-node and variable pairs are reported separately. Exact AST matching of L2 occurrences gave write_access plain/indexed/member counts of 1036/972/246 and 352/277/138, with 0 other/unknown in both tasks. write_op assign/increase/decrease/other counts were 1783/236/209/26 and 680/36/36/15. The expression x=x+1 remains assign. No increase or decrease is inferred for other compound operations.

Only the investigation module implements the exact r4 address/address payable checks in shape_safe. The priority of mapping/array is preserved. Negative tests such as addressBook passed. Neither task had any actual type name for which shape differed from the historical result. This batch supports no claim of improved type recovery. facts_ast remains intact. No 73-dimensional vectors were generated.

### Regression, records and stopping point

New tests cover inheritance, arguments, early returns, absent/multiple placeholders, constant, types, assignment semantics, call ownership, overloads and callee suffixes. Final passing counts were EdgeSem 34, NodeSem 1353 and DFG v2 2653, totaling 4040. execution stores commands, durations, exit codes and log SHA digests. verification.json checks frozen files, inputs, _code_refs, 8H.load, EP0 artifacts and original byte prefixes of four documents. doc_check confirms UTF-8.

EP0b measurements were delivered, but CALL_SITE missed its threshold. Stop subsequent call-edge implementation without automatically starting EP1/EP2 or training. First review scope exclusions, bindable calls with unsupported AST shapes and disputed HCG correspondences. The user can then decide on EP2 revisions. This round records the recommendation only and retains the 80% threshold. The final experiment will use a separate batch on a server with sufficient GPU memory. The local RTX3050 4GiB machine serves development only. No server was deployed. Commit this round’s code, evidence and three record documents locally without an automatic push.
"""
    append_checked("docs/training_changes_2026-10-07.md",training,before)
    print("EP0b summary and append-only reports written",flush=True)


if __name__=="__main__":
    describe()
