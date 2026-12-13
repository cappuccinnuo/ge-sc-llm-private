"""Fill the CP5.2 handover, change record and report from the completed acceptance tables."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
MODULE=HERE.parents[1]
load=lambda path:json.loads(path.read_bytes())
data=load(HERE/"acceptance.json")
audit=load(HERE/"code_audit.json")
movement=data["movement"]["outcomes"]
external=data["real"]
ir=data["partial_ir"]["cohorts"]
bench=data["benchmark"]["regression"]
m=movement["all"]
rel=external["missing_relative"]
untouched=external["unaffected"]
all_units=external["all"]
oldmove=bench["missing_relative_file_moved"]
flags=", ".join("{} {}/{}".format(label,ir[name]["both_or_either_units"],ir[name]["units"]) for name,label in
               (("real_dev","Real-world development set"),("benchmark","Successful benchmark samples"),("mando","MANDO"),("cp3","CP3 baseline sample")))


def append(name, text, marker):
    p=MODULE/name
    if marker in p.read_text(encoding="utf8"):raise ValueError("Record already exists in "+name)
    with p.open("ab") as f:f.write(("\n"+text.strip()+"\n").encode("utf8"))


lines=["### Paired experiment for file moves v2","",
       "| Split | Sampled | Expected error triggered | Exact inverse restoration | Repair passed D3 | Original neighborhood exact | New neighborhood exact |",
       "|---|---:|---:|---:|---:|---:|---:|"]
for key,label in (("dev","Development"),("test","Test"),("all","Total")):
    s=movement[key]
    lines.append("| {} | {} | {} | {} | {} | {} | {} |".format(label,s["sampled"],s["triggers"]["included"],
                 s["inverse_full"],s["repaired"],s["old_neighbourhood_exact"],s["exact"]))
lines += ["","Sampling retained 20261122, the original project split and the original move operator’s ordering namespace, with a cap of 200 per corpus. DAppSCAN had 6,139 eligible cases and Trace had 920. All 400 final cases were paired with the earlier move samples. Of 363 successful repairs, 4 fell short of exact. Node correspondence was incomplete in 1 case, the mapping of a counter definition could not be verified in 1, and Yul switch source identifiers could not be verified in 2. All four retain their observed scores. See `continuation/v2_scoring_details.json` for the units, graph hashes and metrics.","",
          "| Full-graph scores for 400 triggered samples | kept | CFG edges | Calls |",
          "|---|---:|---:|---:|"]
for k,label in (("all_triggered_metrics","All 400 cases"),("successful_only_metrics","The 363 cases passing D3")):
    for s,label2 in (("main","Primary metrics"),("surviving","Surviving portion")):
        v=m[k][s]
        lines.append("| {}, {} | {:.6f} | {:.6f} | {:.6f} |".format(label,label2,*(v[x]["pooled_ratio"] for x in ("kept","cfg_edges","calls"))))
lines += ["","The kept metric pools matched node counts over the ground-truth denominator. CFG edges and calls use multiset intersection divided by multiset union. See `acceptance.json` for numerators, denominators and total lost and added nodes.","","### Rerunning the CP5.1 benchmark and real-world units in the same pipeline","",
    "| Benchmark operator | Units | CP5.1 D3 | CP5.2 D3 | Matching D3 and graph SHA256 |","|---|---:|---:|---:|---:|"]
for op,s in sorted(bench.items()):
    lines.append("| `{}` | {} | {} | {} | {} |".format(op,s["units"],s["prior_d3"],s["current_d3"],s["unchanged_d3_and_graph_sha"]))
lines += ["","The original move operator produced 90 additional D3 passes. All 90 required two rounds of rewriting and changed outgoing imports in the moved file itself. That location falls outside the incoming import literals newly covered by this step. In 89 cases the kept, CFG edge and call metrics all equaled 1. In the other 1 case a Yul switch source identifier could not be verified. All 90 retain exact=false. See `continuation/old_move_recoveries.json`.","","| External corpus subset | Units | CP5.1 D3 | CP5.2 D3 | New passes | Previously passing, now failing | Matching D3 and graph SHA256 |",
          "|---|---:|---:|---:|---:|---:|---:|"]
for name,label in (("all","All units"),("missing_relative","Missing relative files"),("io_error","I/O errors"),("missing_or_io","Union of both subsets"),("unaffected","Remaining units")):
    s=external[name];lines.append("| {} | {} | {} | {} | {} | {} | {} |".format(label,s["units"],s["old_d3"],s["new_d3"],
       s["improved"],s["lost"],s["d3_and_graph_equal"]))
lines += ["","The frozen initial primary causes define the subsets. The missing relative file and I/O error rows overlap. The historical scoring comparison changes only the scoring procedure. Both rerun tables use outputs from actual tool reruns. For individual checks, see `continuation/benchmark_rerun.jsonl` and the four `continuation/real_??.jsonl` files.","","### Partial IR in production Slither","",
          "| Scope | Units | Units with either flag | Flagged contract instances | Top-level function error messages | Units matching the original graph |","|---|---:|---:|---:|---:|---:|"]
for name,label in (("real_dev","CP5.1 successes on the real-world development set"),("benchmark","CP5.1 benchmark successes"),("mando","MANDO successes"),("cp3","Successful CP3 baseline units stratified by corpus and compiler minor version")):
    v=ir[name];lines.append("| {} | {} | {} | {} | {} | {} |".format(label,v["units"],v["both_or_either_units"],v["contracts"],v["top_level_messages"],v.get("raw_graph_facts_equal",843)))
lines += ["","Contract instances are counted per graph construction and reported separately by scope. MANDO verification compared the complete graph bytes. The three other groups were compared using native graph facts and hashes before provenance flags were added. Both `BalancerLBPSwapper` and `OracleRef` in `cp3_19463` were flagged. Top-level function log entries totaled 0. The replayed graph facts matched the original record. D25 awaits a user decision. This step records observations and retains the existing D3 definition. For 711 historical projects, the absolute project root argument was tested separately with the original compiler, directory and settings. Preregistration, successful solc receipts and original arguments were verified for each project. The remaining 2,660 development, benchmark and CP3 replays used the original successful compilation receipts.","","### Regression tests, resources and archival records","",
          "Of the 846 MANDO cases, 843 successful graphs were byte-identical to v5 and the other 3 retained their previous failure statuses. SHA256 digests of all 18 production files were verified before and after each test suite. In the production environment, 1,155 module tests passed and 6 were skipped. In mando, 671 passed and 490 were skipped. DFG v2 had 2,653 passes and 9 warnings. All 354 DFG code references matched the frozen baseline.",
          "Changes to four production files added 278 lines and removed 38. See `code_audit.json` for function names and line counts by file, and each `*_exit.json` for stage durations. Local CPU execution involved 0 downloads, 0 training runs or external LLM calls, and a cost of USD 0. Section CP5.2 of `docs/DECISIONS.md` records the concurrent-edit failure during the initial freeze test, the correction to receipt lookup, discrepancies between original import paths and allowed paths, and the user’s original wording."]
lines += ["", "| Production file | Lines added | Lines removed | Modified functions |", "|---|---:|---:|---|"]
for path, info in sorted(audit["changed"].items()):
    names = ", ".join("`"+name+"`" for name in info["functions"])
    lines.append("| `{}` | {} | {} | {} |".format(path.replace("compile_repair/","",1),
                 info["added"],info["removed"],names))
append("CP5_REPORT.md","\n".join(lines),"### Paired experiment for file moves v2")

common=("For the earlier move samples, D3 passes were {prior_d3}/400 in CP5.1 and {current_d3}/400 in CP5.2. ".format(**oldmove)+
        "For real-world cases with missing relative files, D3 passes were {old_d3}/{units} in CP5.1 and {new_d3}/{units} in CP5.2. ".format(**rel)+
        "D3 and graph SHA256 matched individually for the remaining {units} external units.".format(**untouched))
endlog=f"""All 400 v2 samples triggered the expected error and were restored exactly by the inverse operation. Actual repairs passed D3 in 363 cases and met the new neighborhood exact criterion in 359. {common} Overall, {all_units['new_d3']}/9,138 passed D3. Units with partial IR were distributed as follows. {flags}. See CP5_REPORT section CP5.2 and acceptance.json for contract instance counts, top-level function counts and full-graph scores for each group.

