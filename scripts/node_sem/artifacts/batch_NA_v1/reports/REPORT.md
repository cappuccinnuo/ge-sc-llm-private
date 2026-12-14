# NS-P5A N-A results

All 240/240 formal fits passed verification on the local RTX 3050 using the original-name view and default TF32 settings.
The final server experiment will be sealed separately under the same preregistration. The two batches will be reported separately without selecting the more favorable result. Any disagreement will be reported.

| Task | Graph / configuration | Best BF1 mean | Sample SD |
|---|---|---:|---:|
| access_control_contract | G0/S0o | 90.1781 | 6.3092 |
| access_control_contract | G0/S1o | 91.1359 | 2.9445 |
| access_control_contract | G0/S2 | 89.7036 | 4.7122 |
| access_control_contract | G0/S4 | 92.2245 | 3.3468 |
| access_control_contract | G3R/S0o | 91.8961 | 6.2196 |
| access_control_contract | G3R/S1o | 92.8750 | 2.3710 |
| access_control_contract | G3R/S2 | 92.9578 | 2.4789 |
| access_control_contract | G3R/S4 | 92.2245 | 3.3468 |
| access_control_node | G0/S0o | 99.3753 | 0.3460 |
| access_control_node | G0/S1o | 99.5401 | 0.2716 |
| access_control_node | G0/S2 | 99.2319 | 1.2344 |
| access_control_node | G0/S4 | 99.6358 | 0.2673 |
| access_control_node | G3R/S0o | 99.4998 | 0.2182 |
| access_control_node | G3R/S1o | 99.5388 | 0.2543 |
| access_control_node | G3R/S2 | 99.5595 | 0.2334 |
| access_control_node | G3R/S4 | 99.5074 | 0.3519 |
| reentrancy_contract | G0/S0o | 95.1016 | 5.2643 |
| reentrancy_contract | G0/S1o | 95.9080 | 1.4393 |
| reentrancy_contract | G0/S2 | 97.8818 | 3.1811 |
| reentrancy_contract | G0/S4 | 97.1921 | 2.9741 |
| reentrancy_contract | G3R/S0o | 94.9188 | 4.2129 |
| reentrancy_contract | G3R/S1o | 97.2414 | 1.5421 |
| reentrancy_contract | G3R/S2 | 97.2348 | 1.5550 |
| reentrancy_contract | G3R/S4 | 96.5977 | 2.3579 |
| reentrancy_node | G0/S0o | 99.4203 | 0.3418 |
| reentrancy_node | G0/S1o | 99.3952 | 0.4974 |
| reentrancy_node | G0/S2 | 99.7162 | 0.2609 |
| reentrancy_node | G0/S4 | 99.7435 | 0.2145 |
| reentrancy_node | G3R/S0o | 99.6247 | 0.2818 |
| reentrancy_node | G3R/S1o | 99.7894 | 0.2299 |
| reentrancy_node | G3R/S2 | 99.8265 | 0.1151 |
| reentrancy_node | G3R/S4 | 99.7721 | 0.1885 |

S* selected on inner_val alone for reference was S2.

The primary endpoint is S4−S0o for reentrancy nodes under G3R. The best checkpoint minimizes inner_val loss. The outer_test split is scored only after fitting.
Results are presented separately for best and last, fold means and pooled OOF estimates, and supplementary analyses using the original labels. Wilson intervals apply only to precision and recall.
See report.json, paired.csv, nonSolidifi_nodes.csv, errors.csv and the attention verification index.
