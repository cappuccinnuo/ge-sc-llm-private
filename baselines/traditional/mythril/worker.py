"""Native release adapter. One process per verified archived benchmark unit."""
import argparse
import json
import logging
import os
import sys
from hashlib import sha256
from importlib import metadata
from pathlib import Path
from unittest.mock import patch

PACKAGE = "0c4496d65698525d490f78440867e0ff7876ce747d9ed423c1fea9638bf1ec4e"
PINS = {"mythril": "0.24.8", "z3-solver": "4.12.5.0", "py-solc-x": "1.1.1",
        "py-evm": "0.7.0a1", "numpy": "1.26.4"}
# SHA-256 of sorted distinct (source SHA-256, solc version) pairs from each provider.
CORPORA = {
    "A": "bc3efdd47a90fc6634acd097b37c7a30846308d609f5ef2fddbb94bf83693ecf",
    "B": "8e7a66bf3ed1c15e8484b0e383a277c4212c02bc74de05017c4376467c86ea6f",
    "B2R": "323a9f586ea9c51fd3aee157c7ecea5f2625ff418b2a211a2c5725193e58089a",
}
PROBES = {
    "0.4.25": b"""pragma solidity 0.4.25;
contract One { function f() public pure returns (uint) { return 1; } }
contract Two {
    function g() public view returns (uint) {
        if (block.timestamp == 42) { return 7; }
        return 9;
    }
}
""",
    "0.8.9": b"pragma solidity 0.8.9; contract Counter { uint public value = 1; }\n",
}
SAMPLE = Path("sample.sol")


def verify_package():
    if sys.version_info[:2] != (3, 10):
        raise ValueError("the native profile requires Python 3.10")
    for name, expected in PINS.items():
        if metadata.version(name) != expected:
            raise ValueError(f"expected {name}=={expected}")
    root = Path(metadata.distribution("mythril").locate_file("mythril"))
    files = sorted((p.relative_to(root).as_posix(), sha256(p.read_bytes()).hexdigest())
                   for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    checksum = sha256("".join(n + " " + h + "\n" for n, h in files).encode()).hexdigest()
    if checksum != PACKAGE:
        raise ValueError("installed Mythril package differs from the 0.24.8 release")


def authorize(raw, version, index):
    if index == "probe":
        if raw != PROBES.get(version):
            raise ValueError("unexpected runtime probe")
        return
    payload = Path(index).read_bytes()
    if (sha256(payload).hexdigest() not in CORPORA.values()
            or [sha256(raw).hexdigest(), version] not in json.loads(payload)):
        raise ValueError("unregistered benchmark unit")


class Completion(logging.Handler):
    """Keep completion signals only. Native logs can include source and trace data."""
    EVENTS = (
        ("Hit create timeout", "create_timeout"),
        ("Hit execution timeout", "execution_timeout"),
        ("No contract was created", "creation_failed"),
        ("Timeout/Error encountered while solving", "solver_unknown"),
        ("Encountered an exception while solving", "solver_unknown"),
        ("Encountered unimplemented instruction", "unsupported_instruction"),
    )

    def __init__(self):
        super().__init__()
        self.events = set()
        self.finished = 0

    def emit(self, record):
        message = record.getMessage()
        if message == "Finished symbolic execution":
            self.finished += 1
        for prefix, status in self.EVENTS:
            if message.startswith(prefix):
                self.events.add(status)

    def status(self):
        return next((v for _, v in self.EVENTS if v in self.events), None)


def compact(report, count, integer):
    rows, excluded = [], 0
    for issue in report.issues.values():
        name, line = issue.filename, issue.lineno
        if name and name != "Internal File" and Path(name).resolve() != SAMPLE.resolve():
            excluded += 1
            continue
        # A PC, a compressed sourceMap fragment and a generated file are not lines.
        if not name or name == "Internal File":
            line = None
        rows.append([issue.swc_id, line])
    return {"contracts": count, "integer": integer, "findings": rows, "excluded": excluded}


def _load():
    import solcx
    # util.py queries a remote release index even when version inference is unused.
    with patch.object(solcx, "get_installable_solc_versions", return_value=[]):
        from mythril.interfaces.cli import add_analysis_args
    parser = argparse.ArgumentParser()
    add_analysis_args(parser)
    return parser.parse_args(["--no-onchain-data"])


def _disassembler(version, compiler):
    from mythril.mythril import MythrilDisassembler
    # Older solc builds reject a relative allow-list. The native API splits on spaces.
    folder = str(Path.cwd())
    if len(folder.split()) != 1:
        raise ValueError("use a temporary directory without whitespace, e.g. TMPDIR=/tmp")
    dis = MythrilDisassembler(solc_args="--allow-paths " + folder)
    dis.solc_version, dis.solc_binary = version, compiler
    return dis


def check_compilers(compilers):
    from mythril.mythril import MythrilConfig
    from mythril.support.support_args import args
    MythrilConfig.init_mythril_dir()
    for version, compiler in compilers.items():
        SAMPLE.write_text(f"pragma solidity {version};\ncontract Constant {{ uint public value = 1; }}\n",
                          encoding="utf-8")
        args.use_integer_module = True
        dis = _disassembler(version, compiler)
        _, contracts = dis.load_from_solidity([str(SAMPLE)])
        if (len(contracts) != 1 or not contracts[0].mappings
                or args.use_integer_module == version.startswith("0.8.")):
            raise ValueError(f"unexpected compiler probe for solc {version}")


def run():
    os.environ["MYTHRIL_DIR"] = str(Path.cwd() / "state")
    if sys.argv[1:2] == ["verify"]:
        verify_package()
        options = _load()
        from mythril.analysis.module import ModuleLoader
        modules = {type(m).__name__: m.swc_id for m in ModuleLoader().get_detection_modules()}
        if len(sys.argv) == 3:
            check_compilers(json.loads(sys.argv[2]))
        return {"python": sys.version.split()[0], "package_sha256": PACKAGE,
                "packages": {d.name: d.version for d in metadata.distributions()},
                "modules": modules, "options": vars(options)}

    index, version, compiler = sys.argv[1:]
    authorize(SAMPLE.read_bytes(), version, index)
    options = _load()
    from mythril.mythril import MythrilAnalyzer, MythrilConfig
    from mythril.support.support_args import args
    from mythril.exceptions import CriticalError, CompilerError

    MythrilConfig.init_mythril_dir()
    dis = _disassembler(version, compiler)
    try:
        address, contracts = dis.load_from_solidity([str(SAMPLE)])
    except (CriticalError, CompilerError, json.JSONDecodeError):
        return {"status": "compile_error"}
    if not contracts:
        return {"status": "no_contract"}

    observer = Completion()
    for name in ("mythril.laser.ethereum.svm", "mythril.support.model"):
        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        logger.addHandler(observer)
    analyzer = MythrilAnalyzer(dis, options, strategy=options.strategy, address=address)
    report = analyzer.fire_lasers(transaction_count=options.transaction_count)
    if observer.status():
        return {"status": observer.status()}
    if report.exceptions or observer.finished != len(contracts):
        return {"status": "analysis_error"}
    return {"status": "ok", "data": compact(report, len(contracts), args.use_integer_module)}


if __name__ == "__main__":
    Path("result.json").write_text(json.dumps(run()), encoding="utf-8")
