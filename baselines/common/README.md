# B2R input identity

Use `split(category, task)` from [inputs.py](inputs.py) with the canonical
category name and `contract` or `line`. It returns a private copy of the
checked [repository split](../../mandohgt/b2r_folds.py).

```python
from baselines.common.inputs import split

document = split("reentrancy", "line")
fold_zero = document["repeats"][0]
train_files, test_files = fold_zero["train"], fold_zero["test"]
```

The upstream `repeats` array contains the five outer folds. The experiment
has one training seed by default. The two counts have different meanings.

[The snapshot](b2r_splits.csv) stores file counts, held-out counts and the
upstream digest for each category/task document at commit
`92992daaf2f62cf881a838bd55ae71f5a9fcf0e0`. The digest covers train and test
membership and the global origin assignment, including composition and compiler
manifest hashes. Regenerate only during a reviewed dataset or protocol change.

For localization, `level="node"` selects eligible files in the repository API.
This does not define the evaluation unit. Verify the source revision, label
coordinates and projection separately before scoring. Preserve the canonical
origin when mapping category-local filenames across tasks.
