"""Append final CP3 measurements only after the full, hash-verified merge."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
B = Path(__file__).resolve().parent
M = ROOT / "compile_repair"
summary = json.loads((B / "failure_summary.json").read_text())
assert summary["status"] == "complete"
facts = summary["measurement_facts"]
decisions = json.loads((B / "d6_cp4_final.json").read_text())
tests = {name:json.loads((B / ("pytest_" + name + "_final_v1.json")).read_text())
         for name in ["production", "mando", "dfg"]}
assert all(row["returncode"] == 0 for row in tests.values())
total = sum(summary["total"].values())
success = sum(summary["success"].values())
failed = sum(summary["remaining_failures"].values())
assert total == 31071 and success + failed == total
corpus_table = "| Corpus | Units | Successes | Remaining failures |\n|---|---:|---:|---:|\n"
for name, count in sorted(summary["total"].items()):
    corpus_table += "| {} | {} | {} | {} |\n".format(
        name, count, summary["success"].get(name, 0), summary["remaining_failures"].get(name, 0))
category_table = "| Category | Unit count | Share of remaining failures |\n|---|---:|---:|\n"
for row in summary["category_unit_counts"]:
    category_table += "| {} | {} | {:.3%} |\n".format(row["category"], row["units"], row["fraction_remaining_failures"])
route_table = "| Category | D6 route | Change level | Repair method |\n|---|---|---|---|\n"
for row in decisions["categories"]:
    route_table += "| {} | {} | {} | {} |\n".format(
        row["category"], row["route"], row["change_level"], row["repair"])
zero = [r["category"] for r in summary["category_unit_counts"] if not r["units"]]
paragraph = ("The full inventory comprised 31,307 entries. The 236 SOChecker entries without evidence of Solidity declarations were counted separately. "
             "The fixed full sequence contained 31,071 entries, with {} successes and {} remaining failures. Observations for 529 single-file units were reused. "
             "New batch results replaced those for 343 earlier projects, and the remaining 30,199 cases were completed. Each unit was counted once, without sampling.").format(success, failed)
metrics = ("The retained results represent {} solc calls and {} Slither calls. Counts exclude the original 9 interrupted compilations and the 335 compiler calls/230 Slither calls for superseded project results. Original records are retained. "
           "Whole-file parsing previously failed but the new pragma reader succeeded for {} units. The unsupported_disjunction count was {}. "
           "There were {} project Slither calls and {} direct contract type bindings checked. Calls with D3 true but rejected by the binding check totaled {}.").format(
               facts["compiler_calls"], facts["slither_calls"],
               facts["old_parse_failed_new_read_succeeded"], facts["unsupported_disjunction_units"],
               facts.get("project_slither_calls",0), facts.get("direct_contract_bindings_examined",0),
               facts.get("d3_true_but_binding_rejected_calls",0))
report = """
## CP3 full classification after binding check approval (modified by Codex)

### Scope, approval and method

On 2026-11-17 the user selected “Approve the project graph binding check (recommended)” (translated). authorization.json links to the original request SHA. The previous checkpoint's 762 members and seal were verified first. All new evidence went to cp3_binding_v1. Prior approvals for source discrepancies and filename + key5 remained valid. The original D3(a/b), single-file and 6c paths were retained. Project graph_usable also requires a direct contract type binding check. The check uses AST reference IDs within the compilation unit and the file and offset of native objects. It never infers targets from identical names. Unverifiable bindings cause graph rejection for that call. No installed packages, valid sources or version policies were changed.

### Full results

"""+paragraph+"\n\n"+corpus_table+"\n"+metrics+"""

Original corpora, working copies, stderr, AST-related facts and graphs are stored outside the repository. In this batch result_provenance links original and new result SHA digests and batch seals per unit. final_aggregate verifies every member before aggregation. A unit comprises each .sol entry and its closure. Closures can overlap. Success means all current acceptance conditions were met. It establishes neither contract safety nor the correctness of all Slither semantics.

