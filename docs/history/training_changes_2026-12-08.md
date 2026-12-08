# Dataset B2R time-manipulation redundancy audit and training-path changes — 2026-12-08 (GPT)

**Modified and documented by: GPT (ChatGPT).** This entry describes the time-only derivative on `dataset-b-v2-time-dedup`. It supplements, rather than replaces, the B2 construction history and the earlier Claude/Codex research records. Commit times below are UTC on 2026-12-08. It documents data and graph verification, not a model-training result.

## 1. Attribution, scope and frozen input

The user explicitly authorized changes to **time_manipulation only**. The other six categories, their positive/negative source selections, original labels, compiled views and split policy must remain unchanged. Preserve Dataset A, original B, the complete B2 composition, all earlier experiments, the original MANDO-HGT upstream generators, and the LLMAV R3/R4/R5 policy. FORGE remains reserved for Dataset C.

- Parent implementation: `dataset-b-v2@d28eba5e83aa98c4c40b2f366a281573cd447728`.
- Parent frozen composition: [run 48022721688](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48022721688), artifact 16151077669. Three input hashes are pinned in `hcg/datasets/dataset_b2r.py`; the derivative must not silently use another parent artifact.
- LLMAV graph registry: audit implementation `ba8db13e171e788b260f3bccd33da456640ce05d`; author source `da079440bf2cf4fd803c864ef29aeea8a3da50c3`.
- Graph stack: faithful Python 3.8 / Slither 0.8.0 / crytic-compile 0.2.0 / NetworkX 2.5.1 and checksum-verified solc releases; current SemGraph implementation is reused.

| UTC | Commit | Change |
|---|---|---|
| 12:00:13 | fa5d9401 | Isolated B2R dataset adapter, typed graph signatures, balanced time-only split implementation |
| 12:03:19 | 2da2c300 | Audit 244 family records, preserve labels, quarantine mixed clusters, compose and verify the derivative |

## 2. Motivation: redundancy within a class, not imbalance across classes

B2 has seven independent binary detection tasks with exact same-family 1:1 positive/negative pairing. Arithmetic has 560 LLMAV positives distributed across 432 near groups (largest group 14); do not downsample it merely because its sample count exceeds other classes. In contrast, the time task has 407 LLMAV positives, of which 240 belong to one highly similar lock-up contract family. Claude's original vetting did not leave exact duplicates untreated: it excluded exact duplicates or conflicting exact labels, but explicitly retained internal near clones in a common split group. This family already exists in the original LLMAV viable manifest and was not created by the B2 composer.

The exhaustive raw/compiled-view audit identified a 244-record near group, including 240 selected time positives, three author-clean records and one previously held R2 record. All 29,646 pairwise comparisons meet the 0.90 token 5-gram Jaccard threshold; similarities range from 0.9522 to 0.9758. This is near-duplicate evidence, not exact source identity or proof of identical vulnerability behavior. Different addresses and literal values yield different source hashes.

The principal source differences concern the duration and beneficiary literal slots (lines 74 and 80). The common lockOver function reads the block timestamp via `now` and compares it with `end_time`. Of the original 240 selected positives, 239 have original time label [97], and one has [91, 97]. Source formatting differences mean the same line number can identify different statements in that function. Never relocate the annotation to make labels align.

## 3. Audit and selection implementation

`hcg/datasets/dataset_b2r.py` reconstructs every exact previously verified compiled view; verifies original/compiled SHA-256, pinned compiler and original labelled-line preservation; normalizes only the two known literal slots to identify source templates; retains complete source differences and literal values. `hcg/datasets/b2_graph_check.py` adds source-aligned typed-node and directed typed-edge signatures with edge multiplicity, stable across numeric node identifiers. It rebuilds native solc 0.4.22, CFG/CG merge, and V0–V3 for all 244 records. These signatures compare graph topology relevant to the current node-type one-hot representation; they do not compare all possible expression features, prove runtime equivalence, or adjudicate correctness of the original vulnerability labels.

Actual audit evidence from [48055731880](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48055731880), composition artifact 16164044668:

| Measurement | Result |
|---|---:|
| Family source records rebuilt | 244/244 |
| Raw / compiled normalized source templates | 9 / 9 |
| Typed topology clusters | 3 |
| Records differing from reference only at the two literal lines (including unchanged reference) | 165 |
| Time-positive selected records in parent | 240 |

All three clusters have the same graph counts (V0: 79 nodes, 70 edges; V1: 79/86; V2: 79/158; V3: 80/199) but are distinguished by the source-aligned topology signatures, not merely by counts.

| Cluster | Records | Parent-eligible positive | Author-clean | Prior hold | Disposition |
|---|---:|---:|---:|---:|---|
| Mixed author-label topology | 239 | 235 | 3 | 1 | Hold the entire cluster for time; do not resolve by majority vote |
| Positive-only cluster | 2 | 2 | 0 | 0 | Retain verified distinct templates |
| Positive-only cluster | 3 | 3 | 0 | 0 | Retain verified distinct templates |

The strict selection quarantines 238 mixed-cluster records and retains the pre-existing R2 hold. Five positives are retained from the other two clusters. The complete 244-record evidence, cluster membership, representative sensitivity candidates, original labels and exclusions are preserved in `dataset_b2r_family_audit.json`; a held positive is not declared clean or falsely labelled. If the mixed cluster is independently semantically adjudicated in future, consider a separate representative sensitivity analysis, not automatic reinstatement. This is a conservative screening decision, not a claim that 235 author annotations are wrong.

