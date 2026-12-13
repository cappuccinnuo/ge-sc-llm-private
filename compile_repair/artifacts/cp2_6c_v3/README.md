# CP2.2 archive of the resumed 6c run

14 November 2026. Modified by Codex.

The procedure follows PROMPTS r2.10 §4.4c. The authorization is in `../cp2_2_v1/authorization.json`. The archive `store.tar.gz` preserves 57 members, including the seal, under SHA256 `b432b70257e061a5b57bc19a80f8754fdd1d03e27f2bcee3e64b64084d2a724b`. See `../cp2_2_v1/cp2_6c_v3_archive_audit.json` for the member-by-member checks. The unpacked files were retained and earlier batches were left intact.

The file `plan.json` binds this run to the preceding plan and seal. The 239 decisions in `comparison.jsonl` carry `evidence_batch` and `reused` indicators. Cases 1–226 retain the previous decisions. Case 227 reuses the previous main run and ten repeats, with one additional extraction in a fresh process under `d20a/0227`. The 12 remaining cases shared a new process for the main run under `continuation`. Case 239 then underwent ten consecutive extractions in a separate new process. The archive retains extractions, commands, compiler hashes, per-run counts, receipts and subordinate seals. The original extractions for the first 227 cases remain in `cp2_6c_v2/store.tar.gz`. No EdgeSem report was copied.

All 239 cases passed. Of these, 234 matched exactly, four satisfied D20 and one satisfied D20a. This round added 23 extractions. The independent recalculation in `../cp2_2_v1/captured_replay_audit.json` lists every count and source line for the 12 variable L1 DEF keys. The results establish neither global determinism of the earlier toolchain nor the internal cause of the variation. Review the existing artifacts without rerunning in place or adding samples.