### Classification of remaining failures

The denominator is all remaining failed units. A unit may belong to multiple categories, so percentages may sum to more than 100%. See failure_summary.category_unit_counts for per-corpus counts and up to three full SHA examples per category. Where fewer than three exist, only available examples are shown. unit_examples also supplies unit_id, entry SHA and result SHA for up to three complete units. Byte-identical entries can belong to distinct project closures, and each result SHA binds the corresponding complete record. The following categories retain zero observations — """+", ".join(zero)+".\n\n"+category_table+"""

The final D6 inventory joins the corpus-independent draft to the full frequency table and preserves the draft and its SHA. Frequency determines only implementation order. The integrity audit also verified the SHA of the identified Slither type parser source file, confirming that the native installation was unchanged.

All other templates are listed individually in failure_summary.other_templates and other_template_unit_counts with unit counts and example SHA digests. See unresolved_packages, unresolved_import_paths and relative_basename_candidates for package names, paths and relative file candidates. Package and path counts use import positions within units. For library index planning, distinct_source_import_statistics also gives counts by original position across overlapping closures.

The original aggregator obtained package and path fields from project assembly. Single-file CLI diagnostics lacked these fields. Final read-only statistics supplemented the counts using saved working source SHA digests and diagnostic byte positions. Validation passed for the 12 units observed at the time. Original classifications, results and production implementation were unchanged. Imports without a unique recoverable identity are explicitly counted in missing_import_identity_records. No guesses are made from basenames. Searches for relative file candidates stay within the declared project. Single-file cases do not trigger broader directory searches.

### D6 and CP4 inventories

"""+route_table+"""

See d6_cp4_final for complete mechanical checks by category, fallback routes, CP4 corruption operators and reasons for omitting source operators. All 29 categories and 125 breaking-change records are retained. Source operators delete or modify code in compilable base units satisfying D3. A case enters a category only after triggering its target diagnostic. No artificial source operators are supplied for Warning-only cases, runtime semantics, caller JSON or tool crashes without a general construction. Frequency determines implementation priority only. Rare and unobserved rule candidates are retained.

Rule prerequisites include D3, D7 checks for original bytes, offsets and node markers, edits confined to error lines and the approved project binding criterion. Cases with ambiguous equivalence, signatures or dependency identities go to an agent for analysis. Native Slither binding errors on valid source are tool limitations. Agents will not be asked to “repair” valid source. Only verified candidates are listed for 0.4.x tuple-call syntax. Actual rewriting remains for CP6. This run did not implement the CP4 benchmark or other dependency, structural or type repair rules.

### Known gaps and empirical checks of assumptions

The || pragma frequency appears above. Union evaluation and ascending version trials remain unimplemented. Slither still runs in-process without an enforced timeout. Completion of all selected invocations does not rule out future hangs. See failure_summary for the maximum completed Slither runtime. Subsequent work should isolate calls in subprocesses and set explicit deadlines. Original intervals relevant to the D19 lower bound (allowing 0.4.11 but excluding 0.4.12) are listed per unit in d19_intervals_allowing_0411_but_not_0412. The current lower bound of 0.4.12 remains unchanged.

Previously sealed findings were retained. Across 92 versions, diagnostic format changed at 0.6.0. The duplicate SPDX probe was rejected from 0.8.8 onward, while identical Solidity pragmas did not cause this failure. The equivalent tuple-call form passed its probe. AST-only output was insufficient for native Slither to avoid the tested codegen failure. The via-ir+optimizer combination in 0.8.38 passed the handwritten probe. This earlier evidence was neither rerun nor modified.

### Tests, delivery and limitations

Targeted tests recorded 32 passed, production 723 passed/6 skipped, mando 271 passed/458 skipped and DFG 2653 passed/9 existing warnings. See pytest_* receipts for commands, environments, exit codes and elapsed times. Precise alias rejection evidence was derived from existing test artifacts. Original D3(a/b) was true. For b, B.sol was expected while the native result was A.sol. No graph.json was written. The normal project across four versions verified seven direct type declarations and A/B call locations.

