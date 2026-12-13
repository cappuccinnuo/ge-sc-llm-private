"""NS-P7 pilot handover; no inference, training, threshold changes or old-file edits."""
import csv
import hashlib
import json
from pathlib import Path
import re
from scripts.DFG.dfg_v2.benchmark_v2.prepare import read, checked, ref, write

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/"scripts/node_sem/artifacts/llm_v1"


def finalize(base=BASE, output_name="finalization_attempt2"):
    base=Path(base)
    output=base/output_name
    output.mkdir(exist_ok=False)
    report_path=base/"pilot_report/pilot_report.json"
    report=read(checked(read(base/"pilot_report/report.seal.json")["report"]))
    plan=read(checked(read(base/"pilot_plan.seal.json")["plan"]))
    for value in plan["implementation"].values():checked(value)
    assets=read(checked(plan["assets"]))
    for value in assets["implementation"].values():checked(value)
    if not read(base/"frozen_audit.json")["passed"]:raise ValueError("Frozen audit failed")
    checks=read(base/"pilot_report/independent_checks.json")
    if not checks["tokenizer_usage_matches"]:raise ValueError("Token counts differ")
    tests=[]
    for name in ("nodesem_final","dfg_v2","legacy"):
        path=base/"regressions"/(name+".log")
        line=path.read_text(encoding="utf8").splitlines()[-1]
        match=re.search(r"(\d+) passed(?:, (\d+) warnings)?",line)
        if not match or "failed" in line:raise ValueError("Regression failed: "+name)
        tests.append(dict(suite=name,passed=int(match.group(1)),warnings=int(match.group(2) or 0),log=ref(path),summary=line))
    total=sum(t["passed"] for t in tests)
    warnings=sum(t["warnings"] for t in tests)
    write(output/"tests.json",dict(tests=tests,passed=total,failed=0,skipped=0,warnings=warnings))
    review_path=base/"access_check_review/review.json"
    review=read(review_path) if review_path.exists() else None
    if review is not None:
        if read(review_path.with_name("review.seal.json"))["review"]!=ref(review_path):raise ValueError("Review seal differs")
        if review["gates_unchanged"]!=report["gates"]:raise ValueError("Review changed gates")
    scores=[json.loads(s) for s in checked(read(base/"pilot_report/report.seal.json")["rows"]).read_text(encoding="utf8").splitlines()]
    columns=("task_id","file","source_sha256","original_row_key","target_kind","role","faithfulness","present","flags")
    with (output/"node_scores.csv").open("x",encoding="utf8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader()
        for row in scores:
            data={k:row.get(k) for k in columns}
            data["flags"]=";".join(row["flags"])
            writer.writerow(data)
    gate=report["gates"]
    rows=[
        "# NS-P7. Local pilot of LLM-generated behavioral descriptions",
        "",
        "The 50-function pilot is complete but failed the semantic consistency criteria sealed in advance. The project cannot yet proceed to full-scale describe/judge generation, teacher vectors or student training. Whether CTX+STATIC can reconstruct teacher vectors and whether these vectors provide signal beyond STATIC remain unresolved. These read-only diagnostics were scheduled after pilot acceptance and were not run.",
        "",
        "## 1. Scope and inputs",
        "",
        "This round followed PROMPTS r23 §§5.1 and 5.10 as read on 2026-11-08. The document lists only NS-P7, without a separate NS-P7A. The reference to NS-P6 in the request was interpreted as earlier template text for an already completed stage. Work stopped after the 50-function pilot as specified by NS-P7 section 4.",
        "",
        "The facts come from accepted_attempt4 in CURRENT. Row identities come from the original-name view of text_v1. Across four tasks, 384 file instances represented 254 unique source SHA digests. The 12,285 task-level function instances represented 7,670 unique source functions and yielded 4,485 unique prompts after deduplication. No actual function exceeded 120 lines. Synthetic tests verified segmentation.",
        "",
        "The original graphs, author labels, file folds, CODE/CTX/STATIC, HGT and existing training configurations were unchanged. Under r23, only LLM prompts replaced nonreserved identifiers with a1, a2 and similar identifiers. Original names remained in the local prompt_map without changing the experimental feature view. The reserved list follows NS-P2, preserving spellings such as balance and value. Tests passed for bijective restoration of original names, exact AST alignment and perturbation of labels and coordinates.",
        "",
        "## 2. Assets, environment and execution",
        "",
        "The model was Qwen/Qwen2.5-Coder-3B-Instruct-GGUF in Q4_K_M format at revision f74adce6aa16316c625447af059dbebe4983757c. The GGUF file contained 2,104,932,800 bytes with SHA256 724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7. The license, model card and originally registered BGE digests were verified. The model and large artifacts remained only in the WSL project directory and were excluded from Git.",
        "",
        "The user explicitly approved downloading the model and installing the required inference backend. Only llama-cpp-python 0.3.19 and diskcache 5.6.3 were added to nodesem. CUDA 12 runtime libraries and cuBLAS were installed in the separate backend_runtime directory for this batch, using LD_LIBRARY_PATH for a single process. All prior nodesem package versions, mando and the existing PyTorch installation remained unchanged. Records of HTTP 504 on the first wheel download and missing CUDA 12 libraries on initial import were retained. Both events preceded the formal pilot. Neither a model substitution nor a pilot rerun followed these failures.",
        "",
        "The original asset registration remains as a preflight record. Version v2 also places CUDA backend discovery inside the existing .training.lock. The formal pilot used only the v2 asset seal. Inference used temperature=0, top_k=1, seed=0, n_ctx=4096, n_gpu_layers=-1, n_batch=128, n_threads=4, max_tokens=2048 and repeat_penalty=1.0 with JSON schema constraints. Inputs had a maximum length of 2,472 tokens and a median of 396. All 50 actual prompt token counts matched preflight counts. Responses exceeding the completion budget must not be counted as successful after semantic truncation. No format retries were triggered.",
        "",
        "The pilot ran in an independent setsid process with a 15-second heartbeat and an exclusive GPU lock shared with HGT. Checks before launch confirmed AC power and disabled automatic sleep and hibernation timers. All 50 generations completed with 0 JSON retries and 0 out-of-memory or runtime errors. Total wall-clock time was approximately 242.35 seconds, averaging 4.776 seconds per unit. Input and output totaled 19,580 and 6,627 tokens respectively.",
        "",
        "Free GPU memory was 3,418 MiB before execution. One sample during execution showed 861 MiB free and 3,115 MiB in use. Sampling was not continuous, so these values cannot establish a peak. The llama context warning reflected the fixed 4096-token context relative to the 32768-token training window. The n_ctx_train=0 warning during vocabulary preflight does not indicate actual prompt overflow. Observed usage matched preflight counts.",
        "",
        "## 3. Fixed sample and acceptance criteria",
        "",
        "Sampling used seed=1 and stratification across four tasks. Each contract task contributed 6 non-SolidiFI and 6 SolidiFI functions. Each node task contributed 7 and 6 respectively, totaling 26 non-SolidiFI and 24 SolidiFI functions. The sample included 10 functions with positive non-SolidiFI nodes. Identities of 20 existing access control positives and 32 reentrancy positives were verified before sampling. Labels were used only for sampling and excluded from prompts and postprocessing comparisons with facts.",
        "",
        "|Acceptance criterion|Result|Prespecified requirement|Decision|",
        "|---|---:|---:|---|",
        "|JSON parse success|50/50, 100%|≥95%|Pass|",
        "|Median faithfulness of verifiable nodes|0.6667|≥0.7|Fail|",
        "|Faithfulness ≥0.5 across all target nodes|80/123, 65.04%|≥80%|Fail|",
        "|Blacklisted descriptions (statement nodes)|2/123, 1.63%|≤5%|Pass|",
        "|Agreement of external_call claims with facts|9/12, 75.00%|≥80%|Fail|",
        "|Agreement of state_update claims with facts|34/47, 72.34%|≥80%|Fail|",
        "",
        "Among 123 statement and condition targets, 112 were verifiable and 11 had unknown facts. As approved, unknowns retained null faithfulness scores and presence bit 0. They remained in the denominator and counted as failing to reach 0.5. The median includes only verifiable nodes. Of 49 projectable function nodes, 48 had valid intent descriptions. The 50th source function lacked a corresponding function-level HCG target. No nodes were added.",
        "",
        "As approved, the role criterion measures the proportion of correct claims among verifiable nodes for which the model claimed that role. Recall and unknowns are also reported. Recall was 9/26=34.62% for external_call and 34/35=97.14% for state_update. A lack of verifiable predictions cannot trigger automatic acceptance. Valid statement descriptions numbered 41/60 for SolidiFI and 39/63 for non-SolidiFI. Both groups had median faithfulness 0.6667. The three original full prompt/response examples remain in pilot_report.json.",
        "",
        "## 4. Specific issues and limits of interpretation",
        "",
        "Observed errors included assigning state_update to local computations such as `uint256 c = a / b`, omitting amounts or targets actually read during external calls, describing member calls as events or state updates, and matching some buggy_50 summaries to the wrong target lines. Some reads/writes used indexed or member paths, while sealed facts used abstract variable roots. The current Jaccard measure does not test full alias equivalence. Scores therefore measure agreement with the current static reference, without establishing absolute semantic accuracy by human judgment.",
        "",
        "The pilot contained 2 source lines that each mapped to 2 HCG nodes. These one-to-many mappings were retained. A summary for the same line was checked against the facts of each node. No mappings were guessed by proximity and no expression nodes were added. Function-level prompts lack some callee, inheritance and type definitions. The model cannot be expected to recover missing context without evidence.",
        "",
        "A defect was found in the reporting code. The original access_check diagnostic used guards, which describe conditions protecting the node, in place of self_condition, the condition of the current statement. The original 0/26 cannot measure LLM accuracy in recognizing authorization checks. This item was outside the acceptance criteria. The other criteria and the decision that the pilot failed are unchanged.",
    ]
    if review is None:
        rows += ["A read-only revision has passed 4 counterexample tests and awaits user confirmation. It has neither replaced the original report nor been applied to real samples."]
    else:
        a=review["corrected_agreement"]["access_check"]
        rows += ["The user approved the read-only revision. The original report, seal and responses were retained. The corrected results in access_check_review/review.json record %d verifiable claims, %d matching a confirmed sender equality condition in the current statement and %d unknown claims. No text was regenerated and each acceptance criterion remained unchanged."%(
            a["claimed_verifiable"],a["correct"],a["claimed_unknown"])]
    rows += [
        "",
        "## 5. Approved adjustments and pending recommendations",
        "",
        "Approved changes on record include installation of the required backend, a fixed denominator for role agreement with explicit recall, missing and unknown counts, and conservative inclusion of unknown static facts without treating them as empty sets. A separate GGUF registration entry point reuses asset checks and leaves asset_registry.py unchanged, preserving the implementation SHA digests of earlier CODE/CTX/BGE artifacts.",
        "",
        "Before deciding whether to use a larger model on a server, align name abstraction for reads and writes and clarify roles, especially the distinction between persistent state writes and local assignments. A new template version and pilot are needed, retaining the original batch and thresholds. Current evidence does not support immediate full-scale teacher generation or student training.",
        "",
        "Two further design issues were recorded without changing the implementation. The judge_v1 template preserves the instruction “never assess security” while allowing security_note. The teacher encoding formula also omits security_note, so this contrast cannot establish the benefit of directly including judgment text. Clarify its meaning before running a judge comparison. Function and state prompts lack some call definitions and the association between legacy constructors and their contract names. A larger model alone cannot guarantee recovery of missing information.",
        "",
        "Extrapolating describe pilot throughput to 4,485 unique prompts gives approximately 5.95 hours. Using the same rate provisionally for judge adds approximately 5.95 hours, possibly more due to additional output fields. Stratified pilot sampling was not weighted by full-corpus token counts. The estimate guarantees no runtime and conveys no authorization for a full run.",
        "",
        "## 6. Completed work, outstanding work and tests",
        "",
        "Implementation and execution covered source-to-prompt alignment and local numbering, full template and cache identity, independent asset registration, fixed sampling and sealing, offline GPU generation with a heartbeat and support for one JSON retry, postprocessing, conservative faithfulness scoring and pilot reporting. Prior implementations and artifacts were preserved.",
        "",
        "The stop-on-failure rule prevented full describe/judge generation, 384-dimensional BGE teacher encoding, teacher redundancy and signal probing, HGT or student training and integration of S5–S8. Future integration of teacher_encode and the complete teacher diagnostics requires a new plan and authorization. These results neither complete NS-P7 nor establish a teacher benefit.",
        "",
        "The final test run yielded %d passes, 0 failures, 0 skips and %d existing deprecation warnings (DGL/distutils, NetworkX gpickle and others). The counts were NodeSem %d, DFG v2 %d and original DDG/graph_utils %d. The read-only 8H load check passed and all 354 runtime source hashes matched. The 20 new tests covered prompt invariance, segmentation, exact mappings, format retries, cache tampering, blacklists, distinguishing member paths, unknown-case denominators, fixed sampling and diagnostic counterexamples."%(
            total,warnings,tests[0]["passed"],tests[1]["passed"],tests[2]["passed"]),
        "",
        "## 7. Executed commands and artifacts",
        "",
        "Commands ran in mando with CUDA_VISIBLE_DEVICES empty and the existing TREE_SITTER_LIB_DIR path.",
        "",
        "~~~bash",
        "python -B -m scripts.node_sem.llm_inputs --out scripts/node_sem/artifacts/llm_v1/inputs --asset-sha 724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7 --parameters scripts/node_sem/artifacts/llm_v1/parameters.json",
        "python -B -m scripts.node_sem.llm_pilot prepare --inputs scripts/node_sem/artifacts/llm_v1/inputs/manifest.json --assets scripts/node_sem/artifacts/llm_v1/llm_assets_v2.json --power scripts/node_sem/artifacts/llm_v1/power_check.json --approval scripts/node_sem/artifacts/llm_v1/authorization.json --out scripts/node_sem/artifacts/llm_v1/pilot_plan.json",
        "python -B -m scripts.node_sem.llm_pilot report --plan scripts/node_sem/artifacts/llm_v1/pilot_plan.json --run scripts/node_sem/artifacts/llm_v1/pilot_run1 --out scripts/node_sem/artifacts/llm_v1/pilot_report",
        "python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests",
        "python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests",
        "python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py",
        "~~~",
        "",
        "The nodesem environment used LD_LIBRARY_PATH for the batch-specific CUDA libraries. See launch.json for the full command and PID. The offline entry point follows.",
        "",
        "~~~bash",
        "python -s -B scripts/node_sem/offline/llm_describe.py --plan scripts/node_sem/artifacts/llm_v1/pilot_plan.json --assets scripts/node_sem/artifacts/llm_v1/llm_assets_v2.json --out scripts/node_sem/artifacts/llm_v1/pilot_run1 --cache-dir scripts/node_sem/artifacts/llm_v1/cache/describe_v1",
        "~~~",
        "",
        "These commands record prior execution. Target directories are created exclusively. Do not rerun the commands in place or overwrite prior directories. Failure to meet the criteria precludes an automatic new attempt. The read-only report uses the existing cache. Only format errors allow automatic retries.",
        "",
        "Git stores only code, reports, plans, asset references, compact results and SHA indices. The model, wheel, CUDA libraries, complete prompts, raw response cache and per-line teacher texts remain in WSL. The handover, training change log and progress document received append-only updates in the existing format. The original commit followed UTF-8 and doc_check --expect-cjk validation. Nothing was pushed this round.",
        "",
        "## 8. Future resources",
        "",
        "The user plans to run the final formal experiments in a separate batch on a server with sufficient GPU memory. The local 4 GiB limit cannot establish ultimate resource requirements. GPU inference completed. The run stopped because the prespecified semantic acceptance criteria were not met. Server results will be recorded separately from the local pilot.",
        ""
    ]
    body="\n".join(rows)
    report_doc=ROOT/"scripts/node_sem/NS_P7_REPORT.md"
    for path in (report_doc,base/"REPORT.md"):
        if path.exists():
            if path.read_text(encoding="utf8")!=body:
                raise ValueError("Existing report differs: "+str(path))
        else:
            with path.open("x",encoding="utf8") as stream:stream.write(body)
    short=("\n\n## 2026-11-08 NS-P7 50-function pilot completed, acceptance criteria unmet (modified by Codex)\n\n"
        "LLM prompt-level a_k numbering was implemented on original-name source code. Graphs, CODE/CTX/STATIC, HGT, labels and splits remained unchanged. The 254 source SHA digests and 7,670 unique functions yielded 4,485 unique prompts. The fixed sample of 50 functions (26 non-SolidiFI, including 10 with positives) ran locally on Qwen2.5-Coder-3B-Instruct Q4_K_M in approximately 242.35 seconds. JSON success was 50/50, with 0 retries and 0 OOMs. Median faithfulness was 0.6667, with 80/123=65.04% reaching ≥0.5. Precision was 75% for external_call and 72.34% for state_update. These results fell below the prespecified criteria, stopping full-scale generation and subsequent teacher/student work.\n\n"
        "The user approved minimal backend installation, the role denominator and conservative handling of unknowns. Only the nodesem backend and separate batch CUDA libraries were added. Earlier packages and mando remained unchanged. The original access_check diagnostic misused protective guards, so 0% cannot be interpreted as recognition accuracy. See NS_P7_REPORT.md and the independent review for correction status. "
        "The final regression yielded %d passes with 42 existing warnings. The 8H checks and 354 frozen source files matched. See scripts/node_sem/NS_P7_REPORT.md and artifacts/llm_v1. Final experiments remain a separate batch on a server with sufficient GPU memory. Local GPU memory constrains only development. NS-P8 did not begin.\n").replace("%d",str(total))
    docs=("HANDOVER.md","scripts/node_sem/PROGRESS.md","docs/training_changes_2026-10-07.md")
    start=read(base/"start.json")["documents"]
    prefixes={}
    for name in docs:
        p=ROOT/name;data=p.read_bytes();old=start[name]
        if hashlib.sha256(data[:old["bytes"]]).hexdigest()!=old["sha256"]:
            raise ValueError("Old document prefix changed: "+name)
        prefixes[name]=len(data)
        with p.open("a",encoding="utf8") as stream:
            stream.write(("\n\n## 90. 2026-11-08 NS-P7 implementation and decision log (Codex)\n\n"+body)
                if name.startswith("docs/") else short)
    write(output/"document_prefixes.json",prefixes)
    write(output/"status.json",dict(pilot_completed=True,pilot_passed=gate["passed"],
        full_generation_authorized=False,full_generation_executed=False,
        HGT_training=0,student_training=0,report=ref(report_doc),tests=ref(output/"tests.json"),
        access_check_review=ref(review_path) if review else None,
        access_check_review_pending=review is None))
    print(json.dumps(dict(tests=total,pilot_passed=gate["passed"],review_applied=review is not None),indent=2))


if __name__=="__main__":finalize()
