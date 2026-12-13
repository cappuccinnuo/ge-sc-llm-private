"""Finalize append-only documentation after sealed NS-P3b acceptance."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[4]
B=ROOT/"scripts/node_sem/artifacts/ns_p3"
A=B/"acceptance_v1"
v=json.loads((A/"validation.json").read_text())
s=json.loads((A/"stats.json").read_text())
assert v["passed"] and len(v["assemblies"])==32
assert all(not x["unexpected"] for x in v["masked_scan"].values())
enc=[(task,mode,data["encoding"]) for task,t in s["tasks"].items() for mode,data in t["names"].items()]
assert len(enc)==8 and all(e["repeat_bitwise"] and e["repeat_max_abs_error"]==0 for _,_,e in enc)
assert json.loads((B/"resume_attempt2/node_sem_verified_run.json").read_text())["exit_code"]==0
assert all(x["exit_code"]==0 for x in json.loads((B/"resume_attempt2/test_runs.json").read_text()))
def ref(p):return dict(path=str(p.resolve()),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def write(p,text):
 with p.open("x",encoding="utf8") as f:f.write(text)
write(B/"stats.json",(A/"stats.json").read_text())
write(B/"CURRENT.json",json.dumps(dict(validation=ref(A/"validation.json"),seal=ref(A/"validation.seal.json"),
 stats=ref(B/"stats.json"),encoding_index=ref(B/"resume_attempt2/encoding_index.json")),indent=2)+"\n")
table="| Task | names | Rows | Distinct texts | Deduplication rate | Total seconds | Final truncation level 0/1/2/3/4/5/6/7/8 |\n| --- | --- | ---: | ---: | ---: | ---: | --- |\n"
for task,mode,e in enc:
 table+="| {} | {} | {} | {} | {:.2%} | {:.3f} | {} |\n".format(task,mode,e["rows"],e["unique_texts"],e["deduplication_rate"],e["elapsed_seconds"],"/".join(str(e["stages"].get(str(i),0)) for i in range(9)))
resources="Successful encoding took {:.3f} seconds in total. Peak allocated memory per process reached {:.3f} MiB. ".format(sum(e["elapsed_seconds"] for _,_,e in enc),max(e["peak_allocated_bytes"] for _,_,e in enc)/2**20)
implementation="""
- ctx_alignment.py joins exact AST identities via the frozen ProjectionView/Projector and supplies FUNC signatures, declaration roles and identifier spans. The temporary sidecar preserves facts, DFG and graph data and avoids nearest-line heuristics. Identifiers wrapped at the same span in compatible ASTs are processed once.
- ctx_fields.py fixes field order and applicability, handles UNKNOWN per field and selects up to 2 entries each for FROM/TO by relative distance. The original view preserves spelling. The masked view assigns STATE/PARAM/LOCAL/FUNC/TYPE/IDENT placeholders by first occurrence within each node and declaration role, retaining built-ins, keywords and literals.
- static_profile.py and behavior_schema.json define declarative column ranges, applicability, one-hot/multi-hot coding, unknown bits and encode/explain round trips. K/L/M inventories derive from facts_schema independently of variable spelling, file identity, pragma version or labels.
- p3_prepare.py first verifies CURRENT, seal, validation, dependency closure and source/text/graph identities. It then creates field and STATIC outputs and manifests exclusively. STATIC uses binary float32 values with present true throughout.
- offline/encode_ctx.py and ctx_budget.py provide a separate CTX entry point, reusing the frozen loading configuration, pooling, locking, deduplication and repeated encoding routines in the original encode.py. Length limits apply in stages, with evidence recorded for each row.
- p3_acceptance.py independently recomputes STATIC, scans all masked text lexically, checks encoding and carrier identities, performs 32 assemblies and verifies previous CODE and the 8H runtime closure.
- tests/test_ctx_static.py, test_p3_acceptance.py and offline/test_ctx_budget.py cover semantics, unknowns, re-extraction after renaming in 52 Oracle cases, perturbations, length budgets, name leakage and rejection of seal tampering.
"""
decisions="""
1. The user approved a separate encode_ctx.py to preserve the original encode.py. The previous M1 manifest binds its SHA, so adding --ctx directly would invalidate acceptance of earlier artifacts.
2. The user approved read-only AST metadata because sealed facts/text lack FUNC signatures and complete STMT/FROM identifier positions. The original Projector provides exact alignment with declaration roles and explicit IDENT fallback. Names are never extracted from symbol identity strings. The original facts remain unchanged.
3. The user approved level 8 length control after the original seven stages because long FROM/TO fields can leave more than 256 tokens even with an empty STMT. Field contents are shortened in fixed priority order while all tags are retained. Counts are reported separately. This avoids relying on tokenizer tail truncation that would remove DEF/USE.
4. The original encoding and regression processes or sessions disappeared without evidence of failure or completion. The cause remains unknown. The user approved preserving the evidence, verifying and reusing the first successful result, completing only the remaining 7 items in the new resume_attempt2 and finishing the interrupted regression suite. Parameters remained unchanged and there were no unbounded automatic retries.
"""
limits="""
- The primary view remains original. The existing anonymous configuration, text/CODE/carrier interfaces and historical files remain available for future comparisons. This round neither read anonymized artifacts nor generated anonymized facts. Masking serves only as a local CTX control and differs from the 8G/8H whole-file anonymized view. The full path from anonymized facts to CTX remains unconnected. Future comparisons require a separate explicit binding.
- The approved single-level checked_call arithmetic summary remained unencoded because the tables in §4.5/4.6 omitted it. Within tasks, counts of supported rows with result_condition_check=true were 214/103 for AC contracts/nodes and 271/105 for reentrancy contracts/nodes. Thus some extracted semantics remain outside the feature set. No ad hoc dimension increase invalidated this batch. See unconsumed_facts.json for evidence.
- Constraints on AST, declaration, alias and call analysis remain. Unknown does not imply false. No new Solidity compilation checks were performed. Locally masked CTX cannot remove shortcuts from original-name CODE or strings. Future comparisons require a matched original-name S0. Previous anonymized 8H scores cannot serve as a paired baseline.
- Truncated text provides encoding features. It may lack complete syntax and is never passed back to the semantic analyzer. This round included no formal or smoke-test HGT training, new F1 scores, NS-P4 fusion or subsequent batches.
- The user plans to use a server with sufficient GPU memory for final experiments. The current RTX3050 4 GiB limit applies only to local development. No server was deployed or tested this round. Artifacts reside in the WSL working tree, without extra copies of models or training logs on drive C.
"""
tests="""
Final results were 727 passes/4 warnings for NodeSem, 2653 passes/9 warnings for DFG v2, 223 passes/29 warnings for original DDG+graph_utils and 6 offline passes. Totals were 3609 passes, 0 failures or skips and 42 pre-existing DGL distutils / NetworkX gpickle deprecation warnings.

