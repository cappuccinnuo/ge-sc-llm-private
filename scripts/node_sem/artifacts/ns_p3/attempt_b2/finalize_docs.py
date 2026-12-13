"""Append NS-P3b2 records only after verified production and all tests succeed."""
from pathlib import Path
import hashlib,json,subprocess
from datetime import datetime
from scripts.DFG.dfg_v2.benchmark_v2.prepare import read,checked,ref,write
ROOT=Path.cwd();BASE=Path(__file__).resolve().parent
assert read(BASE/"pipeline_status.json")["status"]=="complete"
assert read(BASE/"tests_status_v2.json")["status"]=="complete"
assert read(BASE/"acceptance_status.json")["status"]=="complete"
validation=read(BASE/"acceptance/validation.json")
assert validation["passed"]
assert read(BASE/"acceptance/validation.seal.json")["validation"]==ref(BASE/"acceptance/validation.json")
comparison=read(BASE/"comparison/summary.json")
assert comparison["passed"]
stats=read(BASE/"acceptance/stats.json")
runs=read(BASE/"tests_v2.json")
assert len(runs)==4 and all(r["exit_code"]==0 for r in runs)
started=read(BASE/"started.json")
for rel,item in started["documents"].items():
 data=(ROOT/rel).read_bytes()
 assert len(data)==item["bytes"] and hashlib.sha256(data).hexdigest()==item["sha256"]
date=datetime.now().date().isoformat()
table=["| Task | Rows | Checked arithmetic=1 | Checked arithmetic unknown | CTX rows changed per set | FROM unknown old→new | FROM entry |",
       "|---|---:|---:|---:|---:|---:|---:|"]
encoding=["| Task | Names | Distinct texts | Rows with a changed truncation level | Seconds |",
          "|---|---|---:|---:|---:|"]
for task,s in comparison["tasks"].items():
 field=stats["tasks"][task]["names"]["original"]["fields"]["FROM"]
 old=read(ROOT/"scripts/node_sem/artifacts/ctx_v1/original"/task/"ctx_fields.manifest.json")["statistics"]["FROM"]
 table.append("| {} | {} | {} | {} | {} | {}→{} | {} |".format(task,stats["tasks"][task]["rows"],
  s["changes"]["arith.checked_by_helper=true"],s["changes"]["unknown.checked_call=true"],
  s["names"]["original"]["changed_rows"],old["unknown"],field["unknown"],field["entry"]))
 for mode,item in s["names"].items():
  e=item["encoding"]
  encoding.append("| {} | {} | {} | {} | {:.3f} |".format(task,mode,e["unique_texts"],item["stage_changed_rows"],e["elapsed_seconds"]))
table="\n".join(table);encoding="\n".join(encoding)
first=next(iter(comparison["tasks"].values()))["names"]["original"]["encoding"]
encoder_note=("CodeT5p110m revision "+first["revision"]+", asset SHA "+first["model_sha256"]+
 ", pooling="+first["pooling"]+", precision="+first["inference_dtype"]+
 ", max_length="+str(first["max_length"])+". The original assets and offline environment were reused without downloads, installations or tokenizer changes.")

