# Contract-level detection

RHDA Table 3 includes the following six learning methods.

| Adapter | Location |
| --- | --- |
| [SaferSC](safersc/README.md) | Contract |
| [ReGVD](regvd/README.md) | Contract |
| [EA-RGCN](ea_rgcn/README.md) | Contract |
| [MRN-GCN](mrn_gcn/README.md) | Contract |
| [MANDO-HGT](../shared/mando_hgt/README.md) | Shared with line localization |
| [MVD-HG](../shared/mvd_hg/README.md) | Shared with line localization |

The [two traditional methods](../../traditional/README.md) complete the eight
comparison rows. Use each dataset’s contract population with positives and
negatives. Record the aggregation rule for a method that predicts per definition
inside a Solidity file. See the [shared candidates](../shared/README.md).

## MRN-GCN contract adaptation

[MRN-GCN](mrn_gcn/README.md) trains with one contract label per source file,
using nested function graphs and the maximum function logit margin.
See the [standalone setup](../../envs/mrn-gcn/README.md) and
[handoff](mrn_gcn/HANDOFF.md) for the shared five-fold A and B2R runs.

## Additional contract candidate

[MV-SCVD](mv_scvd/README.md) runs detached and connected graph encoders
on A and B2R. The [handoff](mv_scvd/HANDOFF.md) explains the three-view
fusion, train-only preprocessing and both evaluation protocols.