After bijective renaming and fact re-extraction for 52 Oracle cases, STATIC matched bitwise and masked CTX matched character for character. A separate reverse-lexicographic renaming example also matched. Perturbing labels, vulnerability metadata and DOT prefixes left new features unchanged. Corrupt exact AST anchors were rejected. Lexical scans of 52,418 masked rows found no remaining user identifiers. String and numeric literals were correctly distinguished from identifiers, and valid schema enumerations were preserved.

All 8 CTX, 4 STATIC and 4 previous original-name CODE carrier sets passed acceptance, matching row identities and order, source and code SHA values, vectors and implementation/asset SHA values. All 32 assemblies across 4 tasks × 2 CTX variants × 2 graphs × S3/S4 passed. Original graph nodes, edges and attributes remained unchanged. Tokens were written only to deep copies. The 8H load and runtime_resume_v2 checks matched, with 22,813 frozen historical files byte-identical. The graph integrity path still checks fingerprints containing labels. Labels enter neither features nor statistics.

Development fixes were recorded for double replacement of same-span Yul wrappers and child identifiers, an invalid role fixture in a truncation test and missing valid one/many/zero/param_local/scalar enumerations in the scan vocabulary. Independent review found that the named CTX seal was incorrectly read as a generic manifest.seal. A related tampering test then misused a create-only write, causing 1 failure and 726 passes. Changing only the temporary fixture to allow deliberate overwriting yielded 727 passes with the rejection assertion unchanged. Earlier failures, probes and interrupted logs remain available. No tests were removed or key assertions relaxed.
"""
commands="""
In mando, the environment used PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64 and CUDA_VISIBLE_DEVICES='' for tests/acceptance. The following commands were executed.

    python -B -m scripts.node_sem.p3_prepare --task <task_id> --ctx-out <new_CTX_dir> --static-out <new_STATIC_dir>
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B scripts/node_sem/offline/encode_ctx.py --fields <ctx_fields_or_ctx_fields_masked.jsonl> --out <new_output_dir>
    python -B -m scripts.node_sem.p3_acceptance --encoding-index scripts/node_sem/artifacts/ns_p3/resume_attempt2/encoding_index.json --out <new_acceptance_dir>
    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
    /home/zhao/miniconda3/envs/nodesem/bin/python -s -B -m unittest discover -s scripts/node_sem/offline -p test_ctx_budget.py

