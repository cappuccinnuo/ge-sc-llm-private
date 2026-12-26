# MVD-HG source inventory

[The eight GitHub source files](upstream/) come from
[Astronaut-diode/MVD-HG](https://github.com/Astronaut-diode/MVD-HG/tree/262149f5e1ada1694338424fcd3a2242388efb38)
at commit `262149f5e1ada1694338424fcd3a2242388efb38`. The
[upstream README](https://github.com/Astronaut-diode/MVD-HG/blob/262149f5e1ada1694338424fcd3a2242388efb38/README.md)
credits 徐敬杰 (@Astronaut-diode) as maintainer. See the
[research article](https://doi.org/10.1186/s42400-024-00245-5) for the method.

These files keep their upstream paths, bytes and Git blob IDs. The upstream
revision contains no standalone license file. This project assigns no
additional license to these files. Attribution and these checksums document
provenance and do not establish a general right to redistribute them.
Confirm the applicable rights before any further distribution.

| Relative source | Git blob |
| --- | --- |
| [bean/Node.py](upstream/bean/Node.py) | `2e2fd74e21d9509d23065741c3af97da839fc8cb` |
| [append_method_message_by_dict.py](upstream/append_method_message_by_dict.py) | `5107fee86b7aaed812adfd00e51f453dde6db6e5` |
| [append_control_flow_information.py](upstream/append_control_flow_information.py) | `05c2baad37269454c814253c47746aaf49578d70` |
| [append_data_flow_information.py](upstream/append_data_flow_information.py) | `d8e084c9398188733d73fb9423624d6a1fe76a38` |
| [built_vector_dataset.py](upstream/built_vector_dataset.py) | `0dd63eae4cc949aace64f25c66fdeb343c9c47f9` |
| [read_compile.py](upstream/read_compile.py) | `d90a8621753873a26efb132f128c547230352d8e` |
| [contract_classification/contract_classification_model.py](upstream/contract_classification/contract_classification_model.py) | `2c247356fde988437ae73fa4000a819df9766333` |
| [line_classification/line_classification_model.py](upstream/line_classification/line_classification_model.py) | `808f16e4b7849f399fada2343b4243d857e7b44e` |

## Runtime use

The benchmark uses the node representation, graph passes, token helpers
and the two model constructors. Tests use the original reader to compare
coordinates. CLI entry points, the original dataset archive, training runs,
pretrained weights and unrelated utilities are outside this snapshot.
All benchmark adaptations live outside [upstream/](upstream/).

From the checkout root, verify the [SHA-256 inventory](upstream.sha256)
without installing Python packages or accessing a remote service.

```bash
method=baselines/deep_learning/shared/mvd_hg
bash "$method/run.sh" verify
```

The [launcher](run.sh) checks the Git snapshot before staging any files
in `$MVD_WORK/upstream`. Missing work files are copied locally. Matching
files from earlier runs are reused. Conflicting work files are preserved
and stop setup. A missing or modified Git source stops setup even when
the cache is complete. The loader also checks the staged bytes before use.

For a future update, review the new upstream revision and its license,
refresh the source files and both hash inventories, update `REVISION` in
[upstream.py](upstream.py) and repeat the [validation](HANDOFF.md)
in a separate work directory. Preserve the earlier run records.
