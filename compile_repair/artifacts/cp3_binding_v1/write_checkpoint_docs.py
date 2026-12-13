"""Record a reviewed CP3 checkpoint without claiming final acceptance."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
B=Path(__file__).resolve().parent
M=ROOT/"compile_repair"
audit=json.loads((B/"frozen_audit.json").read_text());assert audit["passed"]
doc=json.loads((B/"doc_check_v1.json").read_text());assert doc["passed"]
tests={k:json.loads((B/("pytest_"+k+"_final_v1.json")).read_text()) for k in ["production","mando","dfg"]}
assert all(v["accepted"] for v in tests.values())
stamp=datetime.now(timezone(timedelta(hours=-5))).isoformat(timespec="seconds")
facts=json.loads((B/"failure_summary.json").read_text())["measurement_facts"]
assert facts.get("d3_true_but_binding_rejected_calls",0)==0
note=("""
Final checks for this batch (modified by Codex, %s, America/New_York/EST). All 31,071 observations and both new run seals were verified, covering 2,385 files in the revalidation batch and 193,136 in the continuation batch. Run implementation SHA digests matched the current 16 modules. All three final uncached regression suites passed. Production recorded 723 passed/6 skipped (%.3f seconds), mando 271 passed/458 skipped (%.3f seconds) and DFG 2653 passed/9 existing warnings (%.3f seconds). See pytest_*_final_v1.json. The 32 targeted passes use the existing receipt from this run without further execution.

All 7 document bodies passed the UTF-8/CJK checks in doc_check_v1. Recheck final bytes with doc_check_v2.json after appending this note. frozen_audit passed. Unchanged items included 28,908 protected tracked files, 25,828 earlier sealed files, 753 protected members of the previous checkpoint, 29,611 external corpus files and 10 reference materials. The 96 solc-related files, 145/118 metadata files across both environments, 354 DFG references and native Slither type parser SHA were preserved. All historical document prefixes were retained. These independently defined scopes may overlap and cannot be summed as a count of distinct files.

The full run checked 34,973 direct contract type declarations. The number of calls with D3 true but rejected by the new binding check was 0. In all 139 uncertified project calls Slither construction failed. Reporting 139 incorrect bindings would be inaccurate. The handwritten alias case independently demonstrated that the known incorrect binding causes graph rejection. Original D3 facts, sources and installed packages remain unchanged.

Final CP3 acceptance is still suspended. The 11 entries beginning with a hyphen were misinterpreted as solc options (315 calls). See leading_dash_review_request.json for the proposed correction. Approval is pending. No project.py changes or revalidation have occurred. The current statistics describe complete observations before correction and cannot establish CP3 completion. This local checkpoint follows the interim stop requirements in PROMPTS. The CP3 commit containing this entry identifies the checkpoint. No push, installations, downloads, LLM calls, training, GPU lock operations, global solc or network changes occurred. All original data and new run evidence are retained. Any subsequent correction requires a new batch.
""" % (stamp,tests["production"]["elapsed_seconds"],tests["mando"]["elapsed_seconds"],tests["dfg"]["elapsed_seconds"]))
for path,heading in [(M/"CP3_REPORT.md","\n\n### Final checks and pending questions\n\n"),
                     (M/"PROGRESS.md","\n\nFinal note for this batch\n\n"),
                     (M/"docs/CHANGE_LOG.md","\n\n#### 32.5.1 Full observation checks and pause pending confirmation (2026-11-18, modified by Codex)\n\n")]:
 with path.open("a",encoding="utf8") as f:f.write(heading+note)
p=M/"docs/HANDOVER.md";old=p.read_text();history=old[old.index("## 6. "):]
head="""# CompileRepair handover

> Read §§0–5 here, PROMPTS r2.13 §4.1/§4.5, the latest continuation of CP3_REPORT, artifacts/cp3_binding_v1/README and leading_dash_review_request, DECISIONS and CHANGE_LOG §32 first. The history in §6 is append-only.

## 0. Summary

The approved project graph binding check was implemented. All 31,071 units were observed, and final regression and integrity audits passed. Final review identified argument errors in 11 entries beginning with hyphens. CP3 remains incomplete pending the user's decision on correction and revalidation.

## 1. Current status

| Item | Status | Evidence |
|---|---|---|
| Current implementation | Projects retain D3 and additionally check direct contract type bindings. No successful graph is stored for incorrect or unverifiable bindings | slither.py, pipeline.py, report.py |
| Full observations | 31,071 units, 21,150 successes, 9,921 remaining failures. The 236 non-Solidity cases are counted separately | failure_summary, result_provenance |
| Current blocker | solc treated 11 entries beginning with - as options in 315 calls. These cannot count as source errors | leading_dash_review_request |
| Confirmed authorization | 897 inputs, filename + key5 and project binding check approved | Respective authorization records |
| Pending confirmation | Prefix only entries beginning with - with ./, then revalidate 11 units in a new batch after probes pass on four versions | Request sent. Do not seek existing approvals again |
| Tests | 32 targeted, production 723/6, mando 271/458, DFG 2653/9 existing warnings | pytest_* receipts |
| Checks | All seven passed doc_check_v1. frozen_audit passed. Check v2 after this note | doc_check_v*, frozen_audit |
| Delivery scope | Local checkpoint. Final CP3 acceptance pending. No push | CP3 commit containing this record and work inventory |

