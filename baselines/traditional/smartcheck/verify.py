"""Check the original release bytes and read its active Solidity patterns."""
import re
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from mandohgt.sources import git_blob_id

HERE = Path(__file__).resolve().parent
UPSTREAM = HERE / "upstream"
COMMIT = "4e2070ab2320ed4c45ff4a04b136f995be7f75ef"
MAIN_TREE = "19423d80b9a553b388eb68e94afc80a6d704e481"
RULES = UPSTREAM / "src/main/resources/solidity-rules.xml"
RULES_SHA256 = "f45f0da9cdc1b270a462ec1a76a7efeaec761f71ee166da81df34d5538d7f6a9"


def verify_snapshot(root=UPSTREAM):
    manifest = (HERE / "UPSTREAM.md").read_text(encoding="utf-8")
    expected = dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{40})` \|$", manifest, re.M))
    if len(expected) != 46 or COMMIT not in manifest or MAIN_TREE not in manifest:
        raise ValueError("invalid SmartCheck manifest")
    files = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"upstream symlink {path}")
        if path.is_file():
            files[path.relative_to(root).as_posix()] = git_blob_id(path)
    if files != expected:
        changed = sorted(k for k in files.keys() | expected.keys() if files.get(k) != expected.get(k))
        raise ValueError(f"SmartCheck upstream mismatch: {changed[:5]}")
    return len(files)


def patterns():
    raw = RULES.read_bytes()
    if sha256(raw).hexdigest() != RULES_SHA256:
        raise ValueError("wrong SmartCheck rule file")
    # ElementTree skips commented patterns, including all of DOS_WITH_THROW.
    root = ElementTree.fromstring(raw)
    result = {(rule.findtext("{*}RuleId"), p.attrib["patternId"]): int(p.findtext("{*}Severity"))
              for rule in root for p in rule.findall("{*}Patterns/{*}Pattern")}
    if (len(root), len({k[0] for k in result}), len(result)) != (40, 39, 70):
        raise ValueError("invalid SmartCheck pattern inventory")
    return result


def verify_jar(path):
    try:
        with ZipFile(path) as jar:
            if (jar.namelist().count(RULES.name) != 1 or jar.read(RULES.name) != RULES.read_bytes()
                    or "ru/smartdec/smartcheck/app/cli/Tool.class" not in jar.namelist()
                    or "net/sf/saxon/xpath/XPathFactoryImpl.class" not in jar.namelist()):
                raise ValueError("wrong SmartCheck rules or missing classes")
    except BadZipFile as error:
        raise ValueError("invalid SmartCheck jar") from error
    return sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    print(f"UPSTREAM_OK files={verify_snapshot()} commit={COMMIT} patterns={len(patterns())}")