Production still contains 16 modules. Following this approval, only slither.py, pipeline.py, evaluation/report.py and project tests changed. Earlier CP3 changes are delivered together. See the final inventory for exact scope. No installations, downloads, LLM calls, training, GPU lock activity or global solc changes occurred. Cost was USD 0. Final doc_check, integrity audit, whitespace checks and local commit will be documented in a subsequent note. No automatic push.
"""
progress = """
## CP3 project binding check and full classification continued (2026-11-17, modified by Codex)

After user approval of the binding check, cp3_binding_v1 was added, preserving the previous 762-member checkpoint and earlier run state. Production changes were limited to slither.py and corresponding pipeline/report handling. Project tests were updated. New materials include evidence scripts, regression receipts, per-unit reuse/revalidation inventories, statistics and D6/CP4 inventories. DECISIONS records settled authorizations. CHANGE_LOG §32 documents implementation, issue resolution and resources. HANDOVER §§0–5 were synchronized and §6 was extended.

"""+paragraph+"\n\n"+metrics+"""

The existing production Python ran -B -m pytest -q -p no:cacheprovider compile_repair/tests (723/6). mando used the same directory (271/458). The mando DFG v2 directory yielded 2653 passed/9 warnings. Targeted tests yielded 32 passed. See pytest_* for full commands, baselines and durations. The new binding check is a user-approved acceptance condition in addition to D3. Original D3 facts and previous stop records were preserved. See import_statistics_validation for methods and evidence on supplementing package and path counts from single-file diagnostics.

Dependency and rule-based repairs, union pragmas, Slither subprocess deadlines and CP4 benchmark implementation remain future work. The inventories describe planned work only. Once complete, independently review CP3 before proceeding to subsequent prompts. See later notes here for final doc_check, integrity checks and commit status. No automatic push.
"""
change = "\n\n32.3/32.5 Full-run addendum (modified by Codex). "+paragraph+"\n\n"+metrics+"""

Revalidation of 343 projects yielded 230 successes/113 unrepaired cases. Status, selected versions, settings and flags matched the original records in every case. All 230 successful projects passed the new binding criterion. Three complete regression suites passed, with production 723/6, mando 271/458 and DFG 2653/9 existing warnings. Targeted tests yielded 32 passes. Missing single-file import fields were supplemented only in final read-only statistics, validated on 12 saved cases. Production and original results were unchanged. A review script briefly treated slither=null as a dict. Its reader was corrected. The failed startup precheck created no run. There were no experimental retries. See development_issues.

Category-level D6 and CP4 inventories are complete. All 29 categories/125 changes are retained. See failure_summary, result_provenance and d6_cp4_final for final statistics and SHA provenance. Mandatory doc_check and frozen_audit are pending subsequent documentation. No pass is claimed in advance. Local commit requires completion of all records and successful checks. No push.
"""
handover_note = "\n\n### 2026-11-17 CP3 project binding check and complete classification (modified by Codex)\n\n"+paragraph+"""