All 167 time-positive LLMAV records outside the targeted family remain selected. The new time-positive count from LLMAV is 407 - 235 = 172. Resample only the LLMAV time negatives from the parent's verified pool, excluding the audited family and preferring distinct near groups, to preserve 172/172. Do not touch the three author-clean family records used by the arithmetic task: their arithmetic labels are outside this audit. No other category row or selected compiled record changes.

## 4. Actual composition

| Time source | B2 positive / negative | B2R positive / negative |
|---|---:|---:|
| SolidiFI / SmartBugs Wild-clean | 50/50 | 50/50 |
| DAppSCAN / category negatives | 30/30 | 30/30 |
| LLMAV / author-labelled clean | 407/407 | 172/172 |
| Total | 487/487 | 252/252 |

Of the 172 LLMAV positives, 152 are SmartBugs Results and 20 ZEUS; of the 172 negatives, 130 are SmartBugs Results and 42 ZEUS. The positive records have 379 original time-label entries; 170 line-eligible positives have 373 entries. Author-labelled clean means the original reviewed pool, not a proof of absence of vulnerabilities.

| Category | Contract positives | Contract negatives | Line-task positive files |
|---|---:|---:|---:|
| access_control | 152 | 152 | 149 |
| arithmetic | 732 | 732 | 730 |
| denial_of_service | 254 | 254 | 251 |
| front_running | 121 | 121 | 120 |
| reentrancy | 189 | 189 | 186 |
| time_manipulation | 252 | 252 | 250 |
| unchecked_low_level_calls | 209 | 209 | 205 |
| Total | 1,909 | 1,909 | 1,891 |

B2R has 2,563 selected unique source origins, 1,673 positive in at least one selected category, 890 negative-only in the selected task assignments, and 3,818 contract-task rows. It removes 235 positive and 235 negative *time category rows*; do not subtract all 470 from the global unique-origin count because records may still occur in another category. The other six category manifests are identical to the parent as JSON objects, and selected compiled records are byte/hash-checked against the parent. No original source, label or B2 manifest is overwritten.

## 5. Training path and split change

| File | Modification |
|---|---|
| hcg/datasets/dataset_b2r.py | Dedicated time-only composition, audit, release checks and report; inherits B2 data schema. |
| hcg/datasets/b2_graph_check.py | Source-aligned typed topology and label-node signatures for structural comparisons. |
| hcg/datasets/dataset_b2.py | Parameterize existing validation for B2R; keep the shared graph gate. |
| mandohgt/config.py, dataset_b.py, graphs.py, __main__.py, training.py | Separate B2R manifest/overlay, CLI dataset identifier, graph/work/split/run namespace; require grouped training. |
| mandohgt/splits.py | Use balanced_time only for B2R time; for the other six categories keep the B2 grouping algorithm and B2 RNG seed. |
| mandohgt/b2r_splits.py | Deterministic, source/target-stratified grouped time splits; choose test groups using a seeded greedy objective, without model results. |
| tests/hcg/test_dataset_b2r.py | Test the targeted selection, source/target preservation and grouped split rules. |
| .github/workflows/dataset-b2r-time.yml | Audit, actual both-level time rebuild and split verification; publish only the validated derivative. |

For contract-level time training, the split objective targets 30% of each source-family/target stratum; for line-level, 30% per source family. Keep each original clone/project group intact and require every group to occur in both training and test at least once across the 20 repeats. The implementation enforces test fraction 28–32%, per-stratum tolerances, group isolation, and deterministic recorded splits; the target is not an assertion of exact equality on arbitrary future corpora. Variants must share the same split. Do not change the other six tasks' samples or seed policy. The dataset adapter does not modify HGT layers, One-hot feature dimensions, graph algorithms used for training, loss, optimizer, learning rates, pooling, epochs, GPU scheduling or prior results. B2 and B2R time scores will describe different cohorts and protocols; they must not be treated as a paired model-variant comparison.

## 6. Execution status, outputs and reproduction

The audit job of run 48055731880 passed and produced artifact 16164044668. At this documentation snapshot, its second job is rebuilding both time levels, V0–V3/P, original label projection and 20 balanced grouped repeats; the release job has not yet been observed to finish. The B2 parent run 48022721688 has six successful category jobs, with arithmetic still running at this snapshot. A successful time-only derivative check does not by itself verify the other six categories. The complete parent validation remains required for those unchanged categories.

The validated release is intended to commit `dataset_b2r.json`, `dataset_b2r_compiled.json`, `dataset_b2r_compiled/`, `dataset_b2r_family_audit.json`, `dataset_b2r_report.json`, `DATASET_B2R_REPORT.md`, `dataset_b2r_time_verification.json`, and the two recorded time split manifests. Inspect the actual published files and Actions result before running:

```bash
git fetch origin dataset-b-v2-time-dedup
git switch dataset-b-v2-time-dedup
git pull --ff-only
python -m mandohgt fetch --dataset B2R --work data/mandohgt-b2r
python -m mandohgt build --dataset B2R --labels category --work data/mandohgt-b2r
python -m mandohgt verify --dataset B2R --labels category --work data/mandohgt-b2r
python -m semgraph build --dataset B2R --labels category --variants V0 V1 V2 V3 P --work data/mandohgt-b2r
python -m semgraph audit --dataset B2R --labels category --work data/mandohgt-b2r
```

After the graph and release gates pass, use the existing faithful host build stack and validated RTX 5080 training environment. Select `--dataset B2R --labels category --split grouped --work data/mandohgt-b2r`. Verify local/cloud graph and split digests, run small paired training smoke checks, and profile memory/batch/worker configurations before the full matrix. Preserve original B2 as the full-data reference, with B2R a strict time-only derivative; do not infer model accuracy, improved generalization or reduced training time from the data audit alone. No new GPU training was performed.

**End of GPT entry — 2026-12-08.**