## 2. Branch and worktree

Worktree /home/zhao/SmartContract/ge-sc-llm-compile, branch compile-repair. The task began at dc6c5fb44041e1023daef1bfd7d9760f534c7f0a. The CP3 commit containing this record identifies the delivery, with separate implementation SHA digests for 16 modules. A pull was already performed earlier in this task. No further pull occurred in the modified worktree.

This batch stores authorization, full observations, tests, pending requests and the sealed inventory under artifacts/cp3_binding_v1. cp3_continue_v1 and earlier artifacts remain read-only. Original corpora and batch outputs are outside the repository in /home/zhao/SmartContract/corpora and compile-repair-local. Earlier untracked temporary artifacts remain in place and outside this delivery.

## 3. Environment

Production used Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. mando used Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. The existing toolchain supplied 92 supported versions. All 96 solc-related files were verified unchanged. No installation, upgrade or global solc switch occurred.

Run from the repository root with PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1, OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2. TREE_SITTER_LIB_DIR retains the existing linux-x86_64 path. CPU, USD 0, no LLM, HGT or GPU lock activity. WSL briefly returned 0x8007274c. A minimal read-only check later confirmed recovery without a restart or network change.

## 4. Required reading and next steps

1. The target is arbitrary future contracts. Corpora are for evaluation only. Retain 29 categories and 125 breaking changes. Frequency determines implementation order only.
2. The user’s instruction “Approve the project graph binding check (recommended)” (translated) has been implemented. Do not ask again. The new entry argument correction awaits a response.
3. See leading_dash_review_request for commands, source/result SHA digests and exact scope for the 11 entries. The proposed ./ prefix alone has not been implemented. Only after approval, apply the correction, run four-version probes and revalidate the 11 units in a new batch. Stop on any anomaly.
4. Current full observations count each unit once. They include 529 reused single-file cases, 343 newly validated projects and 30,199 continued cases. Preserve the superseded observations and original 9 interrupted compilations.
5. Current figures of 21,150/9,921 precede correction. The 11 cases are invocation assembly failures and cannot count as source corruption. Aggregate new results separately and identify the original observation behind each replacement.
6. Project graph_usable adds a direct contract type binding check. D3 facts are retained. The check does not cover all nested types, expressions, inheritance or IR semantics. Success cannot establish correctness of the entire graph.
7. No full-run call had D3 true with a rejection by the new binding check. Slither construction failed in all 139 uncertified calls. These cannot be counted as 139 incorrect bindings. Retain the precise rejection evidence for the handwritten alias case.
8. Union handling for || pragmas and the lack of an in-process Slither timeout remain for later CPs. No dependency additions, tuple rewrites or CP4 benchmark implementation here.
9. Do not run corpus scripts or redistribute external source code. External inputs are read-only. Preserve sources, the Slither installation and global solc.
10. Leave the original scripts, models, root handover/training documents, EdgeSem worktree and earlier artifacts intact. Retain Python 3.7, layering and the 30-module limit. There are currently 16 modules.
11. Record the correction plan and all issue handling in this module's CHANGE_LOG/HANDOVER/PROGRESS/CP3_REPORT. Previous history is append-only.
12. CP3 is still incomplete. Passing routine tests cannot resolve the entry argument issue they did not cover.

## 5. Key paths

| Contents under compile_repair | Path |
|---|---|
| Current authorization and original request | artifacts/cp3_binding_v1/authorization.json, cp3_continue_v1/alias_binding_review_request.json |
| Pending confirmation | cp3_binding_v1/leading_dash_review_request.json, acceptance_status.json |
| Full observations and provenance | cp3_binding_v1/failure_summary.json, result_provenance.json |
| D6 and CP4 inventories | cp3_binding_v1/d6_cp4_final.json |
| Native binding error rejection and positive cases | cp3_binding_v1/binding_rejection_acceptance, pytest_targeted_v1 |
| Tests and integrity checks | cp3_binding_v1/pytest_*_final_v1, doc_check_v*, frozen_audit |
| Inputs and taxonomy | cp3_continue_v1/unit_inventory.jsonl, taxonomy_verified.json |
| Report and handover | CP3_REPORT, PROGRESS, docs/CHANGE_LOG §32, DECISIONS |

---

"""
history+="\n\n### 2026-11-18 CP3 full observations and pause over entry arguments (modified by Codex)\n\n"+note+"\nSections 0–5 now reflect the actual full observations, test and audit results, incomplete status and scope of the pending correction. The existing history in §6 remains byte-identical.\n"
p.write_text(head+history,encoding="utf8")
with (B/"README.md").open("a",encoding="utf8") as f:f.write("\n\n## Closing status of this batch\n\n"+note)
with (B/"closure_record.json").open("x") as f:
 json.dump({"recorded_at_est":stamp,"status":"awaiting_leading_dash_entry_decision","cp3_complete":False,"tests_passed":True,"frozen_audit_passed":True,"doc_check_v1_passed":True,"doc_check_after_append":"v2 pending","native_binding_rejections_with_d3_true":0,"no_experimental_retry":True,"push_performed":False},f,indent=2);f.write("\n")
print(json.dumps({"records_written":5,"recorded_at_est":stamp,"cp3_complete":False}))
