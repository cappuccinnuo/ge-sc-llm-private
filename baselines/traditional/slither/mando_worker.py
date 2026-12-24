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


def main():
    from slither.detectors import all_detectors
    from slither.slither import Slither

    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from baselines.traditional.shared.coordinates import node_locations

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
