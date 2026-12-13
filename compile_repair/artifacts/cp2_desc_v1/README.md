# CP2.2 production archive with descending compiler order

14 November 2026. Modified by Codex.

Section 3 of PROMPTS r2.10 §4.4c prescribes the same repair CLI, the production profile (Slither 0.11.6 and crytic-compile 0.4.2), 92 supported compiler versions and `--regression mando --order descending`. The 846 inputs yielded 843 successes and three known `slither_side_failure` outcomes (`reentrancy_bonus`, `reentrancy_cross_function` and `reentrancy_insecure`). No graph was written for a failed input.

Compared with `cr_store_mando_v3`, 229 cases used the same compiler version and 614 used different versions. Both `key5` and the normalized ordered IR agreed for all 843 successful cases. Source lengths agreed in 815 cases and differed in 28. Length is diagnostic only. Full argument vectors, individual acceptance results and version pairs appear under `../cp2_2_v1/descending_*`. The descending run serves only as a validation check. The ascending archive remains primary and D5 is unchanged.

The archive `store.tar.gz` contains 4,229 members, including the seal. Its SHA256 digest is `02ccc74dce4a9acde715d0d8a133d87d87345cbb9fcbba7951a3bc82d4ceb2c1`. Each member passed verification on readback as documented in `../cp2_2_v1/cp2_desc_v1_archive_audit.json`. The unpacked files remain available. No CP0–CP2.1 production run was repeated. Independent review precedes CP3.
