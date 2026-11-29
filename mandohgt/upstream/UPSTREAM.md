# Upstream code (verbatim)

Source: https://github.com/MANDO-Project/ge-sc-transformer at commit
`f791a855cd58b52420c7690200a90a415a449e1c` (2024-03-07), MIT License (see LICENSE).
MANDO-HGT: Heterogeneous Graph Transformers for Smart Contract Vulnerability Detection,
Nguyen et al., MSR 2023.

Only the code was copied (no data, no EtherSolve.jar, no assets). **Do not edit these
files**: `python -m mandohgt verify` and `tests/mandohgt` check every file against the git
blob id it has at the pinned commit. Adaptations belong in `mandohgt/`, outside this folder.

Known defects of the released code (left as they are; `mandohgt` works around them):

* `node_classifier.py` and `graph_classifier.py` import `sco_models.model_hetero` and
  `sco_models.model_node_classification`, which are not in this repository, so the two
  trainers cannot be imported; the inspection scripts in `experiments/` can.
* `requirements.txt` pins torch twice (`1.8.1+cu111` and `1.9.0+cpu`), which pip rejects,
  and omits `timebudget` (imported by `experiments/graph_classification.py`).
* `experiments/graph_classification.py` is configured for bytecode; the source-code
  graphs and `graph_labels.json` it would need were never released (`*.gpickle` and
  `*.json` are git-ignored upstream).
* The generators' `__main__` blocks label every category with the reentrancy SolidiFI
  annotations; they are not used.

| File | git blob id at the pinned commit |
|---|---|
| `LICENSE` | `cf9c80a7bf61f812cf7a9086ac6b3ec731a09d04` |
| `README.md` | `a13263f7592e50cd186a7f256f2684331af12fc7` |
| `auto_version_solc.py` | `fafb841388dcd71d5d5e3305747e84a8c8fd199e` |
| `experiments/graph_classification.py` | `1918d6683079d7b44ea9ad2abb73905b4e026fc4` |
| `experiments/node_classification.py` | `abe71b6f70acefc55236966173fc059f88b0b0ab` |
| `graph_classifier.py` | `50bec077c54fec3188e67b0add36b93331308bd8` |
| `node_classifier.py` | `c36aa534d670021a305e5fa3ef9b623c76e2bd5e` |
| `process_graphs/byte_code_control_flow_graph_generator.py` | `00fb5fc2319251568850f6b6bbcee7287c58f75d` |
| `process_graphs/call_graph_generator.py` | `6efe1413c5466e740b49b135abd42b5720544f23` |
| `process_graphs/combination_call_graph_and_control_flow_graph_helper.py` | `d892922e0172544faa6c6dd4360cce3fc350d729` |
| `process_graphs/control_flow_graph_generator.py` | `b66a33b197ef3944bca1b7e110b6d4e9c128be68` |
| `process_graphs/dgl_graph_generator.py` | `9025ee937c05ea719a5edd8c8370cd0a58168b9b` |
| `process_graphs/solidifi_reader.py` | `5bc77e0df9f03786bdd41aba151aedeb375e27d5` |
| `requirements.txt` | `d840e22ed351286d323d41738553505db203e200` |
| `sco_models/dataloader.py` | `ebd5a60fbe81914aa2534c5a31705c49a5aa8bd5` |
| `sco_models/graph_utils.py` | `29b3b82c6e9a7709405bb704df8222125b310295` |
| `sco_models/model_hgt.py` | `f56edcfc98a6fda0865432984a62250ee1737a3d` |
| `sco_models/opcodes.py` | `da92469dcbde00a90f35e4662aa9f47ea26e7cbd` |
| `sco_models/utils.py` | `076eb750c075fb8a5af1912b45048e7939904c4e` |
| `sco_models/visualization.py` | `e1796059635562850d807cdda30ae5b9dd1be21d` |
| `visualize.py` | `84caa905e93333f527ca5ca68da21a8394073542` |