Production entry points reject overwriting existing directories. See preparation_runs.json for actual paths for the four tasks, encoding_runs.json for the first successful command and resume_attempt2/runs.json for the remaining 7 items. Tests and acceptance checks have separate run records of commands and results. GPU encoding in nodesem ran serially using the original nonblocking .training.lock, with no concurrent training.
"""
report="""# NS-P3b — CTX and STATIC implementation and acceptance

Implemented and documented by Codex on 2026-11-02. Inputs were node-sem@e77d42d3, PROMPTS r12 and shared §§5.1 and 5.5b. The initial git pull failed because WSL DNS could not resolve github.com. Local r12 was used without any claim of remote synchronization.

## Completed work

CURRENT→accepted_attempt4/original provided facts v1.1 and original-name text_v1, totaling 52,418 rows. One original-name and one locally masked CTX version yielded 104,836 vectors of dimension 256. Four STATIC sets have 243 dimensions each. Provisional S3=CODE256+CTX256+2 presence bits=514 and S4=256+256+243+3=758. Work covered carrier assembly only, with no NS-P4 configuration registration or training.

## Files and logic
"""+implementation+"""
The schema determines the actual STATIC width of 243 dimensions without forcing it to match the approximate figure of 200. A/A1/A2/A3/A4=9/1/8/10/5, B/C/D/D1/D2/D3=14/5/8/12/6/20, E/E1/F/G/H/I/J=11/5/7/12/6/12/16, K/L/M/N=21/12/8/35. The increase comes from explicit inapplicability, accepted unknown enumerations and per-field unknown bits. Standard one-hot coding sets exactly 1 bit, including for inapplicability. For applicable but unknown fields, all value bits are 0 and N is set under the explicit rule in §5.5b, preserving other known fields.

## Approved adjustments
"""+decisions+"""
## Encoding and observed statistics

CodeT5p110m revision d9f3a534af4252f04b10cd9f78e05037542d10f6, asset SHA 2e4c548e3ebeb2f8a1c05cbe0197f8381c9f3249682e14dccb827c1827f55140, model_default pooling, in-model normalization, frozen fp16 CUDA inference, float32 output, batch size 32 and max_length 256. Assets, pooling and precision matched the original CODE, which retained its 128-token limit. There were no new downloads, upgrades or environment changes.

"""+table+"""
All 8 sets matched bitwise over two passes with maximum absolute difference 0 and 0 implicit tokenizer tail truncations. Level 8 occurred once (1 instance) in each of the four masked tasks, always for the task-specific buggy_35 instance. Length decreased from 418 to 261 after seven levels, then to 256 at level 8. Only TO content was shortened in the final step, retaining all tags. Original-name occurrences totaled 0. Cross-task repetition does not constitute 4 independent source events. See fallback_examples and encoded_text.
"""+resources+"""Timing includes loading, length control, two inference passes, output and verification. The peak does not measure device-wide usage or training requirements. Duration of the earlier incomplete attempt is unknown and excluded from the successful total. See artifacts/ns_p3/stats.json for fractions of 1 values per STATIC column, nonempty/unknown rates per CTX field, truncation and deduplication without grouping by label.

## Tests and integrity
"""+tests+"""
## Limitations and stopping point
"""+limits+"""
## Commands and archiving
"""+commands+"""
CURRENT.json links validation/seal, stats and the explicit encoding index (1 reused + 7 new results). Previous attempts remain intact. Source code, field text, manifests, statistics and receipts are committed under existing practice. NPZ files, model weights and the HF cache remain local. Three historical records receive append-only updates with checks of the original prefix SHA values. The doc_check utility enforces UTF-8/CJK. Under the shared context, work stops after the local NS-P3b commit without an automatic push.
"""
write(ROOT/"scripts/node_sem/NS_P3B_REPORT.md",report)
paths=["HANDOVER.md","docs/training_changes_2026-10-07.md","scripts/node_sem/PROGRESS.md","scripts/node_sem/EXPERIMENT_POLICY.md"]
before={p:dict(bytes=(ROOT/p).stat().st_size,sha256=ref(ROOT/p)["sha256"]) for p in paths}
write(B/"document_before.json",json.dumps(before,indent=2)+"\n")
handover="""

### 2026-11-02 NodeSem NS-P3b complete (edited by Codex)

