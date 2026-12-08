# Dataset B2 construction and training-path changes — 2026-12-08 (GPT)

**Modified and documented by: GPT (ChatGPT).** This is the branch-specific continuation of Claude's MANDO-HGT/SemGraph training-change log dated 2026-12-02. It describes the implementation, executed data-construction results, and verification status; it is not a new training experiment. Commit timestamps are UTC on 2026-12-08.

## 1. Attribution and scope

- Research base: `semgraph@07e1de7648c400fe85bcdd4a79f1d582b9ae661b`.
- Original Dataset B composition and compilation overlays retain their existing identities and contents. The original B had 1,190 unique source origins before compile/graph filtering, of which 1,133 were usable and 57 remained excluded under the faithful stack.
- The LLMAV input is the versioned candidate registry at `audit/llmav-mandohgt-recheck@ba8db13e171e788b260f3bccd33da456640ce05d`, not the unfiltered LLMAV source or an assumed admission of all recovered files.
- Keep Dataset A, original B, Claude's original `dataset-b-llmav` and `dataset-b-compile` branches, SemGraph algorithm, MANDO-HGT upstream code and historical experiment results unchanged. FORGE remains reserved for independent Dataset C.

| UTC | Commit | Change |
|---|---|---|
| 08:28:31 | 8a7c23f5 | Separate B2 adapter, dataset/run namespaces, grouped splits and pinned LLMAV source |
| 08:32:26 | cbb31159 | Composition, initial DAppSCAN recovery, same-family 1:1 pairing, tests and complete graph release workflow |
| 08:46:00 | d28eba5e | Add read-only Actions authentication to the existing DAppSCAN dependency-resolution step |

## 2. Data admission and reconstruction

`hcg/datasets/dataset_b2.py` composes B2 from the original manifests and compiled overlays, using the existing compiler/import repair and MANDO-HGT generators. `hcg/datasets/b2_graph_check.py` reuses the verified single-file native/CFG/CG/SemGraph gate. The new workflow does not require old MANDO-LLM Tree-sitter/DFG/EdgeSem stages. The LLMAV source pin is declared in `hcg/sources/repos.py` (author revision `da079440bf2cf4fd803c864ef29aeea8a3da50c3`). `hcg/datasets/dedup.py` and `llmav_semgraph_candidate_pool.json` are imported from the pinned audit branch.

1. Preserve all usable original B positives. Keep the 57 original failures excluded; no Slither upgrade is introduced.
2. Revisit all 17 DAppSCAN category exclusions from the initial legacy-framework composition (15 distinct source files), which are not the same cohort as the 57 later compile/graph exclusions. Use the original labels and source hashes, existing import/compiler repair, merged CFG/CG, V1–V3, and coverage gates. Reject unsafe label-line changes, unresolved compiler/import semantics and overlap with existing data. The actual composition recovered 12 files (14 category rows).
3. Use only the 1,661 conservative supervised LLMAV candidates (1,088 target-labelled positive and 573 author-labelled clean) from the graph registry. All 1,904 original/recovered candidates had V0–V3 evidence, 1,901 were retained in the unique graph pool, but 243 of the 1,904 are outside conservative supervision. Do not equate a graph pass with a training label. The R2 disputes and unverified historical syntax changes remain on hold. Do not add a new negative merely because one category is unlabelled. Author-labelled clean is not formal proof of global safety.
4. Recreate and hash-check exact compiled views; keep original source and labels intact. Group original/compiled canonical-code duplicates and token 5-gram Jaccard >= 0.90 near-clones, including legacy B/project connections and the pinned LLMAV overlap groups. The LLMAV audit's original A/B overlap policy is retained; A and B themselves share sources and are not independent cross-dataset generalization benchmarks.
5. Select positives and deterministic negatives independently for each category, following Claude's source-family pairing: SolidiFI with SmartBugs Wild-clean; DAppSCAN with verified category negatives from DAppSCAN; LLMAV with its author-labelled clean pool. Prefer original negatives, fill shortages from the corresponding eligible pool, record surplus/duplicate negatives, and require exactly 1:1 within each family. Do not replace existing DAppSCAN category negatives with an invented global-clean definition. Exact legacy positive copies are retained for comparability, bound to the same group.
6. Keep original category labels in the compiled manifest. A newly added positive whose original labels lack exact executable-statement projection is marked contract-only (`line_eligible=false`), not relabelled or counted as normal. Original B line-label policy is preserved.

Outputs preserve the B composition/overlay schema: `dataset_b2.json`, `dataset_b2_compiled.json`, `dataset_b2_compiled/`, `dataset_b2_report.json`, `DATASET_B2_REPORT.md`, and final `dataset_b2_verification.json` after successful release. The old overlays are referenced by relative path, not copied over or altered. Source origin, hashes, original labels, compiler, patch history, source/cohort, line eligibility and `split_group` remain traceable.

## 3. Executed composition (not a prospective estimate)

The composition job of [run 48022721688](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48022721688), artifact 16151077669, passed. Its manifest reports:

| Source | Independent selected origins |
|---|---:|
| SolidiFI | 350 |
| DAppSCAN (positive and category-negative roles combined) | 470 |
| SmartBugs Wild-clean | 325 |
| LLMAV target-labelled buggy | 1,088 |
| LLMAV author-labelled clean | 570 |
| Total | 2,803 |

This includes 1,133 original B origins, 12 restored DAppSCAN origins, and 1,658 selected LLMAV origins. Three unused LLMAV clean candidates are surplus, not graph failures. 1,908 origins are positive for at least one target category and 895 are negative-only in the selected task assignments; the latter is not a claim of global security. There are 2,096 split groups and the largest group has 243 selected origins across tasks.

