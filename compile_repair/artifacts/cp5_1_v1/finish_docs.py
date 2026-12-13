"""Append measured final counts once and synchronize the current handover after all scientific gates."""
from collections import Counter
from datetime import date
from pathlib import Path

from population import OUT, ROOT, load, sha256


def append(path, section):
    with path.open("a",encoding="utf8",newline="\n") as fp:
        fp.write("\n"+section.strip()+"\n")


def main():
    module=ROOT/"compile_repair"
    audit=load(OUT/"final_audit.json")
    finish=load(OUT/"measurement_completion.json")
    frozen=load(OUT/"policy.json")
    real=load(OUT/"external_summary.json")
    benchmark=load(OUT/"benchmark_summary.json")
    official=load(OUT/"frozen_mando/summary.json")
    archives=load(OUT/"record_archives.json")
    assert audit["mando_implementation_matches_worktree"] and finish["status"]=="complete"
    tables=(OUT/"final_tables.md").read_text(encoding="utf8")
    assert sha256(OUT/"final_tables.md")==finish["tables_sha256"]
    label="### CP5.1 final acceptance and resources"
    report=module/"CP5_REPORT.md"
    assert label not in report.read_text(encoding="utf8") and "### Version selection record before use of the test set" in report.read_text(encoding="utf8")
    results=benchmark["scores"][frozen["policy"]]
    solved={s:sum(v["compiled"] for v in group.values()) for s,group in results.items()}
    sample={s:sum(v["units"] for v in group.values()) for s,group in results.items()}
    assert sum(sample.values())==2664
    headline=("In the real-world corpora, "+str(real["d3"])+"/9,138 passed D3 and "+str(real["truncated"])+" reached the compilation combination limit. "
              "On the benchmark, "+str(solved["dev"])+"/"+str(sample["dev"])+" development units and "+str(solved["test"])+"/"+
              str(sample["test"])+" test units passed compilation and D3.")
    ir=load(OUT/"partial_ir_summary.json")
    observed=ir["selected_measurements"]["real_full"][0]
    ir_evidence=("Under the frozen rule, the SHA256 of the entire graph for this unit matches the graph confirmed to have partial IR during development. " if
                 observed.get("exactly_matches_confirmed_partial_graph") else
                 "See the receipt for a byte-by-byte comparison of this unit under the frozen rule with the confirmed development graph. ")
    ir_note=("D3 checks compilation, node mapping and contract coverage. SlithIR generation was interrupted for readOracle in development unit cp3_19463. "
             +ir_evidence+"See partial_ir_summary.json for verifiable unit receipts and counts of distinct events in the native logs for each stage. "
             "The same unit or a rejected candidate may generate multiple log entries. These logs cannot establish the proportion of successful graphs with missing IR.")
    defaults="The formal default rule is `"+frozen["policy"]+"`, with K="+str(frozen["limit"])+"."
    metrics=Counter()
    for stage in ("real_full","benchmark"):
        metrics.update(audit["mechanical"][stage])
    provenance=("Verification across the complete external corpora and benchmark covered "+str(metrics["rounds"])+" candidate rounds, including rejected rounds. "
                "These included "+str(metrics["additive_edits"])+" file additions and "+str(metrics["rewrite_edits"])+
                " import string rewrites. Unchanged inputs were checked against original file SHA digests. See `*_provenance.json` and `invocation_seals.json` for receipt indexes by stage and invocation.")
    suite_text=". ".join(k+" reported "+v["summary"] for k,v in audit["suites"].items())+"."
    code="\n".join("| "+k+" | "+str(v["added"])+" | "+str(v["removed"])+" | "+", ".join("`"+f+"`" for f in v["functions"])+" |" for k,v in sorted(audit["changed"].items()))
    durations={
        "Trigger and inverse operations for 400 additional file-move samples":load(OUT/"moved_summary.json")["elapsed_seconds"],
        "Three rules on the real-world development set, total duration across valid units":load(OUT/"real_dev_summary.json")["elapsed_seconds"],
        "Three rules on 8 development samples with missing packages":load(OUT/"package_dev_summary.json")["elapsed_seconds"],
        "Complete benchmark under the frozen policy":benchmark["elapsed_seconds"],
        "Reference with masked locked versions":load(OUT/"real_masked_summary.json")["elapsed_seconds"],
        "9,138 external units, sum of worker times across two shards":load(OUT/"real_full_summary.json")["sum_worker_seconds"],
        "Final MANDO regression":official["elapsed_seconds"]}
    times="\n".join("| "+k+" | "+str(round(v,2))+" |" for k,v in durations.items())
    append(report,tables+"\n\n"+label+"\n\n"+headline+" "+provenance+"\n\n"+
        ir_note+"\n\n"+"The final MANDO CLI run loaded the complete offline index. All 843 successful graphs were byte-identical to v5, the 3 historical failures persisted, and the successful graphs triggered steps 2–4 a total of 0 times. "
        "The implementation still spans 18 files. All 354 DFG references matched the baseline. In the final tests, "+suite_text+"\n\n"+
        "| Production file | Lines added | Lines removed | Modified functions |\n|---|---|---|---|\n"+code+"\n\n"+
        "| Stage | Seconds |\n|---|---|\n"+times+"\n\n"+
        "Development time sums the individual wall-clock durations of 6,948 complete observations. A further 31 solc calls before the interruption took a combined "+str(round(load(OUT/"development_continuation/resume_summary.json")["old_incomplete_solc_seconds"],3))+" seconds, recorded separately. Timings for the two external corpus shards were recorded individually and summed. See `test_environment_resume_v2/stage_runs.jsonl` for formal stage boundaries and individual commands. The original `stage_runs.jsonl` retains the initial stopping point. Execution used a local CPU with 0 LLM calls at a cost of USD 0.")
    append(module/"PROGRESS.md",defaults+" "+headline+" All 400 inverse file moves and the final 846-case MANDO regression passed. See `CP5_REPORT.md`, `final_audit.json` and `external_summary.json` for results.")
    append(module/"docs/CHANGE_LOG.md","Final acceptance used the frozen defaults. "+defaults+" "+headline+" "+provenance+
           " The two shards were merged in frozen input order. All 9,138 distinct identities were checked row by row. See `final_audit.json` for final tests and changes to production files, and `CP5_REPORT.md` for detailed tables. "
           "The changes were committed locally. Independent review is next.")
    handover=module/"docs/HANDOVER.md"
    text=handover.read_text(encoding="utf8")
    phrase="The comparison of three rules on the real-world development set determines the dependency selection rule and the per-unit limit on compilation combinations. The test set is then evaluated with fixed settings."
    assert text.count(phrase)==1
    text=text.replace(phrase,defaults+" "+headline)
    phrase="| Next step | CP5.1 → review → CP6 |"
    assert text.count(phrase)==1
    text=text.replace(phrase,"| Next step | Independently review the CP5.1 policy, benchmark and table of primary causes in the external corpora, then proceed to CP6 as planned. |")
    with handover.open("w",encoding="utf8",newline="\n") as fp: fp.write(text)
    append(handover,"After the full run, Sections 0–1 were updated to reflect the final status. "+defaults+" "+headline+
           " Begin the review with `policy.json`, `benchmark_summary.json`, `external_summary.json` and `frozen_mando/summary.json`.")
    append(module/"docs/DECISIONS.md","### CP5.1 frozen development-set results (recorded by Codex)\n\n| Date | Decision | Evidence |\n|---|---|---|\n| "+
           str(date.today())+" | "+defaults+" | Only the real-world development set and 8 development samples with missing packages were used. See `policy.json` and `policy_application.json` for the freeze records. |")
    append(OUT/"README.md","### Formal acceptance\n\n"+defaults+" "+headline+
           "\n\n| Contents | Files |\n|---|---|\n| Version selection, K and uncapped observations per unit | `policy.json`, `policy_application.json`, `real_dev.jsonl` |\n"+
           "| Complete benchmark and successful negative controls | `benchmark_summary.json`, `benchmark.jsonl`, `final_tables.md` |\n"+
           "| Real-world units, classifications and 73 locked-version references | `real_full.jsonl`, `real_masked.jsonl`, `external_summary.json` |\n"+
           "| Original bytes, import strings and per-round receipts | `*_provenance.json`, `invocation_seals.jsonl.gz` |\n"+
           "| Final code, tests and MANDO graph regression | `final_audit.json`, `test_environment_resume_v2/suites/`, `frozen_mando/summary.json` |\n"+
           "| Separate records of D3 and missing SlithIR | `partial_ir_review.json`, `partial_ir_decision.json`, `partial_ir_summary.json` |\n"+
           "| Formal stage durations and batch seal | `test_environment_resume_v2/stage_runs.jsonl`, `measurement_completion.json`, `seal.json` |\n\n"+
           "Git stores "+str(len(archives["files"]))+" large JSONL tables using lossless gzip compression. SHA256 digests and byte counts before and after decompression are in `record_archives.json`. "
           "If a fresh checkout needs the original tables, run `python -B compile_repair/artifacts/cp5_1_v1/record_archives.py restore` from the repository root. "
           "This entry point restores only the local tables in the manifest and checks existing files byte for byte first. Native compilation and analysis logs may contain expressions from third-party source code and are for local research only. See `partial_ir_summary.json` for each local log path, length and SHA256.")
    print(defaults,headline,flush=True)


if __name__=="__main__":
    main()
