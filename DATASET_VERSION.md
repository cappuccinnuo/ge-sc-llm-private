# English dataset edition (en-v1)

Modified by Codex on 2026-12-13. This is a derivative edition of the data in the parent of the commit that introduced this file. [The version manifest](dataset_translation_en_v1.json) records the SHA-256 digests of the source and English bytes for each changed data file. For a Solidity file, line numbers are one-based. A null token name indicates a comment-only change.

## Interpretation

The translation covers 22 Solidity paths on this branch. Source line numbers, labels and sample identifiers are unchanged. UTF-8 offsets, file hashes and compiler metadata can change. The original authors’ comments remain descriptive statements, including where they disagree with the code. The English wording does not establish their correctness.

For Dataset A, the preprocessed source and the mapping to original line numbers were compared before and after translation. They matched for every edited source.

Dataset B uses an English alias for the SlowMist Booster Protocol audit directory. The path adapter resolves this alias to the exact name in the pinned external checkout. Upstream source hashes remain bound to the upstream bytes.

The archived split or experiment records use English display paths. Input hashes in these records identify the historical runs. For exact replay, use the parent revision.

## Reproduction

Existing results, weight files, graph caches, historical checksums and audit logs pertain to their recorded inputs. Use a fresh working directory and rebuild derived inputs for en-v1. Do not resume a source-edition run with this edition. No model training or new performance evaluation was performed for the translation.