| Category | SolidiFI / Wild +/- | DAppSCAN +/- | LLMAV +/- | Total positive | Total negative | Line-eligible positive |
|---|---:|---:|---:|---:|---:|---:|
| access_control | 50/50 | 60/60 | 42/42 | 152 | 152 | 149 |
| arithmetic | 50/50 | 122/122 | 560/560 | 732 | 732 | 730 |
| denial_of_service | 50/50 | 95/95 | 109/109 | 254 | 254 | 251 |
| front_running | 50/50 | 70/70 | 1/1 | 121 | 121 | 120 |
| reentrancy | 50/50 | 101/101 | 38/38 | 189 | 189 | 186 |
| time_manipulation | 50/50 | 30/30 | 407/407 | 487 | 487 | 485 |
| unchecked_low_level_calls | 50/50 | 67/67 | 92/92 | 209 | 209 | 205 |
| Total | 350/350 | 545/545 | 1,249/1,249 | 2,144 | 2,144 | 2,126 |

There are 4,288 contract-task rows and 2,126 line-task contract rows. These counts are across categories, not distinct source origins. Eighteen positive category rows are contract-only under the line projection gate. The time-family redundancy issue is handled only in the separately recorded B2R derivative, not by deleting samples from B2. Arithmetic and the other categories are not downsampled.

## 4. Training-path changes (exactly what changed)

| File | Change |
|---|---|
| mandohgt/config.py | Register B2 dataset and compute category set names/clean counts from the corresponding manifest. |
| mandohgt/dataset_b.py | Load B2 manifests and compiled directory, fetch the pinned LLMAV source, assemble category-specific contract and line subsets; expose original category vulnerability entries and edited-line checks. |
| mandohgt/graphs.py | Use a distinct B2 graph root, B2 source assembler/label metadata and manifest verification. Contract positives are derived from all positive rows, not just the line-eligible set. |
| mandohgt/splits.py | Add the LLMAV source stratum and B2 clone/project/hash group keys; require grouped splits for B2; seeded 70/30 repeated partitions and shared recorded splits across graph variants. |
| mandohgt/training.py | Include B2 in run identity and paired training validation; reject non-grouped B2 runs. |
| mandohgt/__main__.py | Make the B2 dataset available through the existing CLI, fetch/build/verify path and category labels. |
| tests/hcg/test_dataset_b2.py | Verify narrow patch reproduction, original labelled-line protection, duplicate grouping, deterministic pairing and DAppSCAN path conversion. |

The split implementation keeps groups intact but does not guarantee an exactly stratified test set when a large group dominates. B2R improves the time task alone. A cross-category shared fold is not required by the separate binary training protocol; comparisons of variants within a task must use exactly the same recorded split. No new model architecture, feature dimension, optimizer, epochs, loss, learning rate, pooling or GPU scheduling policy is introduced here. The previous 5080 measurements are not assumed to transfer to the larger B2 corpus.

## 5. Cloud verification and errors

- [48020563361](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48020563361): environment and unit tests passed; compose failed because Claude's DAppSCAN dependency resolver invokes GitHub CLI without GH_TOKEN in Actions. This is an orchestration failure, not a source/graph failure. Commit d28eba5e supplies the read-only Actions token to that step only.
- [48022721688](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48022721688): composition passed, artifact 16151077669. At this documentation snapshot, six category validation jobs (access control, denial of service, front running, reentrancy, time manipulation, unchecked low-level calls) report success; arithmetic remains in progress. The publication gate has not yet been observed to finish.
- The workflow `.github/workflows/dataset-b-v2.yml` runs actual seven-category, two-level CFG/CG and V0–V3/P graph builds, graph-fact coverage, original label projection, 20 grouped repeats per task, no split-group leakage and source/hash checks. Publication is conditional on all jobs and manifest-hash reconciliation. Its branch-head check prevents publishing against a different implementation revision.
- The build stack is Python 3.8, Slither 0.8.0, crytic-compile 0.2.0, NetworkX 2.5.1, with checksum-verified solc binaries. This is a CPU graph-build test, not the RTX 5080 training stack or a model performance test.

## 6. Reproduction and training handoff

After the release gate succeeds and the generated manifests appear on the branch:

```bash
git fetch origin dataset-b-v2
git switch dataset-b-v2
git pull --ff-only
python -m mandohgt fetch --dataset B2 --work data/mandohgt-b2
python -m mandohgt build --dataset B2 --labels category --work data/mandohgt-b2
python -m mandohgt verify --dataset B2 --labels category --work data/mandohgt-b2
python -m semgraph build --dataset B2 --labels category --variants V0 V1 V2 V3 P --work data/mandohgt-b2
python -m semgraph audit --dataset B2 --labels category --work data/mandohgt-b2
```

Use the existing faithful graph environment for building and the previously validated RTX 5080 training environment for training. Before full training, compare cloud/local graph manifests, validate a small paired fit at both levels, profile the largest B2 arithmetic set for batch size and worker count, and confirm the recorded data and split digests. For training choose `--dataset B2 --labels category --split grouped --work data/mandohgt-b2`, with the approved pooling/epochs/repeats/learning rates for the corresponding experiment. Never reuse a Dataset A/B run or old split cache for B2. Keep all compared variants paired; do not assume that previous GPU worker settings fit this larger corpus. No new training has been performed and no model metrics are claimed.

**End of GPT entry — 2026-12-08.**
