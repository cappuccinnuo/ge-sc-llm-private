# Dataset B2 extension

This branch retains Dataset A and original Dataset B byte-for-byte. B2 is a separate dataset identifier, graph root, split root and run namespace. It uses the existing MANDO-HGT and SemGraph graph layers; no neural model change. The prior LLMAV graph pool is pinned to the original audit commit. Only its 1,661 conservative supervision candidates may be selected; 243 graph-pass records are not silently treated as training examples. Original LLMAV labels and source hashes remain immutable. Author-labelled clean is not a formal proof of safety.

The composer recovers the initial 17 DAppSCAN category exclusions (15 origins) through the existing compiler/import-repair module with Slither 0.8.0, independently checks merged CFG/CG and V1-V3, and compares original and compiled views to the existing sources. The 57 original B failures remain excluded under the unchanged environment. Do not adopt Slither upgrades without the prior compatibility protocol.

Within each category, preserve the original buildable positives; draw a same-family negative for each positive (SolidiFI/Wild, DAppSCAN/category-negative, LLMAV/author-clean). Prefer already selected negatives; fill deficits using verified existing sources and the pinned LLMAV pool. Surplus or duplicate legacy negatives are recorded as excluded for B2 only. Keep legacy exact duplicate positives grouped for comparability. New samples are not inserted as negatives merely because a category is unlabelled. LLMAV positives with missing exact statement projection are contract-only for that category. Group exact/near clones and DAppSCAN projects; B2 training requires grouped splits.

`dataset_b2.json` and `dataset_b2_compiled.json` retain the original composition/overlay schema, with B2-specific admission and group fields. The old overlay files are referenced, not copied. The workflow publishes the B2 manifests only after all 14 category/level graph sets and the V0–V3/P graphs are verified, including the 20 recorded group splits per task. Keep the original B experiment results separate.

After the workflow succeeds and the generated manifests are committed, use the existing faithful build environment on the RTX 5080 host (Python 3.8, Slither 0.8.0) and the existing training image:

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

Training is intentionally separate. Select `--dataset B2 --labels category --split grouped --work data/mandohgt-b2` and the same pooling, epochs, repeat, and batch settings as the corresponding research experiment. No GPU training or metrics are claimed by this data-build workflow.