The user-authorized project check for direct contract types was added, retaining D3 and adding graph_usable. Incorrect or unverifiable bindings prevent successful graph storage. Results were 32 targeted, production 723/6, mando 271/458 and DFG 2653 passed. The previous checkpoint and interrupted run state were retained. Final read-only statistics supplement missing single-file package fields after position and SHA verification. Sections 0–5 now reflect current status, confirmed authorizations, run completion, tests, next steps and evidence locations. Prior §6 history remains intact. The report, CHANGE_LOG §32, PROGRESS and DECISIONS are synchronized. Local commit follows final documentation and integrity checks. No push, installations, downloads, LLM calls, training or global solc changes.
"""
completed_at = datetime.now(timezone(timedelta(hours=-5))).isoformat(timespec="seconds")
completion_note = "\n\nComplete classification recorded at " + completed_at + " (America/New_York, EST, using the system time of this script). The authorization date remains 2026-11-17.\n"
report += completion_note
progress = progress.replace("continued (2026-11-17, modified by", "continued (" + completed_at[:10] + ", modified by") + completion_note
change += completion_note
handover_note = handover_note.replace("### 2026-11-17 CP3", "### " + completed_at[:10] + " CP3") + completion_note
blocker_note = '\n\nFinal review paused (2026-11-18, modified by Codex). Full observation statistics have been generated, but CP3 has yet to pass final acceptance. In 11 DAppSCAN projects, entry paths began with hyphens. project_command and slither_arguments passed these entries unchanged. In 315 calls solc interpreted the paths as options and rejected them. This is an argument assembly issue unrelated to source corruption. The original 9,921 remaining failures include these 11 cases. Current figures are pre-correction observations only. See leading_dash_review_request.json for the exact inventory, commands, SHA digests, limited ./ prefix proposal and request to revalidate 11 units in a new batch. The user has been asked. No arguments have been changed and no rerun has occurred. Preserve this batch, all earlier artifacts and their statistics. After correction, create a separate batch replacing only these 11 observations. Do not report current figures as final accepted results.\n\nAll three final uncached regression suites passed but did not cover the newly identified leading-hyphen issue. They cannot justify CP3 acceptance. Automatic approval for reading the completion receipt timed out once. A single read-only retry permitted by the tool succeeded. New WSL commands then briefly reported Wsl/Service/0x8007274c. A read-only UNC check was used and work continued after a minimal connectivity probe confirmed recovery. WSL was not restarted and network settings were unchanged. The first diagnostic extraction omitted the reason field. A subsequent pass covered only the continuation batch and found 10 cases. Adding the project revalidation batch confirmed 11 in total. These were read-only extraction corrections. Compilation was never retried.\n'
report += blocker_note
progress += blocker_note
change += blocker_note
handover_note += blocker_note
updates = {
    M/"CP3_REPORT.md":report, M/"PROGRESS.md":progress,
    M/"docs/CHANGE_LOG.md":change, M/"docs/HANDOVER.md":handover_note
}
for path, text in updates.items():
    assert text[:80] not in path.read_text(), str(path)
for path, text in updates.items():
    with path.open("a") as f:
        f.write(text)
p=M/"docs/HANDOVER.md"
s=p.read_text().replace("Full classification is resuming in a new batch. Final CP3 statistics and acceptance are pending.",
                       "Full classification and the D6/CP4 inventories are complete. Local commit follows final document and integrity checks.")
s=s.replace("DFG in progress", "DFG 2653 passed/9 existing warnings")
s=s.replace("30,199 units awaiting continuation", "Continuation complete for 30,199 units")
s=s.replace("30,199 units in progress", "Continuation complete for 30,199 units")
s=s.replace("Local commit after the full run and final checks", "Local commit after final checks")
s=s.replace("Full classification and the D6/CP4 inventories are complete. Local commit follows final document and integrity checks.", "Full observations and the D6/CP4 inventories are complete, but 11 entry argument errors were found. Final CP3 acceptance is paused pending authorization to correct them.")
s=s.replace("No commit or push yet. Local commit after final checks", "No commit or push yet. Awaiting authorization to correct 11 entry argument errors")
p.write_text(s)
p=B/"README.md"
with p.open("a") as f:
    f.write("\nFull-run addendum (Codex). "+paragraph+"\n\n"+metrics+
            "\n\nfailure_summary, result_provenance and d6_cp4_final provide the final statistics. Use final_aggregate and write_final_docs to review the procedure. They refuse to overwrite results. See subsequent records for final audit and documentation receipts.\n")
with (B/"README.md").open("a") as f:f.write(blocker_note)
print(json.dumps({"written_documents":len(updates)+1,"total":total,"success":success,"failed":failed}))
