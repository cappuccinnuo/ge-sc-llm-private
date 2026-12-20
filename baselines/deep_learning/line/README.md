# Line-level localization

RHDA Table 5 includes [MANDO-HGT](../shared/mando_hgt/README.md) and
[MVD-HG](../shared/mvd_hg/README.md) alongside four homogeneous graph controls.

| Control | Audit point |
| --- | --- |
| [GCN](gcn/README.md) | Adjacency normalization |
| [GAT](gat/README.md) | Attention heads and edge direction |
| [GraphSAGE](graphsage/README.md) | Neighbor sampling |
| [GGNN](ggnn/README.md) | Recurrent propagation |

For a controlled architecture comparison, record the common graph, conversion,
features and target mapping. Label controls trained on project graphs explicitly.
Keep native node predictions and projected source-line predictions separate.
See the [evaluation policy](../../evaluation/README.md) and [shared candidates](../shared/README.md).