Original-name accepted_attempt4 facts produced 52,418 rows each of original-name and locally masked CTX with 8 sets of 256-dimensional encodings and four 243-dimensional STATIC sets. The user approved a separate encode_ctx to preserve the previous CODE source SHA, read-only AST signature and identifier alignment, and a final length fallback retaining tags. After interruption, approval covered preservation of evidence, reuse of the first success and completion of the remaining 7 items in a new attempt without changing models or parameters. See training_changes §80 and decisions.json.

All 8 sets matched bitwise across both encoding passes with max error=0. Residual identifiers across all masked rows totaled 0. For S3/S4=514/758 dimensions, 32 actual assemblies passed across G0/G3R and both CTX variants. All 3609 tests passed with 42 pre-existing warnings. Verification passed for previous CODE, 8H and 22,813 frozen files. See NS_P3B_REPORT. The artifact CURRENT links the explicit index of reused and new encodings.

The primary view remains original. Anonymized interfaces are preserved for future comparison. Masking serves only as a local CTX control. The checked_call summary was absent from this round's field table and remains unused. There was no HGT training, F1 scoring or NS-P4 work. The user plans to run the final experiments on a server with sufficient GPU memory. The 4 GiB limit applies only to local development. The server was not deployed this round. The commit was local, with no automatic push.
"""
training="""

## 80. 2026-11-02 NodeSem NS-P3b — Full CTX and STATIC implementation (edited by Codex)

### 80.1 Inputs, scope and approved choices

Work used e77d42d3/PROMPTS r12 after review of shared §5.1 and §§4.5/4.6/5.5b. The DNS failure of git pull and use of the local version were recorded. Inputs consisted solely of read-only CURRENT→accepted_attempt4/original facts v1.1, original-name text_v1 and fixed F0/F3 references. Seal, validation, dependency closure and SHA checks preceded generation of new fields and vectors. The original DFG/HGT/tokenizer, graphs, labels, folds and earlier facts/CODE/8H remain unchanged. All new logic resides in scripts/node_sem.
"""+decisions+"""
The user's latest instruction was to preserve anonymized interfaces for later comparison. Existing VIEWS, text/CODE/carrier and anonymization history remain available. Historical 8H anonymized scores cannot serve as the original-name baseline. The primary view remains original, with masking limited to placeholders within each node. No anonymized facts or CODE were generated. Future view selection requires an explicit plan. The general one-hot rule conflicts literally with the all-0 rule for unknown fields. The explicit unknown rule takes precedence here, setting all value bits to 0 plus N while retaining known fields. No new design was introduced.

### 80.2 Files, implementation and actual dimensions
"""+implementation+"""
The schema generates 243 STATIC dimensions, including 35 N bits (5 group-level + 30 field-level). A3/F/H and related fields retain previously accepted unknown enumerations. Additional inapplicable defaults avoid interpreting inapplicability as negation. Original-name and masked views share rendering logic. Semantic fields differ only in names. Files and absolute spans appear only in identity metadata. Features use relative offsets only. Carrier concatenation affects only tokens on deep copies, yielding S3=514 and S4=758 without changes to HGT construction or trainer integration.

### 80.3 Encoding and observed statistics

CodeT5p110m revision d9f3a534af4252f04b10cd9f78e05037542d10f6 used frozen fp16, batch size 32, 256 tokens, 256 dimensions and model_default pooling. Assets, pooling and precision matched the previous M1. The original M1 limit of 128 tokens remained unchanged. There were no downloads, installations or upgrades. Original-name and locally masked views totaled 104836 rows, with 52418 STATIC rows.

"""+table+"""
All 8 sets matched bitwise over two encoding passes, with 0 error and 0 implicit tail truncations. Each of the four masked tasks had 1 buggy_35 task instance still at 261 tokens after seven levels. Level 8 shortened TO to reach 256 tokens while preserving tags. Original-name occurrences totaled 0. See stats.json, encoded_text and fallback_examples for per-field nonempty/unknown rates, fractions of 1 values per dimension, statistics without label grouping and complete truncation histories.
"""+resources+"""Timing includes model loading, text length control, two inference passes, output and verification. It does not measure GPU computation alone. The peak measures neither device-wide usage nor future training requirements. The incomplete earlier attempt has no full duration record and no values were imputed.

### 80.4 Acceptance, failures and recovery
"""+tests+"""
Final acceptance read all 8 CTX/4 STATIC/4 earlier CODE manifests and verified invariants for 32 combinations. Exact fact identities and independent STATIC recomputation matched. Original 8H graph, source and runtime references served only as frozen sources. No historical scores informed feature generation. Offline GPU work retained the original .training.lock and ran serially with mutual exclusion from training. The new recovery index records the first reused result and 7 new results explicitly. This was not a training checkpoint restart.

