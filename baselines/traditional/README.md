# Traditional detection

| Method | RHDA comparison | First check |
| --- | --- | --- |
| [Slither](slither/README.md) | Contract, Table 3 | Category mapping and compiler coverage |
| [SmartCheck](smartcheck/README.md) | Contract, Table 3 | Parser coverage |
| [Mythril](mythril/README.md) | Additional candidate | Timeouts and category coverage |

For a fixed tool and configuration, retain the raw outcome once for each distinct
analysis input, including compilation context. Join the converted predictions to
the common test folds for reporting. Keep line locations for audit. A later line
comparison would need an explicit addition to the [registry](../registry.csv).
The [evaluation policy](../evaluation/README.md) distinguishes unsupported categories,
failed runs and successful empty reports.
