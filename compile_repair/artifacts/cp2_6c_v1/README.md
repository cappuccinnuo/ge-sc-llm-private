# cp2_6c_v1 run archive

Modified by Codex.

Exact replay of 6c stopped after 87 of 239 cases. Of these, 86 matched and one differed. The remaining 152 cases were not run.

The file `store.tar.gz` preserves all 93 original output files, including the original `seal.json`. The SHA256 digest of each member matched on readback. The unpacked files remain unchanged on the local machine. The tar archive and this README form the distribution package and fall outside the original run seal. See `../cp2_development_v1/cp2_6c_v1_archive_audit.json` for the complete inventory and `../../CP2_REPORT.md` for the report.

| Object | SHA256 |
|---|---|
| Archive | `a4a90b5c76aab316a734bce3de682fc7b501c45086c789f78cb4be002673dea1` |
| Original seal | `28fbe6fe70787536f0becba9976c6f273101d237ee456324bf246020ba906132` |

CP2 did not pass overall acceptance. The discrepancy is preserved in `cp2_6c_v1`. Consult `replay_discrepancy_analysis.json` for the limits of the causal analysis. Do not rerun automatically or overwrite earlier outputs. Use `tar -tzf` to list the contents or `tar -xOzf` to inspect a member. Neither operation requires compilation or installation.
