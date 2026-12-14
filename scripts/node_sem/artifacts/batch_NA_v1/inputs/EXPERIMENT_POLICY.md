# Current NodeSem experimental protocol (user instructions take precedence)

Effective 2026-11-02. Modified by Codex. This file records subsequent user instructions from the NS-P3a session. They supersede the anonymized primary view still described in PROMPTS.md r9. Historical experiments remain unchanged.

- Current and subsequent new experiments use original source spelling (original). No new anonymization experiments or experiments based on anonymized features are planned.
- At this stage facts.extract accepts only original and explicitly rejects requests for anonymized views. Original names come from fixed source files and sealed L1/L2/L3 evidence, without reconstruction from earlier anonymized files.
- Historical 8H references locate fixed graphs, original source files and evidence and verify the provenance of the protocol. Reusing these references does not reuse anonymized text, features or model scores.
- Historical anonymized files from 8H and NS-P2 remain read-only, without deletion or relabeling. Future formal plans must explicitly bind original text, features and configurations and establish a comparable original-name S0 baseline. Anonymized 8H scores cannot directly serve as the paired baseline for original-name experiments.
- This stage leaves labels, graph structure, folds, HGT, tokenizer and training computations unchanged. Any future changes require explicit specification. NS-P3a did not alter the defaults of earlier training entry points.
- NS-P3a covers only StatementFacts generation and verification. M2/CTX, M3a/STATIC, fusion, teacher/student models and new training are outside its scope.
- The user plans to run final experiments on a server with sufficient GPU memory. The RTX 3050 limit of 4 GiB applies to local development. The server has yet to be deployed and tested. This stage ran entirely on CPU.

If later prompts conflict with these instructions on anonymized views, name checks or S0 reuse, follow this file and the user’s instructions. Document specific integration changes instead of silently retaining anonymized defaults.


## 2026-11-02 NS-P3b follow-up instructions (modified by Codex)

Production still uses original. Existing anonymous configurations, text/CODE/carrier interfaces and historical files remain available for future explicitly specified comparisons. This stage neither read anonymized artifacts nor generated anonymized facts. End-to-end integration from anonymized facts to CTX therefore remains unverified. Masked CTX provides only a local naming control. A later plan will determine its use in training without automatically changing the primary objective.
