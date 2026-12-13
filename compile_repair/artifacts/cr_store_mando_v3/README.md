# cr_store_mando_v3 (new CP2.1 batch)

Modified by Codex.

The full production run in ascending compiler order yielded 843 successes and three previously documented failures. All 843 `graph.json` files were byte-identical between v3 and v4. Corrections were confined to the 86 edges identified in the review.

The run started on 14 November 2026 at commit `1ed79a6708f505ecb9aa80b157a43f9e07608c9f` under PROMPTS r2.9 §4.4b and the D20 authorization. See CP2.1 in `../../CP2_REPORT.md` and `../cp2_1_v1/README.md`.

The archive `store.tar.gz` contains 4229 original members, including `seal.json`. Every member matched on readback. The SHA256 digest of the archive is `29a4ccba5612d2a6a1df896647a66d4babd7f6e175b424ece695f152eddba513`. The plan, trust records, invocations and seal in the archive identify the compilers, paths, commands, source files and implementation. The unpacked originals remain available locally. Earlier CP0–CP2 batches are unchanged.

CP2.1 stopped because of the D20 failure. Do not overwrite this directory or repeat the run in place. Further verification requires a separately defined scope and a new batch. This archive records observations only. It does not establish that all acceptance criteria were met.