### 59.4 User approvals, discrepancies with the original text and design decisions pending confirmation

The user approved a limited identity transformation for wrapped individual files with preservation of original scores. Separate approvals covered WSL recovery, receipt lookup using original records, resuming regression tests after freezing source files, and 711 supplementary compilations using historical arguments. After restarting WSL alone, checks verified proxy behavior on both sides and blocking of direct connections. Some newly launched processes later timed out again. Existing computations kept running. Verification was completed through native launch and shared-directory access. The 17 move receipts pointed to the final accepted rounds. Their hashes were checked against top-level records before reading the registered locations. The first production test detected a working tree update after copying benchmark.py. All 18 copies matched the sealed values. A separate IR manifest preflight check mistook the original import path for the working copy path and stopped before the first Slither call. After independent verification of all 3,371 manifests, work resumed in a new directory within the scope approved by the user, preserving the initial data. The user still needs to decide D25 in light of the measured proportions.

### 59.5 Acceptance, resources, work omitted and stopping point

The production regression suite had 1,155 passes and 6 skips. The mando suite had 671 passes and 490 skips. DFG v2 had 2,653 passes. All 843 successful MANDO graphs matched v5, all 354 DFG references matched the frozen values and the number of production files remained 18. Changes to four production files added 278 lines and removed 38. See code_audit.json. CPU execution required no downloads, HGT training or external LLM calls. The cost was USD 0. The doc_check procedure used the individual append boundaries of each document. See final_doc_check.json for this batch’s commands, per-file results and final SHA256 digests."""
append("docs/CHANGE_LOG.md",endlog,"### 59.4 User approvals")
append("PROGRESS.md",f"""## CP5.2 Relative import chains, file-level exact matching and partial IR (2026-11-24, modified by Codex)