seconds=sum(n["encoding"]["elapsed_seconds"] for s in comparison["tasks"].values() for n in s["names"].values())
peak=max(n["encoding"]["peak_allocated_bytes"] for s in comparison["tasks"].values() for n in s["names"].values())/2**20
dims=sorted({x["dimension"] for x in validation["assemblies"]})
assert dims==[514,760] and len(validation["assemblies"])==32
intro=("Inputs were node-sem@"+started["head"][:8]+" and PROMPTS r13 (document dated 2026-11-03), synchronized by fast-forward under shared §5.1. Implementation and documentation by Codex. "
"This round covered only NS-P3b2, with no training or progression to NS-P4. The primary view remained original, with locally masked CTX as a control. There was no switch to an anonymized primary view.")
logic="""- static_profile.py / behavior_schema.json use schema version nodesem-static-v2, expanding from 243 to 245 dimensions. G adds arith.checked_by_helper and N adds unknown.checked_call. Both supported and result_condition_check=true are strictly required. For ambiguous unknowns, the value is 0 and N is 1. Applicability follows checked_call.
- The field attribute unknown_policy=keep_true governs multi-hot B, C and D/D1/D2. When a field is unknown, established true values remain set with N=1. D excludes none via unknown_exclude. The one-hot B read/write counts and other zero policies remain unchanged. No field names are hard-coded to retain values under uncertainty.
- The only change in ctx_alignment.py adds node_kind to the existing exact-projection sidecar. The ctx_fields.py module generates entry from function-entry identity and parameter declaration roles. Non-entry or indeterminate sources remain unknown. Local relative distances are unchanged. Constructors and fallback functions retain the function fact category. Modifiers retain modifier.
- The p3_prepare.py module counts entry and unknown separately. The original facts, code text, DFG, graph, labels and folds remain unchanged. The new attempt_b2 directory is created exclusively. Existing ns_p3 artifacts and seals remain in place, with the previous CURRENT copied to the archive first.
- The p3_acceptance.py module adds explicit new-directory and snapshot arguments while preserving the default entry point. The new p3b2_acceptance.py module realigns columns by name under the old schema, examines STATIC column by column and CTX character by character, and verifies previous implementation SHA values against Git blobs at aa81bcde. The modified producer cannot represent the version that generated earlier artifacts. Archive verification preserves the earlier seal. New carrier acceptance still requires strict SHA verification of the current implementation.
- New tests in tests/test_p3b2.py cover checking functions and ambiguity, three-valued logic, entry identity and counterexamples, and independent rejection of discrepancies. The test_ctx_static dimension and policy assertions follow the new 245-column contract while retaining existing Oracle, perturbation, identity and unknown checks."""
verification="""The 746 NodeSem, 2653 DFG v2, 223 original DDG/graph_utils and 6 offline budget tests yielded 3628 passes, with 0 final failures, 0 skips and 4+9+29=42 pre-existing DGL distutils/NetworkX gpickle deprecation warnings. All 52 Oracle renaming and re-extraction cases, STATIC and masked invariance checks, label/metadata/DOT prefix perturbations and invalid-anchor rejection checks continued to pass. AST evidence covers both unique helpers and ambiguity from identical names. No Solidity compilation was performed on the examples this round.
Each of the 8 CTX sets matched bit for bit over two passes, with 0 error and 0 implicit tail truncations. The model, revision, asset SHA, pooling, fp16, 256-token limit and two-pass rule were unchanged. The original encode_ctx.py and ctx_budget.py were untouched. All 8 CTX + 4 STATIC + 4 previous CODE carriers and 32 actual assemblies passed acceptance. S3=514 and S4=760, matching FeatureSpec.carrier_dim() on both G0/G3R.
8H execution.load and runtime_resume_v2 passed verification. All 22813 frozen historical files remained unchanged. Only authorized files and the three append-only documents differed from the snapshot taken at the start of this round. The facts CURRENT still points to accepted_attempt4. Training scores were never read and labels were never used for grouping."""
limits="""- The background states that checked_call was absent from STATIC and CTX. For this round, §1 requires only additional STATIC columns, and §2/§3 allow only unknown→entry for CTX. Thus STATIC now includes the checking summary. CTX has no additional field and the text design remains within scope.
- For reentrancy nodes, 468/6635 FROM rows (7.05%) still contain unknown. L1 lacks support for 439 rows. In 29 rows, existing facts classify loop update expressions as other with offset=None. The source nodes exist, but the frozen relative distance is undefined. These are not parameter entries, so blanket conversion to entry would be invalid. Facts were left intact regardless of the unknown rate. The 11 rows containing both entry and unknown preclude treating these counts as mutually exclusive when subtracting.
- Local masking differs from 8G whole-file anonymization and cannot eliminate naming shortcuts in original-name CODE. The primary original-name view and historical anonymization interfaces remain in place. Future comparisons require a matching original-name S0. Anonymized 8H scores cannot serve as a paired baseline.
- The restricted AST facts backend still lacks full Solidity binding and alias analysis. The new bits describe checked arithmetic without establishing safety. No new F1 conclusions follow.
- As arranged by the user, the final experiments will run on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. The server was neither deployed nor tested this round. Models and artifacts remain in the WSL working tree without additional copies on drive C."""
commands="""    python -B -m scripts.node_sem.p3_prepare --task <task> --ctx-out <new_dir>/fields/original/<task> --static-out <new_dir>/static/original/<task>
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B scripts/node_sem/offline/encode_ctx.py --fields <fields_jsonl> --out <new_encoding_dir>
    CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p3b2_acceptance --base scripts/node_sem/artifacts/ns_p3/attempt_b2
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B -m unittest discover -s scripts/node_sem/offline -p test_ctx_budget.py
"""
failures="""Development failures were preserved. The first run yielded 4 failures and 90 passes because tests used nonexistent constructor/fallback fact enumerations. After switching to the actual unified function category, we found that L1 already lacked support for the modifier fixture, making entry an invalid expectation. The test now explicitly asserts unknown and retains the supported constructor case. All 94 tests then passed. The initial full run yielded 1 failure and 744 passes because the new difference-test fixture lacked file metadata. After completing its identity metadata and adding a STATIC tampering rejection test, 746 tests passed. These fixture issues led to no relaxation of production logic or critical acceptance assertions. Formal preparation and encoding incurred no failures or retries."""
restored=read(BASE/"restored_true_rows.json")
restored_note="Actual rows restored (multi-hot B/all five C bits/D–D2, deduplicated within task) "+str(restored)+". For C, counting only the first four bits yields 31/31/35/31, matching the background counts. Including the explicitly required ext_call_in_loop adds 4 rows per task. State read/write entries need not correspond to multi-hot bits. For example, the one-hot count of scalar reads remains 0 when unknown. Raw entry counts therefore cannot be treated as counts of restored rows."
verification=restored_note+"\n\n"+encoder_note+"\n\n"+verification
report="# NS-P3b2 — Acceptance of three-valued STATIC corrections and CTX entry labels\n\nDate "+date+". "+intro+"\n\n## Implementation\n\n"+logic+"\n\n## Observed changes\n\n"+table+"""
\nChanges in the previous 243 columns were confined to 0→1 transitions on unknown rows in authorized keep_true columns. Both new columns were independently recomputed from sealed checked_call facts. See comparison/summary.json for old and new indices and counts of changes by column. Row-level checks of original-name and masked CTX allowed only unknown→entry for FROM entry and parameter sources. All other characters matched exactly. The four tasks had 4602/3118/3671/1942 changed rows, respectively. Cross-task occurrences do not constitute independent source samples.
\n## Encoding and truncation\n\n"""+encoding+"\n\nSuccessful encoding took {:.3f} seconds in total. Peak allocated memory reached {:.3f} MiB. Timing includes loading, length control, two inference passes, output and verification. These values do not measure GPU computation alone or device-wide memory use.".format(seconds,peak)+"\n\n## Acceptance checks and failure records\n\n"+verification+"\n\n"+failures+"\n\n## Limitations and protocol review\n\n"+limits+"\n\n## Commands executed and artifacts\n\n"+commands+"""
\nAll runs used PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and the original TREE_SITTER_LIB_DIR. Offline GPU encoding used the original nonblocking .training.lock check and ran one process at a time. See attempt_b2/pipeline_runs.json for the runner, full commands and timings, tests_v2.json for tests and acceptance_status.json for overall acceptance.
\nNew results reside in artifacts/ns_p3/attempt_b2. The comparison directory holds row-level differences and column-name mappings. The acceptance directory holds carrier and frozen-input checks. The ns_p3/CURRENT pointer changed only after all checks passed. The previous_CURRENT and all earlier artifacts remain available. Three historical documents were updated by appending only, with checks of original prefix SHA values and UTF-8/CJK. Source code, reports, field text, manifests, statistics and test records were committed locally under the existing process. NPZ files, weights and the HF cache remain local only. No automatic push or transition to NS-P4 occurred.
"""
report_path=ROOT/"scripts/node_sem/NS_P3B2_REPORT.md"
with report_path.open("x",encoding="utf8") as out:out.write(report)
detailed="\n\n## 81. "+date+" NodeSem NS-P3b2 — STATIC additions, three-valued logic and CTX entry sources (Codex)\n\n"
detailed+="### 81.1 Inputs, scope and implementation choices\n\n"+intro+"\n\n"+logic
detailed+="\n\n### 81.2 Data changes and encoding\n\n"+table+"\n\n"+encoding
detailed+="\n\nSee attempt_b2/comparison/summary.json for mappings and counts by column. Row-level text differences were confined to unknown→entry, with 0 unauthorized differences. Successful encoding took {:.3f} seconds and peak allocated memory reached {:.3f} MiB. This does not measure full-graph training memory requirements.".format(seconds,peak)
detailed+="\n\n### 81.3 Tests, identity checks and failure evidence\n\n"+verification+"\n\n"+failures
detailed+="\n\n### 81.4 Commands, archiving and outstanding limitations\n\n"+commands+"\n"+limits
detailed+="\n\nThe three r13 corrections were implemented under the user's authorization for this round without new deviations or unconfirmed substitutions. The previous producer SHA was verified against aa81bcde. The new version has a separate binding. The previous seal is intact and the previous 243 dimensions remain separate from the new 245. CURRENT switched to attempt_b2 after acceptance, with the previous CURRENT preserved. Three documents received append-only updates. See NS_P3B2_REPORT.md and decisions.json. Only a local commit was made, without pushing or starting NS-P4.\n"
short=("\n\n### "+date+" NodeSem NS-P3b2 complete (edited by Codex)\n\n"
"Under r13, two STATIC columns for checked arithmetic and three-valued corrections to B/C/D increased dimensionality from 243 to 245. CTX function entry and parameter sources changed from unknown to entry. Original-name and locally masked sets each had 52418 rows re-encoded. All 8 sets matched bitwise over two passes. Existing facts, graphs, labels, DFG, HGT, tokenizer and 8H were unchanged. Helper counts for the 4 tasks were 214/103/271/105, with 0 unauthorized column or text differences.\n\n"
"A total of 3628 tests passed with 42 pre-existing warnings. Acceptance covered 32 actual carrier combinations, S3/S4=514/760, previous CODE, the effective 8H runtime and 22813 frozen files. The new CURRENT points to ns_p3/attempt_b2. Earlier artifacts remain available. See training_changes §81 and NS_P3B2_REPORT for detailed choices, commands and fixture failures. Of 468 remaining unknowns in reentrancy FROM, 439 reflect L1 fallback and 29 loop updates lack relative distances. None were artificially assigned entry.\n\n"
"The primary view remains original. Masking serves only as a CTX name control. This round included no HGT training, new F1 scores or progression to NS-P4. Changes were committed locally without automatic pushing. The user plans to run the final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. The server remains untested.\n")
progress=short.replace("### ","## ",1)+"\nFiles include static_profile, behavior_schema, ctx_alignment, ctx_fields, p3_prepare and p3_acceptance. The changes add p3b2_acceptance and test_p3b2 and update earlier dimension and unknown-policy assertions. Schema attributes govern keep_true/zero and exclusion of none. Exact projection metadata identifies entries. The attempt_b2 directory records source provenance, version SHA values, fields, encodings, STATIC, column comparisons, truncation changes and archived producer verification. No alternative design requires further approval. Only STATIC incorporates checked_call this round. CTX changes are strictly limited to entry substitution.\n"
for rel,text in (("docs/training_changes_2026-10-07.md",detailed),("HANDOVER.md",short),("scripts/node_sem/PROGRESS.md",progress)):
 with (ROOT/rel).open("a",encoding="utf8") as out:out.write(text)
