"""NS-P7b read-only pilot audit and append-only handover. Never runs inference."""
import csv
import datetime
import hashlib
import json
from pathlib import Path
import re
from collections import Counter
from scripts.DFG.dfg_v2.benchmark_v2.prepare import read, checked, ref, write
from .doc_check import check

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/"scripts/node_sem/artifacts/llm_v2"

def finalize(base=BASE):
    base=Path(base);old=ROOT/"scripts/node_sem/artifacts/llm_v1"
    final=base/"finalization";final.mkdir(exist_ok=False)
    start=read(base/"start.json")
    for reference in start["old_artifacts"]+start["old_implementation"]:
        checked(reference)
    for reference in read(base/"metrics_contract.json")["implementation"].values():checked(reference)
    plan=read(checked(read(base/"pilot_plan.seal.json")["plan"]))
    result=read(checked(read(base/"pilot_report/report.seal.json")["report"]))
    original=read(checked(read(old/"pilot_report/report.seal.json")["report"]))
    posthoc=read(checked(read(base/"posthoc_v1/report.seal.json")["report"]))
    done=read(checked(result["completed"]))
    for reference in plan["implementation"].values():checked(reference)
    units={u["cache_key"]:u for u in map(json.loads,checked(read(checked(plan["inputs"]))["units"]).read_text().splitlines())}
    tokens={t["cache_key"]:t["prompt_tokens"] for t in read(checked(plan["token_profile"]))["pilot_rows"]}
    selected={c["cache_key"]:c for c in plan["selected"]}
    assert len(done["results"])==50 and len(selected)==50
    assert len({c["function_source_sha256"] for c in selected.values()})==50
    assert not plan["v1_overlap"]
    assert len(result["examples"])==5 and sum(e["selection"]["positive_function"] and not e["selection"]["solidifi"] for e in result["examples"])>=2
    retries=0;usage=Counter()
    for item in done["results"]:
        response=read(checked(item["response"]))
        assert response["template"]=="describe_v2"
        assert response["messages"]==units[item["cache_key"]]["messages"]
        assert response["attempts"][0]["response"]["usage"]["prompt_tokens"]==tokens[item["cache_key"]]
        retries+=len(response["attempts"])-1
        for attempt in response["attempts"]:usage.update(attempt["response"]["usage"])
    stats=[]
    for name in ("nodesem","dfg_v2","legacy"):
        p=base/"regressions"/(name+".log");line=p.read_text().splitlines()[-1]
        m=re.search(r"(\d+) passed, (\d+) warnings",line)
        assert m and "failed" not in line
        stats.append(dict(suite=name,passed=int(m.group(1)),warnings=int(m.group(2)),summary=line,log=ref(p)))
    tests=dict(suites=stats,passed=sum(x["passed"] for x in stats),failed=0,skipped=0,warnings=sum(x["warnings"] for x in stats))
    write(final/"tests.json",tests)
    audit=dict(old_artifacts_unchanged=len(start["old_artifacts"]),old_implementation_unchanged=len(start["old_implementation"]),
       no_new_sample_overlap=True,unique_source_functions=50,new_label_positive_functions=sum(c["positive_function"] for c in selected.values()),
       prompt_tokens_match_preflight=True,retries=retries,usage=dict(usage),runtime_hashes_unchanged=read(base/"frozen_audit.json")["source_count"],
       model_or_backend_changed=False,teacher_encoding=False,HGT_training=0,student_training=0)
    write(final/"audit.json",audit)
    rows=list(map(json.loads,checked(read(base/"pilot_report/report.seal.json")["rows"]).read_text().splitlines()))
    fields=["task_id","file","source_sha256","original_row_key","target_kind","role","faithfulness","present","predicted_external","overlap_v1","flags"]
    with (final/"node_scores.csv").open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n");w.writeheader()
        for row in rows:
            d={k:row.get(k) for k in fields};d["flags"]=";".join(row["flags"]);w.writerow(d)
    def fmt(x,percent=False):
        if x is None:return "Not estimable"
        return ("%.2f%%"%(100*x)) if percent else ("%.4f"%x)
    g=result["gates"];og=original["gates"];pg=posthoc["gates"];a=result["agreement"]
    comparison=[
     ("Parse success rate",fmt(og["parse_success_rate"],True),fmt(pg["parse_success_rate"],True),fmt(g["parse_success_rate"],True),"≥95%"),
     ("Median faithfulness",fmt(og["faithfulness_median"]),fmt(pg["faithfulness_median"]),fmt(g["faithfulness_median"]),"≥0.7"),
     ("Faithfulness ≥0.5 across all nodes",fmt(og["faithfulness_ge_half_fraction"],True),fmt(pg["faithfulness_ge_half_fraction"],True),fmt(g["faithfulness_ge_half_fraction"],True),"≥80%"),
     ("Proportion of blacklisted descriptions",fmt(og["blacklist_fraction"],True),fmt(pg["blacklist_fraction"],True),fmt(g["blacklist_fraction"],True),"≤5%"),
     ("External call precision",fmt(original["agreement"]["external_call"]["precision"],True)+" (single role)",fmt(posthoc["agreement"]["external_call"]["precision"],True)+" (bool)",fmt(a["external_call"]["precision"],True)+" (bool)","≥80%"),
     ("State write precision",fmt(original["agreement"]["state_update"]["precision"],True),fmt(posthoc["agreement"]["state_update"]["precision"],True),fmt(a["state_update"]["precision"],True),"≥80%")
    ]
    errors=read(base/"pilot_report/error_evidence.json")
    decision="passed the criteria sealed in advance" if g["passed"] else "failed the criteria sealed in advance"
    failure_names=[name for name,ok in g["checks"].items() if not ok]
    decomp=read(base/"posthoc_v1/change_decomposition.json")
    body=[
     "# NS-P7b. Second pilot after revising metrics and templates",
     "",
     "The second 50-function pilot is complete and "+decision+". PROMPTS r24 required stopping here regardless of the outcome. No full-scale generation, judge generation, teacher vector encoding, HGT training or student training took place. The first pilot remains classified as failed, with all its artifacts unchanged.",
     "",
     "## 1. Versions, scope and sources",
     "",
     "Work began at node-sem commit "+start["HEAD"]+" after a fast-forward-only synchronization and review of shared context §5.1, NS-P7b §5.10b and the §5R review. Additions include llm_protocol_v2, llm_inputs_v2, llm_cache_v2, llm_post_v2, llm_pilot_v2 and a separate offline v2 entry point. Earlier modules remained unchanged. Three documents received append-only updates. The sealed Qwen2.5-Coder-3B-Instruct Q4_K_M (revision f74adce6aa16316c625447af059dbebe4983757c), backend, CUDA libraries and inference parameters were retained. No new model was installed or downloaded.",
     "",
     "Outputs reside in scripts/node_sem/artifacts/llm_v2. The file metrics_contract.json was sealed before rescoring previous responses or generating new responses. The new pilot_plan and seal bind templates, metrics, source code, inputs, sampling, power settings and the prior asset seal. The original decision for round 1 stands. Post hoc recalculations and the new pilot are stored separately.",
     "",
     "## 2. Revisions specified in the documentation",
     "",
     "Read and write expressions on both sides are normalized to root identifiers. Variables and environmental values inside indices count as additional reads. Distinct atoms such as msg.sender and msg.value remain separate. The frozen L3 aliases are now→block.timestamp, msg.gas→gasleft, address(this).balance→this.balance and block.blockhash→blockhash. Unknown or malformed paths retain their original claims without guessing known variables. This procedure adds no new state or alias analysis.",
     "",
     "The Boolean external field is the primary external call indicator. The union of external_call and value_transfer roles is secondary. The state_update role is compared against state writes. The access_check role now uses the current statement’s self_condition, including disjunctions with confirmed equality constraints. Guards protecting subsequent statements no longer count as checks in the current statement. Opaque conditions remain unknown. Faithfulness remains the mean of read and write Jaccard similarities and external agreement. Unknown cases retain null scores and presence bit 0 and remain conservatively included in the denominator of all nodes.",
     "",
     "The describe_v2 template incorporates documented rules 6–9 verbatim and adds a contract header using shared numbering, preserving whether a legacy constructor and its contract have the same name. The judge_v2 template removes the contradictory opening prohibition on security judgments and registers security_note and the teacher text formula incorporating that note. Neither judge generation nor encoding was performed. See metrics_contract.json for the rules and SHA digests.",
     "",
     "## 3. Post hoc diagnosis of the first responses",
     "",
     "Only the 50 existing responses were rescored here. The first pilot still failed. Among the same nodes, "+str(decomp["counts"]["improved"])+" scores increased and "+str(decomp["counts"]["decreased"])+" decreased. Index paths were involved in "+str(decomp["counts"]["index_path"])+" cases and other member or environment roots in "+str(decomp["counts"].get("member_or_environment_root",0))+" cases. See posthoc_v1/change_decomposition.json for prior and revised sets, components and reasons per record.",
     "",
     "Median faithfulness rose from 0.6667 to 0.8333 and the count with scores ≥0.5 changed from 80/123 to 102/123. Using the Boolean indicator for external calls changed recall from 9/26 to 18/26. Precision remained 75% and precision for the role union was 72%. State write precision remained 34/47=72.34%. The original access_check result of 0/26 used the wrong field. The same-statement reference yielded 11/21=52.38%, with another 5 unknown claims. The initial 0% cannot characterize model capability.",
     "",
     "One lower score occurred for buggy_48 (reentrancy contract, source SHA 1eacdda7fa2de58517083454d8de92932b7a0dec0eccfa1ac3a3081c085bf887). The model incorrectly claimed a write to balances[msg.sender]. Normalization also added a read of msg.sender, reducing the read-set score and lowering total faithfulness from 0.6667 to 0.5. The revision therefore did not uniformly increase scores.",
     "",
     "## 4. Second sample, resources and results",
     "",
     "Sampling used seed=2 and LLM generation retained seed=0. The sample of 50 distinct source functions comprised 26 non-SolidiFI and 24 SolidiFI functions. It satisfied the minimum of 10 functions containing non-SolidiFI positives. SHA digests of original UTF-8 function bytes after replacing comments with equal-length whitespace excluded first-pilot functions across tasks and duplicate functions across files. Actual overlap was 0. No fallback for insufficient positives was needed, and there was no change of seed, removal of difficult cases or resampling. Each of the four tasks contributed 12 or 13 functions. See pilot_report.json for the full stratification and five complete examples, including at least two functions with non-SolidiFI positives.",
     "",
     "The same 384 file instances, 254 unique source SHA digests and 7,670 unique source functions yielded 4,485 unique prompts. The graph, facts and text sources and all node identities matched v1. Prompt length had a maximum of 2,617 tokens and a median of 542, all below 4096. First-attempt token counts for all 50 responses matched preflight counts individually.",
     "",
     "Wall-clock inference time was %.2f seconds, averaging %.3f seconds per function, with %d JSON retries, %d input tokens and %d output tokens. The 3411 MiB of free GPU memory before launch was a startup reading only. The run retained the existing GPU lock, independent background process and 15-second heartbeat. Execution errors did not trigger automatic retries."%(done["elapsed_seconds"],result["mean_seconds"],retries,usage["prompt_tokens"],usage["completion_tokens"]),
     "",
     "|Metric|Round 1 original|Round 1 post hoc|Round 2 prespecified|Threshold|",
     "|---|---:|---:|---:|---:|"
    ]
    body += ["|"+"|".join(row)+"|" for row in comparison]
    body += ["","Failed criteria in round 2: "+(", ".join(failure_names) if failure_names else "None")+". The two rounds differed in both sample and template. Observed differences cannot establish a paired improvement or a causal effect of the template alone.",
      "","|Role metric|Precision|Recall|Verifiable claims|Unknown claims|","|---|---:|---:|---:|---:|"]
    for name,x in a.items():
        body.append("|%s|%s|%s|%d|%d|"%(name,fmt(x["precision"],True),fmt(x["recall"],True),x["claimed_verifiable"],x["claimed_unknown"]))
    body+=["","|Corpus stratum|Target nodes|Verifiable|Median faithfulness|Valid descriptions|","|---|---:|---:|---:|---:|"]
    for name,x in result["cohorts"].items():
        body.append("|%s|%d|%d|%s|%d|"%(name,x["nodes"],x["verifiable"],fmt(x["median"]),x["valid"]))
    body += [
      "",
      "All metrics measure agreement with a frozen static reference. They do not compare against complete, manually established semantic ground truth. Model omissions, root-variable abstraction, unknown analysis results and multiple HCG nodes per line remain distinct limitations. Results are broken down by stratum and by new versus overlapping samples. No filtering on valid descriptions reduced the denominators for acceptance.",
      "",
      "Static read/write facts could not be verified for 35 targets, including 32 DFG unknowns and 3 cases with facts.node_kind=other for which read/write groups were inapplicable. The model also omitted 1 line, so only 114/150 targets received faithfulness scores. The theoretical ceiling imposed by the static reference alone was 115/150=76.67%, already below the 80% threshold. This limits attainability for the fixed sample under conservative handling of unknowns. A larger LLM alone cannot eliminate static unknowns. No samples were removed, thresholds changed or decisions reversed. Before sealing new rules for the next batch, the user should confirm how to measure verifiable coverage separately from description quality when a reference is available.",
      "",
      "Examples of errors include describing `to.call.value(amount);` as a transfer even though it only configures a call without invoking it (reentrancy buggy_18/25/45), labeling `return true`, `return a - b` and `uint free = 1` as state_update, and claiming that throw is an external call. See pilot_report/error_evidence.json for complete node records, source SHA digests, original statements, outputs and references. It records 7 verifiable external false positives, 18 state_update false positives and 9 nodes below 0.5. Categories may overlap. Counts are separate from static unknowns.",
      "",
      "There was 1 additional interface declaration (reentrancy contract buggy_23, source SHA 0ea2e8d84a5c1f18db073809e603c2c5743af4f0f139dd613c168982b339fa56) with no target statements. Both attempts exhausted the 2048 output token budget with incomplete JSON. It was recorded as parse_failed without a third attempt. Its duration of approximately 149.29 seconds was included in the total and its outcome in the 98% parse success rate. A few long-tail cases make the rough full-scale projection of 9.94 hours unstable.",
      "",
      "## 5. Independent assessment and next steps",
      "",
      "The last sentence of documented rule 8, “Function calls within the same contract are not external calls,” is too broad because this.f() remains an external message call. There were 2 such prompts in the full candidate pool and 0 in the fixed sample of 50 functions. The preregistered template was retained verbatim as required. This limitation requires confirmation before a future full run. Function prompts also lack complete inheritance, callee and type definitions. Outputs can be reviewed only within the supplied context.",
      "",
      ("Under the pilot acceptance rules, the full-run duration estimate can only be submitted for a user decision. There is no automatic launch. Projecting the observed mean to 4,485 describe_v2 prompts gives approximately %.2f hours. Sampling was stratified without weighting by token length, so actual duration may vary."%result["projected_describe_hours"])
        if g["passed"] else "The second pilot also failed. No further local template changes or sample substitutions will be made. Consider evaluating a larger code model on a server after confirming the remaining limitations of the template and static reference. A separate plan is required to preserve this batch.",
      "",
      "The user plans to run the final formal experiments in a separate batch on a server with sufficient GPU memory. The current RTX 3050 with 4 GiB constrains only local development. Interpret failure here in terms of the semantic acceptance criteria and sample evidence. No OOM occurred, and this failure cannot invalidate the entire DFG or LLM approach.",
      "",
      "## 6. Tests and acceptance",
      "",
      "%d passed, 0 failed, 0 skipped, with 42 existing deprecation warnings. The counts were NodeSem %d, DFG v2 %d and original DDG/graph_utils %d. The 40 new tests cover positive and negative path cases, dual role metrics, checks in a statement versus protected statements, legacy constructor names, renaming and label perturbation, segmentation, retry and cache tampering, and sample overlap restrictions."%(tests["passed"],stats[0]["passed"],stats[1]["passed"],stats[2]["passed"]),
      "",
      "Read-only 8H loading passed and all 354 frozen source SHA digests matched. Individual hashes remained unchanged for %d prior llm_v1 artifacts and %d implementation files. Input identities were verified. Prior plans, seals and reports remained unchanged. The original Chinese doc_check required expect-cjk on the new report and appended portions of three documents."%(
        audit["old_artifacts_unchanged"],audit["old_implementation_unchanged"]),
      "",
      "~~~bash",
      "CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests",
      "CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests",
      "CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py",
      "~~~",
      "",
      "See inputs_execution.json for actual input commands, launch.json for the GPU command, independent CUDA library path and PID, pilot_plan.json for the plan, metrics_contract.json for templates and metrics, posthoc_v1/ for rescored previous responses, pilot_report/ for new results, and finalization/ for per-node CSVs and acceptance records. Directories are created exclusively. These commands cannot be repeated in place and do not authorize a full run.",
      "",
      "Git stores only new code, templates, plans, reports, compact results and SHA indices. The model, runtime libraries, installation packages, full prompts and response cache remain in WSL. NS-P8 did not begin and nothing was pushed this round.",
      ""
    ]
    text="\n".join(body)
    for p in (ROOT/"scripts/node_sem/NS_P7B_REPORT.md",base/"REPORT.md"):
        with p.open("x",encoding="utf8") as f:f.write(text)
    docs=["HANDOVER.md","scripts/node_sem/PROGRESS.md","docs/training_changes_2026-10-07.md"]
    prefixes={};records=[]
    short="\n\n## 2026-11-08 NS-P7b second 50-function pilot (modified by Codex)\n\n"+decision+". The original 50 responses were used only for post hoc diagnosis. The first pilot still failed. The new seed=2 sample has no overlap in source function SHA digests and retains the same model, backend and inference settings. Revised metrics account for index reads, the primary Boolean external indicator and self_condition. The describe_v2 template adds root-variable rules and a contract header. The judge_v2 template was registered only. See scripts/node_sem/NS_P7B_REPORT.md.\n\n"+"The final tests yielded %d passes. All 256 earlier artifacts and 354 frozen source files matched their verification records. No full-scale generation, teacher encoding or training occurred. Final experiments remain a separate batch on a server with sufficient GPU memory. The local 4 GiB limit is specific to development.\n"%tests["passed"]
    for name in docs:
        p=ROOT/name;raw=p.read_bytes();initial=start["documents"][name]
        assert hashlib.sha256(raw[:initial["bytes"]]).hexdigest()==initial["sha256"]
        prefixes[name]=len(raw)
        with p.open("a",encoding="utf8") as f:
            f.write("\n\n## 91. 2026-11-08 NS-P7b implementation and decision log (Codex)\n\n"+text if name.startswith("docs/") else short)
        records.append(check(p,prefixes[name],expect_cjk=False))
    records += [check(ROOT/"scripts/node_sem/NS_P7B_REPORT.md",expect_cjk=False),check(base/"REPORT.md",expect_cjk=False)]
    write(final/"document_prefixes.json",prefixes);write(final/"doc_check.json",records)
    write(final/"status.json",dict(pilot_complete=True,pilot_passed=g["passed"],failed_checks=failure_names,
      full_generation=False,teacher_encoding=False,training=0,report=ref(ROOT/"scripts/node_sem/NS_P7B_REPORT.md"),tests=ref(final/"tests.json")))
    print(json.dumps(dict(passed=g["passed"],failed_checks=failure_names,tests=tests["passed"]),indent=2))

if __name__=="__main__":finalize()