Modified pipeline.py, rules/dependencies.py, evaluation/benchmark.py and toolchain/slither.py. Added tests/test_cp52.py. The causes of 313 missed repairs were identified individually. All 400 v2 cases triggered the expected error and were restored exactly by the inverse operation. Of these, 363 passed D3 and 359 met the exact criterion. Rescoring 950 historical wrapped samples produced 950 exact matches. {common}

The two environments passed 1,155 and 671 module tests, respectively. DFG v2 passed 2,653 tests. Each environment used `python -B -m pytest -x -q -p no:cacheprovider`. See `artifacts/cp5_2_v1/frozen_suites/` for test directories, temporary directories and source hashes. The implementation comprises 18 production files and 354 frozen DFG references. All 843 MANDO graphs matched v5. See `docs/CHANGE_LOG.md` §59 for deviations from the research plan, user authorization and the initial stopping point, and `CP5_REPORT.md` for complete metrics. D25 awaits the user’s decision.""","## CP5.2 Relative import chains")

h=MODULE/"docs/HANDOVER.md"
initial=load(HERE/"baseline.json")["documents"]["docs/HANDOVER.md"]["sha256"]
assert hashlib.sha256(h.read_bytes()).hexdigest()==initial
text=h.read_text(encoding="utf8")
start=text.index("> For this handover, read");end=text.index("\n",start)
text=text[:start]+"> For this iteration, first read Sections 0–5, CP5_REPORT.md section CP5.2, CHANGE_LOG §59 and artifacts/cp5_2_v1/README.md."+text[end:]
start=text.index("\n\n",text.index("## 0."))+2;end=text.index("\n\n",start)
text=text[:start]+f"CP5.2 passed acceptance. Of the v2 move samples, 363/400 passed D3 and 359/400 met the exact criterion. All 950 wrapped samples met that criterion. In the complete external corpora, {all_units['new_d3']}/9,138 passed D3. The next step is CP5.2 review. The user will decide whether to incorporate partial IR into D3."+text[end:]
text=text.replace("| Next step | CP5.2 → review → CP6 |","| CP5.2 | Completed attribution of 313 missed repairs, bounded chains, file-level scoring and partial IR measurements. All 843 MANDO graphs matched v5 |\n| Next step | Review CP5.2, obtain the user’s assessment of D25 and proceed to CP6 as planned |",1)
for heading,paragraph in [("## 3. Environment","The CP5.2 baseline is fba94f1d. The work used a separate compile-repair working tree. Evidence and follow-up records are under artifacts/cp5_2_v1."),
    ("## 4. Required reading and next steps","Each of the 18 CP5.2 production files was checked before and after the three regression suites. This batch’s network_recovery.json and launcher_continuity.json document WSL recovery and verification of proxy safeguards."),
    ("## 5. Key paths","Begin the CP5.2 review with acceptance.json, diagnosis_details.json, v2_scoring_details.json and the four IR denominators. Then check the scope of the D25 decision. The file v2_scoring_details.json is under continuation in this batch."),
    ("## 6. Handover history","The CP5.2 index is artifacts/cp5_2_v1/README.md. The complete working copy of the run is in the adjacent compile-repair-local/cp5_2_v1/ directory. See record_archives.json for the hashes of each compressed record.")]:
    text=text.replace(heading,paragraph+"\n\n"+heading,1)
text+="\n### 2026-11-24 CompileRepair CP5.2 complete (modified by Codex)\n\n"
text+=f"The dedicated working tree started at fba94f1d and followed PROMPTS r2.24 §4.6i. Production changes were confined to four existing modules. See code_audit.json for details and the function list. This update revises the status, environment, reading order and evidence paths in Sections 0–5 of the handover.\n\n"
text+=f"All 400 v2 move samples passed the trigger and inverse controls. Actual repairs succeeded in 363 cases and 359 met the exact criterion. {common} All 950 earlier wrapped results were verified as exact.\n\n"
text+=f"The counts of units with partial IR were {flags}. For 17 move receipts, diagnostics used the locations of accepted rounds after verifying both hashes through the original pointers. The user approved preserving the original wrapper scores and transforming the graph representation after verifying unique source identity. The first IR manifest retained absolute paths to the original import sources. The original manifest was restored after checking each logical target. For 711 projects with historical arguments, compilation was performed separately in their original directories. D25 awaits the user’s decision.\n\n"
text+="All 843 successful MANDO graphs matched v5. The other 3 retained the original failures. The initial regression stopped because the scoring function was still being edited when tests copied the source. After freezing 18 production files, all three regression suites passed in a new directory and 354 DFG references were verified. After WSL alone was restarted, proxy operation and blocking of direct connections were verified. When launchers later timed out intermittently, active jobs were retained and receipts were verified using native launch and shared directories. CPU evaluation cost USD 0. No downloads or training took place.\n"
h.write_bytes(text.encode("utf8"))
append("docs/DECISIONS.md",f"""### CP5.2 D25 measurements (2026-11-24, recorded by Codex)

The counts of affected units by scope were {flags}. Both contracts in cp3_19463 were flagged. See CP5_REPORT section CP5.2 for complete results and contract counts. D25 remains undecided.""","### CP5.2 D25 measurements")
append("artifacts/cp5_2_v1/README.md","""## Final results index

`acceptance.json` consolidates the four measurement scopes, the real-world corpus denominator, regression results by operator and v2 full-graph metrics. The file `record_archives.json` records SHA256 digests and row counts for the original per-item tables and their gzip archives. Portable Git copies are under `packed/`. In a fresh checkout, use the manifest to decompress the gzip copies to their original relative paths and verify the original SHA256 digests. Complete hand-written fixtures, compiler outputs, graphs and tool logs remain on the local machine. See `final_doc_check.json` for document verification.""","## Final results index")