docs=[str(report_path)]+[str(ROOT/rel)+":"+str(item["bytes"]) for rel,item in started["documents"].items()]
cmd=["/home/zhao/miniconda3/envs/mando/bin/python","-B","-m","scripts.node_sem.doc_check"]+docs
result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,universal_newlines=True)
(BASE/"doc_check.log").write_text(result.stdout,encoding="utf8")
if result.returncode:raise RuntimeError("Document check failed")
for rel,item in started["documents"].items():
 assert hashlib.sha256((ROOT/rel).read_bytes()[:item["bytes"]]).hexdigest()==item["sha256"]
new_current=dict(validation=ref(BASE/"acceptance/validation.json"),seal=ref(BASE/"acceptance/validation.seal.json"),
 stats=ref(BASE/"acceptance/stats.json"),encoding_index=ref(BASE/"encoding_index.json"),
 comparison=ref(BASE/"comparison/summary.json"),previous_current=ref(BASE/"previous_CURRENT.json"))
write(BASE/"new_CURRENT.json",new_current)
current=ROOT/"scripts/node_sem/artifacts/ns_p3/CURRENT.json"
assert current.read_bytes()==(BASE/"previous_CURRENT.json").read_bytes()
temporary=current.with_name("CURRENT.b2.tmp")
with temporary.open("xb") as stream:stream.write((BASE/"new_CURRENT.json").read_bytes())
temporary.replace(current)
write(BASE/"documentation.json",dict(report=ref(report_path),docs={rel:ref(ROOT/rel) for rel in started["documents"]},
 original_prefixes_unchanged=True,doc_check_exit=0,current=ref(current),training_executed=False))
print(result.stdout)
print("NS-P3b2 docs appended and CURRENT atomically updated")
