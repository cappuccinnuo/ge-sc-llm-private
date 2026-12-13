# cr_store_mando_v2 run archive

Modified by Codex.

The full production run processed 846 inputs. It produced 843 graphs and left three expected Slither failures unresolved. The graphs from the two runs were byte-for-byte identical.

The file `store.tar.gz` preserves all 4229 original output files, including the original `seal.json`. The SHA256 digest of each member matched on readback. The unpacked files remain unchanged on the local machine. The tar archive and this README form the distribution package and fall outside the original run seal. See `../cp2_development_v1/cr_store_mando_v2_archive_audit.json` for the complete inventory and `../../CP2_REPORT.md` for the report.

| Object | SHA256 |
|---|---|
| Archive | `d6935d46d2a7199737cb81608893bde6061772f9fc62f6b79e0659ed1bb0332f` |
| Original seal | `e02d966a80c871f7367d1480631c9bebccca737e8c6562b935a15d419a158668` |

CP2 did not pass overall acceptance. The discrepancy is preserved in `cp2_6c_v1`. Consult `replay_discrepancy_analysis.json` for the limits of the causal analysis. Do not rerun automatically or overwrite earlier outputs. Use `tar -tzf` to list the contents or `tar -xOzf` to inspect a member. Neither operation requires compilation or installation.
