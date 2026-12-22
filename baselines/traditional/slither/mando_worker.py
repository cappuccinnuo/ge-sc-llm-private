"""One isolated compilation for the MANDO benchmark. No dataset labels enter this process."""
import json
import sys
from pathlib import Path

# SmartBugs f7b1728d, metadata/vulnerabilities_mapping.csv, Slither rows 67-96.
# Keep Other. Only arbitrary-send was renamed (to arbitrary-send-eth).
CHECKS = (
    "arbitrary-send-eth", "calls-loop", "controlled-delegatecall", "incorrect-equality",
    "locked-ether", "low-level-calls", "reentrancy-benign", "reentrancy-eth",
    "reentrancy-no-eth", "suicidal", "timestamp", "tx-origin", "uninitialized-local",
    "uninitialized-state", "uninitialized-storage", "unused-return",
)


def node_locations(contracts):
    """The fused graph keeps CFG nodes, with one extra function node per definition."""
    def location(item):
        source = item.source_mapping
        return source.to_json() if source is not None else {"lines": [], "filename_relative": ""}

    for contract in contracts:
        for function in contract.functions + contract.modifiers:
            # MultiDiGraph keys are local to a function. Distinct nodes may share a span.
            nodes = {node.node_id: node for node in function.nodes}
            for node in function.nodes:
                for child in node.sons:
                    if child is not None:
                        nodes.setdefault(child.node_id, child)
            for node in nodes.values():
                yield location(node)
            yield location(function)


def main():
    from slither.detectors import all_detectors
    from slither.slither import Slither

    sample, solc = sys.argv[1:]
    analyzer = Slither(sample, solc=solc, disallow_partial=True)
    registry = {cls.ARGUMENT: cls for cls in vars(all_detectors).values()
                if isinstance(cls, type) and hasattr(cls, "ARGUMENT")}
    for check in CHECKS:
        analyzer.register_detector(registry[check])
    nodes = list(node_locations(analyzer.contracts))
    reports = [{"check": item["check"], "elements": item["elements"][:1]}
               for group in analyzer.run_detectors() for item in group]
    # Use the same success envelope as the CLI. The parent validates all coordinates.
    results = {"nodes": nodes, "detectors": reports}
    Path("result.json").write_text(json.dumps({"success": True, "error": None, "results": results}))


if __name__ == "__main__":
    main()
