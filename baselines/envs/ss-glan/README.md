# SS-GLAN environment

[Standalone checkout and full commands](../../deep_learning/shared/ss_glan/README.md) · [Handoff](../../deep_learning/shared/ss_glan/HANDOFF.md)

Use Linux x86-64 with Bash, Git, curl, uv and a C compiler. On WSL2 keep
the checkout and work directory in the Linux filesystem. The managed setup
creates two virtual environments. Run from the repository root.

```bash
export SS_GLAN_WORK="$PWD/runs/ss_glan" DEVICE=auto WORKERS=auto
bash baselines/deep_learning/shared/ss_glan/run.sh setup
```

| Environment | Runtime | Functions |
| --- | --- | --- |
| `reference-venv` | Python 3.8, Slither 0.8.0, crytic-compile 0.2.0, NetworkX 2.6.3, matplotlib 3.7.5 | Original CFG and CG, compact AST and independent frozen reference export |
| `train-venv` | Python 3.12, PyTorch 2.8.0, NumPy 1.26.4, scikit-learn 1.5.0, Transformers 4.41.2 | Frozen CodeBERT, fold-specific PCA, GAT, LSTM, fusion, classifiers and evaluation |

[Graph requirements](../../deep_learning/shared/ss_glan/reference-requirements.txt)
and [training requirements](../../deep_learning/shared/ss_glan/requirements.txt)
pin direct dependencies. The original conda exports are retained in `upstream`.
Using the adapter avoids the original scripts' absolute device choices and
environment-specific binary dependencies.

| Variable | Meaning |
| --- | --- |
| `SS_GLAN_WORK` | Work root, default `runs/ss_glan`. Use the same directory across steps. |
| `DEVICE` | `auto`, `cpu`, `cuda` or `cuda:N`. Setup checks a forward and backward GAT pass. |
| `TORCH_WHEEL` | `auto`, `cpu` or `cu128`. Managed setup remembers its backend. Use a new work root to switch. |
| `WORKERS` | Graph and reference processes. `auto` chooses up to four available CPUs. Set 1 for small hosts. |
| `OMP_NUM_THREADS` | CPU training threads, default 4. |
| `MANDO_DATA_DIR` | Directory containing the pinned B2R source repositories, default `$SS_GLAN_WORK/data`. |
| `SS_GLAN_DATA_ROOT` | Optional mirror containing `A/<category>/<name>` or `B2R/<category>/<name>` with identical source bytes. |
| `SS_GLAN_FETCH=0` | Reuse existing B2R source checkouts without fetching. |
| `SOLC_DIR` | Optional verified source of `solc-<version>` binaries. Missing compilers are fetched from solc-bin. |
| `SS_GLAN_CODEBERT` | Local folder with the six pinned files from [CodeBERT](https://huggingface.co/microsoft/codebert-base/tree/3b0952feddeffad0063f274080e3c23d75e7eb39). |
| `HF_ENDPOINT` | HTTPS endpoint used when the pinned CodeBERT assets are absent. Defaults to Hugging Face. |
| `SS_GLAN_PYTHON`, `SS_GLAN_REF_PYTHON` | Absolute interpreter overrides. Each override skips installation for that environment and retains the setup probe. |

The first preparation needs network access for missing compiler binaries,
CodeBERT files (about 500 MB) and B2R repositories. The exact FastText
vectors for the AST vocabulary are included. For offline training, prepare
the assets and cache first. Retain `MANDO_DATA_DIR` or the source mirror
for byte checks on every run.
