"""Teacher arms: the student C plus one auxiliary target set (``targets.ARM_SETS``).

E-LLM, E-shuf, E-ctx: the LLM's targets, the same positions shuffled, the same anchors with
equal-context encoder targets (primary teacher comparison, against C). E-rule: full rules.
E-cov, E-cov-shuf: full rules plus the LLM's values where the rules abstain, or those values
shuffled (the LLM-specific claim). E-rule-x, E-LLM-x: the rule/LLM intersection (diagnostic).
"""
from semgraph.stage2.teacher.targets import ARM_SETS

_C = dict(store="contract", inputs=("type", "n1", "n2"), attr=True, correction="graph", readout="lae", local=True,
          node_loss="policy", file_loss="all", aux=None, shuffle_r=False, n2_mode="context", graph=True,
          fixed_readout=False, post_readout=False)
ARMS = {name: dict(_C, aux=target_set) for name, target_set in ARM_SETS.items()}
