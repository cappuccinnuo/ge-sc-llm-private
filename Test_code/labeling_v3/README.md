# labeling_v3. General graph node annotation tool (test implementation)

Created on 10 October 2026. All work was confined to `Test_code/`. Production code and existing data were unchanged.

## Four steps shared by all seven vulnerability categories

1. **Collect original source lines.** For SolidiFI, take `range(loc, loc+length)` from each BugLog row. For SmartBugs, read the file’s `lines` field in `vulnerabilities.json`.
2. **Convert coordinates.** The Tree-sitter graph pipeline removes blank lines and comments before graph construction. Nodes therefore use line numbers in the preprocessed source.
3. **Extract node endpoints.** For ordinary nodes, take the first and last line numbers from the end of the label. For `end_if` and `end_loop`, take the single zero-based starting line from the label prefix.
4. **Intersect the sets.** If an endpoint belongs to the annotated set, label the node as vulnerable and attach the full record.

## Two modes

| Mode | Behavior | Purpose |
|---|---|---|
| `clean` | Apply only the four rules above and filter SmartBugs records by vulnerability category. | Source-based labeling for subsequent research |
| `author` | Also reproduce two general behaviors observed in the published data and use the authors’ line lists for files in `author_overrides.json`. | Node-by-node alignment with the published graphs |

The `author` mode admits SmartBugs records without filtering by category. It also excludes a line from coordinate conversion if the line contains both code and a `/* */` comment.

## Role of author_overrides.json

Across seven categories and 423 vulnerable contracts, the rules alone cannot reproduce the reference annotations for 17 files.

- **SolidiFI (13 files named `buggy_12.sol`, `buggy_18.sol` or `buggy_26.sol`).** Overlapping BugLog entries record the same line twice. The reference coordinate conversion fails near the overlap. Subsequent annotated lines are lost and replaced by out-of-range coordinates.
- **SmartBugs (4 files).** The authors’ line numbers differ from the public annotations.

The script `fit_author_overrides.py` extracts the unmodified records for these 17 files from the authors’ graphs into `author_overrides.json`. All remaining 406 files use only the rules and public data.

## Validation

The script `validate_against_author.py` compares labels node by node on the authors’ seven fused graphs. Differences count nodes with discordant binary labels.

| Vulnerability category | Reference positives | Clean positives (differences) | Author mode, rules only, differences | Author mode with overrides, differences |
|---|---|---|---|---|
| access_control | 2,977 | 3,114 (137) | 137 | 0 |
| arithmetic | 5,395 | 5,722 (327) | 327 | 0 |
| denial_of_service | 4,106 | 4,106 (0) | 0 | 0 |
| front_running | 10,400 | 10,889 (491) | 491 | 0 |
| reentrancy | 6,570 | 6,784 (216) | 217 | 0 |
| time_manipulation | 5,800 | 6,020 (220) | 219 | 0 |
| unchecked_low_level_calls | 2,352 | 2,435 (91) | 90 | 0 |

The script `label_local_graph.py` applies the same rules to locally constructed reentrancy and access-control graphs. After alignment with the authors’ graphs, `author` mode yielded zero differences.

## Files

| File | Purpose |
|---|---|
| `author_rule.py` | Implements the rules without reading any reference graph. |
| `fit_author_overrides.py` | Identifies exceptions and writes `author_overrides.json`. |
| `validate_against_author.py` | Validates all three labeling configurations on the seven reference graphs. |
| `label_local_graph.py` | Labels local graphs and optionally compares them with the reference graphs. |
| `run_local.sh` | Runs both modes on the two local graphs for reentrancy and access control. |
| `artifacts/v1/` | Contains labeled graphs with token features ready for training. |

## Execution

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm
python -B Test_code/labeling_v3/fit_author_overrides.py
python -B Test_code/labeling_v3/validate_against_author.py
bash Test_code/labeling_v3/run_local.sh v2     # Choose another version if the output directory already exists.
```

## Limitations

- The 13 SolidiFI exceptions are associated with overlapping BugLog lines. No rule reliably predicts the point of failure, so reproduction relies on an exception table.
- Agreement with the authors’ data in `author` mode does not establish superior accuracy. In files such as `buggy_18.sol`, the reference data label many lines of injected vulnerabilities as negative.
- Local graphs have been validated only for reentrancy and access control. For the other five categories, the labeling rules were tested on the authors’ nodes, and local graph construction remains unverified.
