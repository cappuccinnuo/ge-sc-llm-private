# English dataset edition (en-v1)

Modified by Codex on 2026-12-13. This is a derivative edition of the data in the parent of the commit that introduced this file. [The version manifest](dataset_translation_en_v1.json) records the SHA-256 digests of the source and English bytes for each changed data file. For a Solidity file, line numbers are one-based. A null token name indicates a comment-only change.

## Interpretation

The translation covers 27 Solidity paths on this branch. Source line numbers, labels and sample identifiers are unchanged. UTF-8 offsets, file hashes and compiler metadata can change. The original authors’ comments remain descriptive statements, including where they disagree with the code. The English wording does not establish their correctness.

For Dataset A, the preprocessed source and the mapping to original line numbers were compared before and after translation. They matched for every edited source.

Dataset B uses an English alias for the SlowMist Booster Protocol audit directory. The path adapter resolves this alias to the exact name in the pinned external checkout. Upstream source hashes remain bound to the upstream bytes.

Five B2R overlay files have new content hashes. The original filename prefixes identify the source samples. Use the SHA-256 fields in the overlay to verify the English files. The name literal on line 209 in the file beginning with `d8c6c38d80f3_` now reads `CaiCai Token`, following the contract identifier and symbol. This changes an observable value. The other four B2R edits affect comments only.

The B2R composition and overlay passed the manifest checks. With seed 42, all 2,563 origins were assigned to their original folds after resolving the alias. The five held-out sets contain 513, 513, 513, 512 and 512 origins. All 70 training and validation file pairs across seven categories and two levels matched the source edition.

The strict projection reference binds the original acceptance criteria to the English fold manifest. Projection digests use the upstream origin identifiers. The per-category reference measurements are unchanged and must still be checked against fresh graphs. This binding is not a new parser run.

The archived split or experiment records use English display paths. Input hashes in these records identify the historical runs. For exact replay, use the parent revision.

## Reproduction

Existing results, weight files, graph caches, historical checksums and audit logs pertain to their recorded inputs. Use a fresh working directory and rebuild derived inputs for en-v1. Do not resume a source-edition run with this edition. No model training or new performance evaluation was performed for the translation.