The logs could not establish why the long-running job stopped. They do not justify claims of OOM, model error or completed training. With user authorization, work resumed only in a new directory. Earlier encoding_status, incomplete started records and truncated test logs remain available. Fixture and acceptance-check fixes left production vectors unchanged, retained all tests and preserved strict unknown, identity and numerical assertions.

### 80.5 Commands, documentation and archiving
"""+commands+"""
The artifact CURRENT links acceptance_v1 verification and seal, statistics and the recovery encoding index. This commit includes source, reviewable fields, manifests, statistics, commands and failed and successful logs. NPZ files, weights and the HF cache remain local under existing rules. Three historical documents received append-only updates. The document_before record preserves previous lengths and SHA values. New reports and appended ranges underwent doc_check --expect-cjk to detect corruption of Chinese text into question marks. Artifacts reside in the WSL project directory without extra copies of models or training logs on drive C.

### 80.6 Outstanding items and stopping point
"""+limits+"""
Work stops after the local NS-P3b commit without pushing automatically or starting the next stage.
"""
progress="""

## 2026-11-02 NS-P3b CTX/STATIC complete (edited by Codex)

Inputs were e77d42d3/PROMPTS r12 after review of shared §5.1. The git pull DNS failure was recorded. This round used only original, generated from accepted_attempt4 and text_v1. The user approved a separate encode_ctx, an exact AST temporary sidecar and level 8 length control retaining all tags. The anonymous interface remains available without new anonymized artifacts. Masking serves as a local CTX name control.

Additions include ctx_alignment/ctx_fields/static_profile/behavior_schema/p3_prepare/p3_acceptance, offline/encode_ctx/ctx_budget and 3 test groups. K/L/M use unknown_fields to zero values and set N per field, preserving known information even when the group is unknown. Actual STATIC has 243 dimensions, including 35 N bits. S3/S4 have 514/758 dimensions.

Row counts for AC contracts/nodes and reentrancy contracts/nodes were 13693/7892/18610/12223. All 8 CTX sets matched bitwise across two encoding passes with 0 error, totaling 104836 vectors. The 4 STATIC sets totaled 52418 rows. Level 8 occurred only in the four masked tasks, 1 time each (261 after seven levels → 256, tags retained). Residual identifiers in masked text totaled 0. STATIC and text matched after renaming in 52 Oracle cases. See stats.json and NS_P3B_REPORT for statistics, deduplication and timings.

The original encoding/regression processes disappeared without evidence of failure or completion. The cause remains unknown. The user approved preserving the evidence, reusing the first success and completing the remaining 7 sets in resume_attempt2. Testing was completed. The encoding_index links all 8 results without overwriting original directories. Independent review corrected the named seal path. Fixes to the scan vocabulary and temporary tampering fixture were recorded, with strict assertions retained.

All 727+2653+223+6=3609 tests passed with 0 failures or skips and 42 pre-existing warnings. Verification covered 8 CTX/4 STATIC/4 previous CODE sets and 32 actual combinations. The effective 8H runtime/load and 22,813 frozen files matched. Original graphs, labels, folds, HGT, tokenizer, previous CODE and facts remain unchanged. CURRENT links the acceptance seal and index. See training_changes §80 for detailed choices, commands and failure records.

The checked_call summary remains unused because this round's table omitted it. Local masking cannot remove original-name CODE shortcuts. No HGT training, F1 scoring, compilation or NS-P4 work occurred. The commit was local without automatic pushing. The user plans to run final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. No server was deployed this round.
"""
policy="""

## 2026-11-02 NS-P3b follow-up instructions from the user (edited by Codex)

Production still uses original. Existing anonymous configuration, text/CODE/carrier interfaces and historical files remain available for future explicitly bound comparisons. This round read no anonymized artifacts and generated no anonymized facts. The full path from anonymized facts to CTX therefore remains unconnected. Masked CTX serves only as a local name control. Future plans will determine its use in training, without an automatic switch of the primary objective.
"""
for p,append in zip(paths,[handover,training,progress,policy]):
 with (ROOT/p).open("a",encoding="utf8") as f:f.write(append)
 assert hashlib.sha256((ROOT/p).read_bytes()[:before[p]["bytes"]]).hexdigest()==before[p]["sha256"]
print("Final report, statistics, and append-only records written")
