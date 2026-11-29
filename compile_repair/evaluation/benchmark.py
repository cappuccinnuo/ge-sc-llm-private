"""CP4 evaluation on checked source copies, deterministic groups and Slither truth graphs."""
from collections import Counter, defaultdict, deque, namedtuple
from dataclasses import asdict
from functools import lru_cache
import hashlib
import io
import json
import posixpath
import re
from pathlib import Path

from compile_repair.core.model import CompilationUnit, Patch, SourceFile
from compile_repair.core.provenance import apply_patches, verify_provenance
from compile_repair.core.store import ArtifactStore, emit, read_checked_json, sha256
from compile_repair.pipeline import repair_unit
from compile_repair.rules.environment import mando_known_version
from compile_repair.toolchain.project import ProjectIndex, resolve_project, source_unit_name
from compile_repair.toolchain.solc import lexical_tokens


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def group_and_split(corpus, identity):
    """Assign a portable project, address, CVE, or content identity to one fixed split."""
    namespace = "sha256" if corpus in ("MANDO", "SOChecker") else corpus
    group = namespace + ":" + identity
    prefix = _digest(("cp4-split-v1:" + group).encode())[:8]
    return group, "dev" if int(prefix, 16) % 5 == 0 else "test"


def stratified_sample(rows, limit, seed, name):
    """Rank units reproducibly and draw round-robin by corpus and compiler minor series."""
    if limit < 0:
        raise ValueError("Negative sample size")
    strata = defaultdict(list)
    for row in rows:
        stratum = (row["corpus"], row["series"])
        key = "{}:{}:{}".format(seed, name, row["unit_id"])
        strata[stratum].append((_digest(key.encode()), row["unit_id"], row))
    queues = deque(deque(row for _, _, row in sorted(strata[k])) for k in sorted(strata))
    draw = []
    while queues and len(draw) < limit:
        group = queues.popleft()
        draw.append(group.popleft())
        if group:
            queues.append(group)
    return draw


def environment_observation(base, entry, project, compilers, frozen_versions, store, journal, unit_id):
    """Run the normal environment stages on this entry; version hints must match its actual bytes."""
    raw = Path(entry).read_bytes()
    regression = "mando" if base["corpus"] == "MANDO" else None
    known = mando_known_version(raw, frozen_versions)[0] if regression else None
    sources = project.files if project else (SourceFile(str(entry), _digest(raw), raw, base["kind"]),)
    unit = CompilationUnit(unit_id, sources, known, regression)
    return repair_unit(unit, compilers, store, journal, project=project, environment_only=True)


def control_observation(base, compilers, frozen_versions, store, journal):
    """Replay an unmodified input against its saved truth; report the exact reasons for a mismatch."""
    truth = read_checked_json(base["result"]["result_path"], base["result"]["result_sha256"])
    if sha256(base["graph_path"]) != base["graph_sha256"]:
        raise ValueError("Control truth graph changed: " + base["unit_id"])
    path = Path(base["entry"])
    if sha256(path) != base["entry_sha256"]:
        raise ValueError("Control input changed: " + str(path))
    project = resolve_project(base["project_root"], path, base["remappings"]) if base["project_root"] else None
    if project and [(f.path, f.sha256) for f in project.files] != [(f["path"], f["sha256"]) for f in truth["inputs"]]:
        raise ValueError("Control input closure changed: " + base["unit_id"])
    result = environment_observation(base, path, project, compilers, frozen_versions, store, journal, base["unit_id"])
    folder = store.path / "units" / result.unit_id
    graph = folder / "graph.json"
    actual = sha256(graph) if graph.is_file() else None
    checks = {"success": result.status == "success", "version": result.selected_version == base["version"],
              "settings": list(result.settings) == base["settings"], "graph_bytes": actual == base["graph_sha256"]}
    return {"unit_id": result.unit_id, "corpus": base["corpus"], "split": base["split"], "group": base["group"],
            "checks": checks, "passed": all(checks.values()), "expected_version": base["version"],
            "actual_version": result.selected_version, "expected_settings": base["settings"],
            "actual_settings": list(result.settings), "expected_graph_sha256": base["graph_sha256"],
            "actual_graph_sha256": actual, "result_path": str(folder / "result.json"),
            "result_sha256": sha256(folder / "result.json"), "reason": result.reason}


# These are compiler or input-format diagnostics. The analyzer-only category is
# represented by independently archived failures (CP4 authorization), never a mutation.
OPERATORS = {
    "unresolved_package_import": "remove an identified package and use its published import paths",
    "missing_relative_file": "remove a resolved relative dependency",
    "missing_relative_file_moved": "move a resolved relative dependency with its bytes unchanged",
    "missing_relative_file_moved_v2": "move a relative dependency and preserve the targets of its outgoing imports",
    "missing_base_contract": "delete the unique locally defined inherited base",
    "undeclared_identifier": "delete a referenced event declaration",
    "duplicate_definition": "copy a complete definition into its original scope",
    "multiple_license_or_pragma": "insert conflicting ABI coder directives on supported versions",
    "encoding": "insert an invalid UTF-8 byte in a Solidity text literal",
    "unbalanced_structure": "remove the closing brace of a top-level definition",
    "parser_error_other": "replace a declaration identifier with a comma",
    "type_error_other": "replace a branch condition with an integer expression",
    "codegen_only": "insert a bounded function with 18 simultaneously live locals",
    "closure_version_conflict": "give a dependency a pragma disjoint from the entry's pragma",
    "io_error": "replace an import literal with a non-local, nonexistent file reference",
    "docstring_error": "document an absent parameter on a named function",
    "syntax_error": "remove an explicit required function visibility",
    "unimplemented_feature": "assign a memory array of structs to storage on measured default generators",
    "unsupported_disjunction": "replace a pragma expression by a legal disjunction",
    "unsupported_expression": "replace a pragma expression by an unsupported token sequence",
    "unterminated_pragma": "remove the terminator of a Solidity pragma",
    "pragma_missing_semicolon_candidate": "remove a pragma terminator immediately before another directive or declaration",
    "declaration_error": "give a named function its enclosing contract's forbidden name",
    "standard_json_input": "wrap the checked source closure and effective settings as standard JSON",
}


class SourceLayout:
    """Lexical spans in a known compilable source. Strings and comments never create sites."""

    def __init__(self, raw):
        self.raw = raw
        self.tokens = list(lexical_tokens(raw))
        self.words = [t[3] for t in self.tokens]
        self.matches = {}
        stack = []
        for i, word in enumerate(self.words):
            if word in (b"{", b"(", b"["):
                stack.append(i)
            elif word in (b"}", b")", b"]") and stack:
                opening = stack.pop()
                self.matches[opening] = i
        self.definitions = []
        self.functions = []
        self.pragmas = []
        self.events = []
        self.conditions = []
        self.imports = []
        for i, word in enumerate(self.words):
            following = self.words[i+1:i+3]
            if word in (b"contract", b"interface", b"library") and following and self.tokens[i+1][2] == "word":
                opening = self._until(i+2, (b"{", b";", b"}"))
                if opening in self.matches and self.words[opening] == b"{":
                    start = i-1 if i and self.words[i-1] == b"abstract" else i
                    self.definitions.append((start, i+1, opening, self.matches[opening]))
            elif word == b"function" and len(following) == 2 and following[1] == b"(" and self.tokens[i+1][2] == "word":
                close = self.matches.get(i+2)
                if close is not None:
                    end = self._until(close+1, (b"{", b";", b"}"))
                    if end < len(self.words):
                        self.functions.append((i, i+1, close, end))
            elif word == b"pragma" and following[:1] == [b"solidity"]:
                end = self._until(i+2, (b";", b"{", b"}"))
                if end < len(self.words) and self.words[end] == b";":
                    self.pragmas.append((i, i+1, end))
            elif word == b"event" and len(following) == 2 and following[1] == b"(":
                end = self._until(i+2, (b";", b"{", b"}"))
                if end < len(self.words) and self.words[end] == b";":
                    self.events.append((i,i+1,end))
            elif word in (b"if", b"while") and following[:1] == [b"("] and i+1 in self.matches:
                self.conditions.append((i+1,self.matches[i+1]))
            elif word == b"import":
                end = self._until(i+1, (b";",))
                target = next((k for k in range(i+1,end) if self.tokens[k][2]=="string"), None)
                if target is not None:
                    self.imports.append(target)

    def _until(self, i, delimiters):
        while i < len(self.words) and self.words[i] not in delimiters:
            i += 1
        return i

    def string_contents(self):
        """Yield insertion offsets in Solidity text literals, excluding directives and inline assembly."""
        skip = set(self.imports)
        for i, word in enumerate(self.words):
            if word == b"pragma":
                skip.update(range(i, self._until(i + 1, (b";",))))
            elif word == b"assembly":
                opening = self._until(i + 1, (b"{", b";", b"}"))
                skip.update(range(i, self.matches.get(opening, opening) + 1))
        for i, (start, end, kind, value) in enumerate(self.tokens):
            if kind == "string" and i not in skip and (i == 0 or self.words[i - 1] != b"hex"):
                if len(value) >= 2 and value[:1] in (b"'", b'"') and value[:1] == value[-1:]:
                    yield start + 1

    def bounds(self, first, last):
        return self.tokens[first][0], self.tokens[last][1]

    def top_regions(self):
        """Return lexical top-level intervals for repair-locality checks, including free declarations."""
        result = []
        i = 0
        while i < len(self.words):
            start = i
            while i < len(self.words):
                token = self.words[i]
                if token == b";":
                    i += 1
                    break
                if token == b"{" and i in self.matches:
                    i = self.matches[i] + 1
                    if self.words[start] != b"import":
                        break
                    continue
                i += 1
            result.append(self.bounds(start,i-1))
        return result


def base_contents(base):
    """Load a checked closure with stable relative names; single-file graphs use the empty key."""
    record = read_checked_json(base["result"]["result_path"], base["result"]["result_sha256"])
    sources = {}
    for source in record["inputs"]:
        path = Path(source["path"])
        name = path.relative_to(base["project_root"]).as_posix() if base["project_root"] else ""
        data = path.read_bytes()
        if _digest(data) != source["sha256"] or name in sources:
            raise ValueError("Invalid source identity in " + base["unit_id"])
        sources[name] = data
    return sources


def _settings_object(settings):
    config = {}
    if "--optimize" in settings:
        config["optimizer"] = {"enabled":True}
    if "--via-ir" in settings:
        config["viaIR"] = True
    if "--evm-version" in settings:
        config["evmVersion"] = settings[settings.index("--evm-version")+1]
    return config


_STACK_FUNCTION = (b"\nfunction cp4StackDepth(uint x) public returns (uint) {\n" +
    b"".join(b"uint cp4v%d = x + %d;\n" % (i,i) for i in range(1,19)) +
    b"return " + b" + ".join(b"cp4v%d" % i for i in range(1,19)) + b";\n}\n")

# Each stable release in these inclusive ranges rejected this copy in the default
# generator. Do not extrapolate beyond the measured snapshot (CP4.1).
_STRUCT_COPY_REJECTED = frozenset(
    "0.{}.{}".format(minor, patch)
    for minor, first, last in ((4,12,26), (5,0,17), (6,0,12), (7,0,6), (8,0,38))
    for patch in range(first, last + 1))
_STRUCT_NAMES = {b"CP41Item", b"cp41Items", b"cp41Copy"}
_STRUCT_COPY = (b"\nstruct CP41Item { uint n; } CP41Item[] private cp41Items;\n"
                b"function cp41Copy() public { CP41Item[] memory m = new CP41Item[](1); cp41Items = m; }\n")


@lru_cache(maxsize=1)
def _benchmark_versions():
    from compile_repair.toolchain.solc import load_trusted_compilers
    compilers, _, _ = load_trusted_compilers()
    return tuple(compilers)


def _struct_copy_allowed(base, sources, name, offset, versions):
    from compile_repair.rules.environment import FLOOR, make_plan, ordered_candidates
    from compile_repair.toolchain.solc import version_tuple
    if "--via-ir" in base["settings"] or base["version"] not in _STRUCT_COPY_REJECTED:
        return False
    available = {v for v in versions if version_tuple(v) >= FLOOR}
    if base["version"] not in available:
        return False
    if available <= _STRUCT_COPY_REJECTED:
        return True
    # An expanded toolchain may add an unmeasured eligible compiler. Check the
    # actual plans on both byte sequences, retaining the original priority version.
    regression = "mando" if base.get("corpus") == "MANDO" else None
    candidates = set(ordered_candidates(make_plan(sources.values(), available, regression=regression)))
    if base.get("result"):
        record = read_checked_json(base["result"]["result_path"], base["result"]["result_sha256"])
        plan = record.get("plan") or {}
        candidates.update(v for group in plan.get("groups", ()) for v in group)
        if plan.get("priority"):
            candidates.add(plan["priority"])
    mutated = dict(sources)
    raw = sources[name]
    mutated[name] = raw[:offset] + _STRUCT_COPY + raw[offset:]
    changed = set(ordered_candidates(make_plan(mutated.values(), available, regression=regression)))
    return bool(candidates and changed and (candidates | changed) <= _STRUCT_COPY_REJECTED)


_NPM_PART = re.compile(r"[a-z0-9][a-z0-9._~-]*\Z")


def _package_layout(root, filename):
    """Identify the on-disk package root and its published name from an explicit layout."""
    parts = filename.split("/")
    for i in range(len(parts) - 2, -1, -1):
        part = parts[i]
        if (part.startswith("@") and _NPM_PART.fullmatch(part[1:]) and i + 2 < len(parts)
                and _NPM_PART.fullmatch(parts[i + 1])):
            return "/".join(parts[:i + 2]), "/".join(parts[i:i + 2]), "scoped package directory"
        if i and parts[i - 1] == "node_modules" and _NPM_PART.fullmatch(part):
            return "/".join(parts[:i + 1]), part, "installed node_modules package"
        if part in ("openzeppelin-solidity", "zeppelin-solidity") and parts[i + 1] == "contracts":
            return "/".join(parts[:i + 1]), part, "named legacy package with contracts directory"
        if part == "openzeppelin":
            # Vendors use this short directory name for several incompatible releases.
            # A local package manifest can identify the name and the actual package root.
            for end in (i + 2, i + 1):
                prefix = "/".join(parts[:end])
                manifest = root / prefix / "package.json"
                if not manifest.is_file() or root not in manifest.resolve().parents:
                    continue
                raw = manifest.read_bytes()
                try:
                    metadata = json.loads(raw)
                except (UnicodeError, ValueError):
                    continue
                if not isinstance(metadata, dict) or metadata.get("private"):
                    continue
                published = metadata.get("name")
                if published in ("@openzeppelin/contracts", "@openzeppelin/contracts-upgradeable",
                                 "@openzeppelin/contracts-ethereum-package", "openzeppelin-solidity", "zeppelin-solidity"):
                    return prefix, published, "package.json sha256 " + _digest(raw)
    return None


def _package_site(base, sources, imports):
    """Plan one deterministic package removal, including every incoming relative import."""
    from compile_repair.toolchain.project import source_unit_name
    root = Path(base["project_root"]).resolve()
    entry = next(iter(sources))
    links = []
    candidates = {}
    for row in imports:
        if not row.get("resolved"):
            continue
        owner = Path(row["source_path"]).relative_to(root).as_posix()
        target = Path(row["target_path"]).relative_to(root).as_posix()
        links.append((owner, target, row))
        if row["path"].startswith(("./", "../")) and target not in candidates:
            candidates[target] = _package_layout(root, target)
    for prefix, package, proof in sorted({v for v in candidates.values() if v}):
        # Keep the compilation entry even when it belongs to the imported package.
        members = {name for name in sources if name != entry and name.startswith(prefix + "/")}
        if not members:
            continue
        logical = {n: package + n[len(prefix):] for n in sorted(members)}
        physical = {n: "node_modules/" + path for n, path in logical.items()}
        if set(physical.values()) & (set(sources) - members):
            continue
        if any("/node_modules/" in path or any(c in path for c in ("\\", "'", '"', "\n", "\r"))
               for path in logical.values()):
            continue
        remap = package + "/=node_modules/" + package + "/"
        edits = {}
        compatible = True
        for owner, target, row in links:
            relative = row["path"].startswith(("./", "../"))
            if owner in members:
                if target not in members and relative:
                    compatible = False
                    break
                continue
            if target not in members:
                continue
            if not relative or not row["supported_literal"]:
                compatible = False
                break
            name = logical[target]
            mapped = source_unit_name(row["importer"], name, tuple(base["remappings"]) + (remap,))
            if mapped != physical[target]:
                compatible = False
                break
            a,b = row["literal_start"],row["literal_end"]
            token = sources[owner][a:b]
            if len(token) < 2 or token[1:-1].hex() != row["literal_hex"] or token[:1] != token[-1:]:
                raise ValueError("Import literal differs from checked project manifest")
            key = (owner, a, b)
            value = token[:1] + name.encode("utf8") + token[-1:]
            if key in edits and value != edits[key]:
                compatible = False
                break
            edits[key] = value
        if compatible and edits:
            return dict(package=package, layout_evidence=proof, logical_package_paths=logical,
                        file_renames=physical, remapping=remap, import_edits=edits)
    return None


def _sample_edits(base, sources, site, operator):
    """Return the damaged closure and every ordered patch, including deleted package files."""
    file, _, _, plan, action, _ = site
    if action != "package_dependency":
        mutated, patch, _ = build_mutation(base, sources, site, operator)
        if action == "move_file_v2":
            return mutated, [(file, "edit", item) for item in patch]
        return mutated, [] if action == "move_file" else [(file,action,patch)]
    work = dict(sources)
    records = []
    grouped = defaultdict(list)
    for (name, start, end), replacement in sorted(plan["import_edits"].items(), reverse=True):
        patch = Patch(start, end, sources[name][start:end], replacement, operator, reason=OPERATORS[operator])
        grouped[name].append(patch)
        records.append((name,"edit",patch))
    for name, patches in grouped.items():
        work[name], _ = apply_patches(sources[name], patches)
    for name in sorted(plan["file_renames"]):
        original = work.pop(name)
        records.append((name,"delete_file",Patch(0,len(original),original,b"",operator,reason=OPERATORS[operator])))
    return work, records


def relative_move_site(base, sources, imports):
    """Find the first resolved relative import of a non-entry file in CP4 input order."""
    if not base["project_root"]:
        return None
    root = Path(base["project_root"])
    entry = next(iter(sources))
    for row in imports:
        if not row["resolved"] or not row["path"].startswith(("./", "../")):
            continue
        name = Path(row["target_path"]).relative_to(root).as_posix()
        if name == entry or name not in sources:
            continue
        destination = ".cp5_moved/" + Path(name).name
        target = root / destination
        if (destination in sources or target.exists() or target.is_symlink()
                or target.parent.is_symlink() or (target.parent.exists() and not target.parent.is_dir())):
            return None
        return name, 0, 0, destination, "move_file", "project_assembly"
    return None


def relative_move_v2_site(base, sources, imports, moved=None):
    """Keep the original move selection and rebase each outgoing relative import."""
    moved = moved or relative_move_site(base, sources, imports)
    if moved is None:
        return None
    name, _, _, destination, _, stage = moved
    root = Path(base["project_root"])
    raw = sources[name]
    patches = {}
    for row in imports:
        if Path(row["source_path"]) != root / name:
            continue
        if not row["resolved"] or not row["supported_literal"]:
            return None
        target = Path(row["target_path"]).relative_to(root).as_posix()
        target = destination if target == name else target
        if not row["path"].startswith(("./", "../")):
            if source_unit_name(destination, row["path"], base["remappings"]) != row["target_source_unit"]:
                return None
            continue
        path = posixpath.relpath(target, posixpath.dirname(destination))
        if not path.startswith(("./", "../")):
            path = "./" + path
        if source_unit_name(destination, path, base["remappings"]) != target:
            return None
        lo, hi = row["literal_start"] + 1, row["literal_end"] - 1
        quote = raw[lo-1:lo]
        if raw[lo:hi] != bytes.fromhex(row["literal_hex"]) or quote not in (b"'", b'"') or raw[hi:hi+1] != quote:
            raise ValueError("Moved source literal does not match the resolved import")
        replacement = path.encode("utf8").replace(b"\\", b"\\\\").replace(quote, b"\\" + quote)
        if (lo, hi) in patches and patches[lo, hi] != replacement:
            return None
        if replacement != raw[lo:hi]:
            patches[lo, hi] = replacement
    return (name, 0, 0, {"destination": destination, "paths": patches}, "move_file_v2", stage)


def mutation_sites(base, sources, layouts, imports, versions=None):
    """Choose one deterministic, byte-anchored site per applicable operator in a verified closure.

    Return operator -> (file, start, end, replacement, action, stage). The wrapper's replacement
    is materialized only for sampled units. Missing operators are recorded as not applicable.
    """
    from compile_repair.rules.environment import pragma_interval
    from compile_repair.toolchain.solc import version_tuple
    version = version_tuple(base["version"])
    entry = next(iter(sources))
    result = {}
    definitions = defaultdict(list)
    bases = []
    struct_names_free = all(_STRUCT_NAMES.isdisjoint(layout.words) for layout in layouts.values())
    def site(op, file, start, end, replacement, stage="solc", action="edit"):
        result.setdefault(op,(file,start,end,replacement,action,stage))

    for file, layout in layouts.items():
        w,t,raw = layout.words,layout.tokens,sources[file]
        string_offset = next(layout.string_contents(), None)
        if string_offset is not None:
            site("encoding", file, string_offset, string_offset, b"\xff")
        for first,name,opening,close in layout.definitions:
            bounds=layout.bounds(first,close)
            definitions[w[name]].append((file,bounds))
            if b"is" in w[name+1:opening]:
                idx=name+1+w[name+1:opening].index(b"is")+1
                # Ignore identifiers inside the base's constructor arguments.
                while idx<opening:
                    if t[idx][2]=="word":
                        bases.append(w[idx])
                    idx=layout.matches[idx]+1 if w[idx]==b"(" and idx in layout.matches else idx+1
            end=t[close][1]
            site("duplicate_definition",file,end,end,("copy",bounds))
            site("unbalanced_structure",file,t[close][0],end,b"")
            site("parser_error_other",file,t[name][0],t[name][1],b",")
            if w[name-1]==b"contract":
                if b"cp4StackDepth" not in w:
                    site("codegen_only",file,t[close][0],t[close][0],_STACK_FUNCTION)
                offset = t[close][0]
                if struct_names_free and "unimplemented_feature" not in result:
                    available = versions if versions is not None else _benchmark_versions()
                    if _struct_copy_allowed(base, sources, file, offset, available):
                        site("unimplemented_feature", file, offset, offset, _STRUCT_COPY)
        for first,name,param_end,body in layout.functions:
            if b"cp4AbsentParameter" not in w:
                site("docstring_error",file,t[first][0],t[first][0],b"\n/// @param cp4AbsentParameter benchmark\n")
            for k in range(param_end+1,body):
                if w[k] in (b"public",b"external",b"internal",b"private"):
                    site("syntax_error",file,t[k][0],t[k][1],b"")
                    break
            if version >= (0,5,0):
                owner=next((w[n] for _,n,o,c in layout.definitions if o<first<c), None)
                if owner and w[name]!=owner:
                    site("declaration_error",file,t[name][0],t[name][1],owner)
        for left,right in layout.conditions:
            if right>left+1:
                site("type_error_other",file,t[left][1],t[right][0],b"uint256(1)")
        for first,name,end in layout.events:
            if w.count(w[name])>1:
                lo,hi=layout.bounds(first,end)
                site("undeclared_identifier",file,lo,hi,b"")
        for _,sol,end in layout.pragmas:
            lo,hi=t[sol][1],t[end][0]
            site("unsupported_expression",file,lo,hi,b" ^cp4Unknown","environment_plan")
            site("unsupported_disjunction",file,lo,hi,b" 0.5.17 || 0.8.0","environment_plan")
            site("unterminated_pragma",file,t[end][0],t[end][1],b"","environment_plan")
            if w[end+1:end+2] in ([b"import"],[b"pragma"],[b"contract"],[b"interface"],[b"library"],[b"abstract"]):
                site("pragma_missing_semicolon_candidate",file,t[end][0],t[end][1],b"","environment_plan")
            if version >= (0,7,4):
                site("multiple_license_or_pragma",file,t[end][1],t[end][1],b"\npragma abicoder v1;\npragma abicoder v2;\n")
            if file!=entry and layouts[entry].pragmas and "closure_version_conflict" not in result:
                interval=pragma_interval([sources[entry]])
                pin=next((v for v in ("0.4.12","0.8.38") if interval and not interval[0]<=version_tuple(v)<interval[1]),None)
                if pin:
                    site("closure_version_conflict",file,lo,hi,b" "+pin.encode(),"environment_plan")
        if layout.imports:
            k=layout.imports[0]
            if file==entry or base["project_root"]:
                stage="project_assembly" if base["project_root"] else "solc"
                site("io_error",file,t[k][0],t[k][1],b'"file:cp4_nonexistent_dependency.sol"',stage)
    for name in bases:
        if len(definitions[name])==1:
            file,(lo,hi)=definitions[name][0]
            site("missing_base_contract",file,lo,hi,b"")
    if base["project_root"]:
        root=Path(base["project_root"])
        for imp in imports:
            if not imp["resolved"]:
                continue
            target=Path(imp["target_path"]).relative_to(root).as_posix()
            if target==entry or target not in sources:
                continue
            op="missing_relative_file" if imp["path"].startswith(("./","../")) else "unresolved_package_import"
            site(op,target,0,len(sources[target]),b"","project_assembly","delete_file")
        moved = relative_move_site(base, sources, imports)
        if moved is not None:
            result["missing_relative_file_moved"] = moved
            v2 = relative_move_v2_site(base, sources, imports, moved)
            if v2 is not None:
                result["missing_relative_file_moved_v2"] = v2
        package = _package_site(base, sources, imports)
        if package:
            result["unresolved_package_import"] = (entry, 0, 0, package, "package_dependency", "project_assembly")
    try:
        for data in sources.values():
            data.decode("utf8")
    except UnicodeDecodeError:
        pass
    else:
        site("standard_json_input",entry,0,len(sources[entry]),("wrap",),"input_format")
    return result


def build_mutation(base, sources, site, operator):
    """Apply the selected edit and return the resulting closure, exact patch and damage provenance."""
    file,lo,hi,replacement,action,stage=site
    raw=sources[file]
    if action in ("move_file", "move_file_v2"):
        paths = replacement["paths"] if action == "move_file_v2" else {}
        replacement = replacement["destination"] if action == "move_file_v2" else replacement
        if file == next(iter(sources)) or replacement != ".cp5_moved/" + Path(file).name or replacement in sources:
            raise ValueError("Invalid relative dependency move")
        mutated = dict(sources)
        patches = tuple(Patch(a, b, raw[a:b], paths[a, b], operator, reason=OPERATORS[operator])
                        for a, b in sorted(paths, reverse=True))
        mutated[replacement], damage = apply_patches(mutated.pop(file), patches)
        return mutated, patches if action == "move_file_v2" else None, damage
    if isinstance(replacement,tuple):
        if replacement[0]=="copy":
            a,b=replacement[1]
            replacement=b"\n"+raw[a:b]+b"\n"
        else:
            entries={name or "input.sol":{"content":data.decode("utf8")} for name,data in sources.items()}
            obj={"language":"Solidity","sources":entries,"settings":_settings_object(base["settings"])}
            replacement=json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode()
    patch=Patch(lo,hi,raw[lo:hi],replacement,operator,reason=OPERATORS[operator])
    data,damage=apply_patches(raw,[patch])
    mutated=dict(sources)
    if action=="delete_file":
        del mutated[file]
    else:
        mutated[file]=data
    return mutated,patch,damage


def classify_trigger(stage, target, result, primary, selected_labels):
    """Classify using the primary cause after all environment candidates and the independent selected probe."""
    if result.status == "success":
        return "resolved_by_environment"
    if target in ("missing_relative_file_moved", "missing_relative_file_moved_v2"):
        target = "missing_relative_file"
    if target in primary and (stage != "solc" or target in selected_labels):
        return "included"
    return "not_triggered"


def _materialize_closure(base, contents, store, directory):
    """Write only this sample's source copies and resolve its entry within the new directory."""
    if base["project_root"]:
        entry_name=Path(base["entry"]).relative_to(base["project_root"]).as_posix()
        for name,data in contents.items():
            store.write_bytes(directory+"/"+name,data)
        root=store.path/directory
        return root/entry_name,resolve_project(root,entry_name,base["remappings"])
    return store.write_bytes(directory+"/input.sol",contents[""]),None


def assess_mutation(base, operator, seed, sources, site, compilers, frozen_versions, output):
    """Construct, independently probe and classify one sample in a new external evidence directory."""
    from compile_repair.evaluation.report import classify_record, primary_causes
    from compile_repair.toolchain.project import compile_project
    from compile_repair.toolchain.solc import compile_file

    store=ArtifactStore(output)
    mutated, changes = _sample_edits(base, sources, site, operator)
    _, _, _, plan, action, stage = site
    entry, project = _materialize_closure(base, mutated, store, "damaged")
    edits = []
    for i, (name, kind, patch) in enumerate(changes):
        filename = "edit/replacement.bin" if len(changes) == 1 else "edit/{:04d}.bin".format(i)
        new_bytes = store.write_bytes(filename, patch.replacement)
        edits.append(dict(file=name, action=kind, start=patch.start, end=patch.end,
                          original_bytes_sha256=_digest(patch.expected), new_bytes_path=str(new_bytes),
                          new_bytes_sha256=_digest(patch.replacement), new_length=len(patch.replacement)))
    manifest = dict(operator=operator, target=operator, seed=seed, base_unit=base["unit_id"],
                    group=base["group"], split=base["split"], corpus=base["corpus"], series=base["series"],
                    truth_graph_sha256=base["graph_sha256"], version=base["version"], settings=base["settings"],
                    stage=stage, original_sha256={k:_digest(v) for k,v in sources.items()},
                    damaged_sha256={k:_digest(v) for k,v in mutated.items()})
    if action in ("move_file", "move_file_v2"):
        old = site[0]
        if action == "move_file_v2":
            manifest["edits"] = edits
            plan = plan["destination"]
        manifest.update(target="missing_relative_file", file_renames={old: plan},
                        move=dict(source=old, destination=plan, sha256=_digest(sources[old])))
    elif action == "package_dependency":
        manifest.update({k:plan[k] for k in ("package","layout_evidence","file_renames","logical_package_paths","remapping")})
        manifest["edits"] = edits
    else:
        manifest["edit"] = edits[0]
    store.write_json("mutation.json",manifest)
    selected_labels=[];selected=None;selected_first=None
    with store.journal("invocations.jsonl") as journal:
        if stage=="solc":
            if project and project.issues:
                selected_first="selected copy has unresolved project imports"
            else:
                compiler=compilers[base["version"]]
                compiled=(compile_project(project,compiler,settings=tuple(base["settings"])) if project else
                          compile_file(entry,compiler,settings=tuple(base["settings"])))
                selected=asdict(compiled);selected_first=compiled.error_first_line
                emit(journal,dict(kind="selected_solc",**selected))
                if compiled.timed_out:
                    raise RuntimeError("Selected-version probe timed out")
                if compiled.returncode!=0:
                    inputs=[{"path":f.path} for f in project.files] if project else [{"path":str(entry)}]
                    probe={"status":"unrepaired","reason":"selected_probe","inputs":inputs,
                           "attempts":[{"stage":"environment","version":base["version"],"solc":selected}]}
                    selected_labels=sorted({r["category"] for r in classify_record(probe)})
        result=environment_observation(base,entry,project,compilers,frozen_versions,store,journal,"environment")
    record=asdict(result);failures=classify_record(record)
    primary=primary_causes(record,failures)["categories"]
    outcome=classify_trigger(stage,operator,result,primary,selected_labels)
    result_path=store.path/"units/environment/result.json"
    first=None
    for attempt in result.attempts:
        first=(attempt.get("error_first_line") or (attempt.get("solc") or {}).get("error_first_line") or
               (attempt.get("slither") or {}).get("error_first_line"))
        if first:
            break
    if not first and failures:
        first=failures[0].get("reason") or failures[0].get("basis") or result.reason
    observation=dict(unit_id=base["unit_id"],operator=operator,seed=seed,corpus=base["corpus"],
        series=base["series"],group=base["group"],split=base["split"],outcome=outcome,stage=stage,
        selected_attempted=selected is not None,selected_categories=selected_labels,
        selected_returncode=selected["returncode"] if selected is not None else None,
        selected_first_line=selected_first,environment_categories=primary,
        environment_any_categories=sorted({f["category"] for f in failures}),environment_first_line=first,
        environment_status=result.status,environment_reason=result.reason,environment_version=result.selected_version,
        environment_solc_calls=sum("solc" in a for a in result.attempts),
        environment_slither_calls=sum(bool(a.get("slither")) for a in result.attempts),
        result_path=str(result_path),result_sha256=sha256(result_path),
        mutation_path=str(store.path/"mutation.json"),mutation_sha256=sha256(store.path/"mutation.json"),
        journal_sha256=sha256(store.path/"invocations.jsonl"))
    store.write_json("observation.json",observation)
    return observation


def _damaged_ranges(mapping):
    """Intervals in original coordinates, including insertion anchors and removed terminal bytes."""
    intervals=[]
    cursor=0
    for s in mapping.segments:
        if s.original_start is None:
            intervals.append((cursor,cursor))
            continue
        if cursor < s.original_start:
            intervals.append((cursor,s.original_start))
        if s.kind!="original":
            intervals.append((s.original_start,s.original_end))
        cursor=s.original_end
    if cursor<mapping.original_length:
        intervals.append((cursor,mapping.original_length))
    return intervals


def _near(interval, edits, regions):
    left,right=interval
    for lo,hi in edits:
        if left<=hi and lo<=right:
            return True
        for start,end in regions:
            if start<=left<=end and start<=lo<end:
                return True
    return False


def file_damage_import_spans(base, original, mutation):
    """Find incoming literal interiors in the verified truth closure of a file-level mutation."""
    if not base.get("project_root"):
        return {}
    operator = mutation["operator"]
    if operator in ("missing_relative_file_moved", "missing_relative_file_moved_v2"):
        targets = set(mutation["file_renames"])
    elif operator == "standard_json_input":
        targets = {next(iter(original))}
    elif operator in ("missing_relative_file", "unresolved_package_import"):
        edits = mutation.get("edits", [mutation.get("edit")])
        targets = {r["file"] for r in edits if r and r.get("action") == "delete_file"}
    else:
        return {}
    if not targets:
        return {}
    root = Path(base["project_root"])
    index = ProjectIndex(root, tuple(root / name for name in original))
    project = resolve_project(root, base["entry"], base.get("remappings", ()), index)
    if project.issues or {Path(f.path).relative_to(root).as_posix(): f.content for f in project.files} != original:
        raise ValueError("Import neighbourhood requires the intact truth closure")
    spans = defaultdict(set)
    for row in project.imports:
        target = Path(row["target_path"]).relative_to(root).as_posix()
        if target in targets and row["supported_literal"]:
            owner = Path(row["source_path"]).relative_to(root).as_posix()
            spans[owner].add((row["literal_start"] + 1, row["literal_end"] - 1))
    return dict(spans)


def _correspondence(original, damaged, repaired, damage_maps, repair_maps, file_import_spans=None):
    from compile_repair.core.provenance import compose_offsets
    result={};near=True;levels=[]
    for name in set(original)|set(damaged)|set(repaired)|set(damage_maps)|set(repair_maps):
        before,middle,after=(part.get(name,b"") for part in (original,damaged,repaired))
        first,second=damage_maps.get(name),repair_maps.get(name)
        if not first and not second:
            if before!=middle or middle!=after or ((name in original)!=(name in repaired)):
                raise ValueError("Missing source provenance: "+name)
            continue
        if first is None:
            if before!=middle:raise ValueError("Missing damage record: "+name)
            first=apply_patches(before,())[1]
        if second is None:
            if middle!=after:raise ValueError("Missing repair record: "+name)
            second=apply_patches(middle,())[1]
        segments=compose_offsets(before,middle,after,first,second)
        result[name]=(first,second,segments)
        levels.append(second.level)
        edits=_damaged_ranges(first)
        additions=[s for s in segments if s.original_start is None and any(
            r.original_start is None and r.new_start<s.new_end and s.new_start<r.new_end for r in second.segments)]
        if additions:
            regions=SourceLayout(before).top_regions()
            for span in additions:
                left=max((s.original_end for s in segments if s.original_end is not None and s.new_end<=span.new_start),default=0)
                right=min((s.original_start for s in segments if s.original_start is not None and s.new_start>=span.new_end),default=len(before))
                in_import = any(lo <= left <= right <= hi for lo, hi in (file_import_spans or {}).get(name, ()))
                near = near and (_near((left, right), edits, regions) or in_import)
    level="rewrite" if "rewrite" in levels else "additive" if "additive" in levels else "none"
    return result,near,level


def _identity(value):
    if isinstance(value,dict):
        return value.get("filename",""),tuple(value["key5"])
    return "",tuple(value)


def _nodes(graph):
    result={}
    for row in graph.get("nodes",[]):
        key=_identity(row)
        if key in result or len(key[1])!=5:
            raise ValueError("Invalid or duplicate graph node identity")
        result[key]=row
    return result


def _at_original(segments, offset):
    return next((s for s in segments if s.original_start is not None and s.original_start<=offset<s.original_end),None)


def _edges_and_calls(graph, keys, removed_functions=()):
    edges,calls=Counter(),Counter()
    for edge in graph.get("cfg_edges",[]):
        src,dst=_identity(edge["source"]),_identity(edge["target"])
        if src in keys and dst in keys:
            edges[(keys[src],keys[dst],edge["kind"])]+=1
    for call in graph.get("calls",[]):
        site=_identity(call["node"])
        callee=call.get("callee")
        if removed_functions and isinstance(callee, dict):
            destination=(callee.get("filename",""),callee.get("contract"),callee.get("function"))
            if destination in removed_functions:
                continue
        if site in keys:
            detail={k:v for k,v in call.items() if k!="node"}
            calls[(keys[site],json.dumps(detail,sort_keys=True,ensure_ascii=False))]+=1
    return edges,calls


def _multiset_score(left,right):
    matched=sum((left&right).values())
    union=sum((left|right).values())
    return {"truth":sum(left.values()),"repaired":sum(right.values()),"matched":matched,
            "ratio":matched/union if union else 1.0}


_IR_BYTECODE = re.compile(r"(?<=:= )(?P<prefix>0x)?(?P<hex>[0-9a-fA-F]{8,})(?=\((?:string|bytes)\)$)")
_METADATA_KEYS = {b"ipfs", b"bzzr0", b"bzzr1", b"experimental", b"solc"}


def _cbor_item(data, pos):
    """Read a definite-length CBOR header. Bounds also limit work on invalid input."""
    tag = data[pos]
    pos += 1
    length = tag & 31
    if length < 24:
        return tag >> 5, length, pos
    if length > 27:
        raise ValueError("Indefinite or reserved CBOR length")
    size = 1 << (length - 24)
    if pos + size > len(data):
        raise ValueError("Truncated CBOR length")
    return tag >> 5, int.from_bytes(data[pos:pos + size], "big"), pos + size


def _solc_metadata(data):
    """Recognize the complete Solidity trailer map, checking keys, types and lengths."""
    try:
        major, count, pos = _cbor_item(data, 0)
        if major != 5 or not 0 < count <= len(_METADATA_KEYS):
            return False
        keys = set()
        for _ in range(count):
            major, size, pos = _cbor_item(data, pos)
            key = data[pos:pos + size]
            if major != 3 or len(key) != size or key not in _METADATA_KEYS or key in keys:
                return False
            pos += size
            keys.add(key)
            major, size, pos = _cbor_item(data, pos)
            if key == b"experimental":
                if major != 7 or size not in (20, 21):
                    return False
                continue
            value = data[pos:pos + size]
            if len(value) != size:
                return False
            pos += size
            if key == b"solc":
                if major == 3:
                    if not value.decode("utf8"):
                        return False
                elif major != 2 or size != 3:
                    return False
            elif major != 2 or size != (34 if key == b"ipfs" else 32):
                return False
        return pos == len(data)
    except (IndexError, ValueError):
        return False


def _without_metadata(match):
    digits = match.group("hex")
    if len(digits) % 2:
        return match.group()
    size = int(digits[-4:], 16)
    start = len(digits) - 2 * (size + 2)
    if start <= 0 or not size or not _solc_metadata(bytes.fromhex(digits[start:-4])):
        return match.group()
    return (match.group("prefix") or "") + digits[:start]


def normalized_node_ir(operations):
    """Keep application literals intact. Slither emits a type() operation before embedded code."""
    if not any("SOLIDITY_CALL type()(" in op for op in operations):
        return operations, False
    result = []
    changed = False
    for op in operations:
        value = _IR_BYTECODE.sub(_without_metadata, op) if ":=" in op else op
        result.append(value)
        changed |= value != op
    return result, changed


def _comparison_graph(graph, names, normalize):
    """Map observed file identities, including call destinations, into truth coordinates."""
    def reference(value):
        if isinstance(value, dict) and "filename" in value:
            return dict(value, filename=names.get(value["filename"], value["filename"]))
        return value

    nodes = []
    changed = 0
    for row in graph.get("nodes", ()):
        node = reference(row)
        if normalize:
            ir, did_change = normalized_node_ir(row["ir"])
            if did_change:
                changed += 1
                node = dict(node, ir=ir)
        nodes.append(node)
    if not names:
        return dict(graph, nodes=nodes), changed
    edges = [dict(edge, source=reference(edge["source"]), target=reference(edge["target"]))
             for edge in graph.get("cfg_edges", ())]
    calls = [dict(call, node=reference(call["node"]), callee=reference(call["callee"]))
             for call in graph.get("calls", ())]
    mapped = dict(graph, nodes=nodes, cfg_edges=edges, calls=calls)
    if "declarations" in graph:
        mapped["declarations"] = [reference(row) for row in graph["declarations"]]
    return mapped, changed


_IR_COUNTER = re.compile(r"(?<![\w$])((?:TMP|REF|TUPLE)_[0-9]+)(?![\w$])")
_COUNTER_DEFINITION = re.compile(r"^((?:TMP|REF|TUPLE)_[0-9]+)(?:\(.*?\))? +(?:=|:=|->) ")
_SOURCE_COUNTER = re.compile(rb"(?:TMP|REF|TUPLE)_[0-9]+|switch_expr_[0-9]+_[0-9]+_[0-9]+(?:_[\w$]+)?")
_SOLIDITY_ESCAPE = re.compile(rb"\\(?:x([0-9a-fA-F]{2})|u([0-9a-fA-F]{4})|(\r\n|[\r\n])|(.))", re.S)
_SHORT_ESCAPES = {b"\\": b"\\", b'"': b'"', b"'": b"'", b"n": b"\n", b"r": b"\r",
                  b"t": b"\t", b"b": b"\b", b"f": b"\f", b"v": b"\v", b"0": b"\0"}


def _literal_bytes(spelling, prefix):
    """Decode Solidity literal bytes for counter collision detection."""
    raw = spelling[1:-1]
    if prefix == b"hex":
        return bytes.fromhex(raw.replace(b"_", b"").decode("ascii"))

    def unescape(match):
        hex_byte, codepoint, line_end, simple = match.groups()
        if hex_byte is not None:
            return bytes.fromhex(hex_byte.decode("ascii"))
        if codepoint is not None:
            return chr(int(codepoint, 16)).encode("utf8")
        if line_end is not None:
            return b""
        if simple not in _SHORT_ESCAPES or (simple == b"0" and raw[match.end():match.end()+1].isdigit()):
            raise ValueError("unverified_source_literal")
        return _SHORT_ESCAPES[simple]

    return _SOLIDITY_ESCAPE.sub(unescape, raw)


def _check_counter_names(source, protected):
    """Check Solidity words and decoded literals, including adjacent literal fragments."""
    prefix = None
    joined = bytearray()
    for _, _, kind, token in lexical_tokens(source):
        if kind == "word" and token in protected:
            raise ValueError("source_identifier_collision")
        if kind == "word" and token in (b"hex", b"unicode"):
            prefix = token
            continue
        if kind == "string":
            value = _literal_bytes(token, prefix)
            if protected.intersection(_SOURCE_COUNTER.findall(value)):
                raise ValueError("source_literal_collision")
            joined.extend(value)
        else:
            if token in (b"'", b'"'):
                raise ValueError("unverified_source_literal")
            if joined and protected.intersection(_SOURCE_COUNTER.findall(joined)):
                raise ValueError("source_literal_collision")
            joined.clear()
        prefix = None
    if joined and protected.intersection(_SOURCE_COUNTER.findall(joined)):
        raise ValueError("source_literal_collision")


def _outside_import_paths(source):
    """Retain every byte except the contents of quoted, supported import paths."""
    from compile_repair.toolchain.project import import_directives
    start = 0
    pieces = []
    for directive in import_directives(source):
        if directive["supported_literal"]:
            pieces.append(source[start:directive["literal_start"] + 1])
            start = directive["literal_end"] - 1
    return pieces + [source[start:]]



_YUL_SWITCH = re.compile(r"(?<![\w$])switch_expr_(\d+)_(\d+)_(\d+)(_[\w$]+)(?![\w$])")


def _switch_sites(evidence, graph_digest, sources):
    """Read source indices only from the original compiler stdout and Slither's recorded ASTs."""
    raw, attempt = evidence["combined_json"], evidence["result"]["attempts"][-1]
    solc, slither = attempt["solc"], attempt["slither"]
    if (solc["returncode"] != 0 or slither["d3"] is not True or slither["graph_sha256"] != graph_digest
            or _digest(raw) != solc["stdout_sha256"] or solc["compiler"]["sha256"] != slither["compiler_sha256"]):
        raise ValueError("switch_compilation_receipt_mismatch")
    data = json.loads(raw)
    project = slither["project"]
    root = Path(project["root"])
    if not root.is_absolute() or solc["cwd"] != str(root):
        raise ValueError("switch_source_root_mismatch")

    def relative(path):
        return (root / path).relative_to(root).as_posix()

    files = {relative(row["path"]): row["sha256"] for row in project["files"]}
    if len(files) != len(project["files"]) or files != {n:_digest(b) for n,b in sources.items()}:
        raise ValueError("switch_source_closure_mismatch")
    units = dict(project["source_units"])
    recorded = {relative(row["path"]):row["ast_sha256"] for row in slither["contract_coverage"]["asts"]}
    listed = data["sourceList"]
    if (len(set(listed)) != len(listed) or set(listed) != set(data["sources"])
            or set(listed) != set(units) or set(units.values()) != set(files)
            or len(set(units.values())) != len(units) or set(recorded) != set(files)):
        raise ValueError("switch_source_list_mismatch")
    sites = {}
    for index, logical in enumerate(listed):
        name = units[logical]
        tree = data["sources"][logical]["AST"]
        if _digest(json.dumps(tree, sort_keys=True).encode("utf8")) != recorded[name]:
            raise ValueError("switch_ast_digest_mismatch")
        stack = [tree]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                stack.extend(item.values())
                if item.get("nodeType") == "YulSwitch":
                    start, length, source_index = map(int, item["src"].split(":"))
                    span = sources[name][start:start + length]
                    site = (name,start,length,source_index)
                    if (index != source_index or start < 0 or length <= 0 or len(span) != length
                            or not re.match(rb"switch\b", span) or site in sites):
                        raise ValueError("switch_ast_src_mismatch")
                    sites[site] = _digest(span)
    return sites


def _map_graph_ir(graph, replace, selected=None):
    """Map IR and its textual call representation with the same node's source identity."""
    original = _nodes(graph)
    nodes = [dict(n, ir=[replace(n.get("filename", ""), op) for op in n["ir"]])
             if selected is None or _identity(n) in selected else n for n in graph["nodes"]]
    calls = []
    for call in graph.get("calls", ()):
        callee = call["callee"]
        if "text" in callee and (selected is None or _identity(call["node"]) in selected):
            name, key = _identity(call["node"])
            ops = original[(name,key)]["ir"]
            index = call.get("ir_index")
            if type(index) is not int or not 0 <= index < len(ops) or ops[index] != callee["text"]:
                raise ValueError("textual_call_disagrees_with_node_ir")
            callee = dict(callee, text=replace(name, callee["text"]))
        calls.append(dict(call, callee=callee))
    return dict(graph, nodes=nodes, calls=calls)


def _mapped_switch(name, original, repaired, maps, old, new, sites, physical):
    start, length, old_id = map(int, old.groups()[:3])
    mapped = start
    if name in maps:
        segment = _at_original(maps[name][2], start)
        if (segment is None or segment.kind not in ("original", "restored")
                or start + length > segment.original_end):
            raise ValueError("switch_span_not_preserved")
        mapped = segment.new_start + start - segment.original_start
    new_id = int(new.group(3))
    expected = "switch_expr_{}_{}_{}{}".format(mapped, length, new_id, old.group(4))
    canonical = "switch_expr_{}_{}_{}{}".format(start, length, old_id, old.group(4))
    if old.group() != canonical or new.group() != expected or not re.fullmatch(r"_[\w$]+_asm_[0-9]+", old.group(4)):
        raise ValueError("switch_location_or_operand_mismatch")
    span = original[name][start:start + length]
    if (len(span) != length or not re.match(rb"switch\b", span)
            or span != repaired[name][mapped:mapped + length]):
        raise ValueError("switch_source_bytes_mismatch")
    digest = _digest(span)
    if old_id != new_id and (sites is None or sites[0].get((name,start,length,old_id)) != digest
                             or sites[1].get((physical,mapped,length,new_id)) != digest):
        raise ValueError("switch_source_index_unverified")
    return start, mapped, length, digest


def _switch_proof(key, target, a, b, maps, sites, original, repaired, physical, kept):
    """Return the byte-range proof for a changed switch name, or check an unchanged offset."""
    name = key[0]
    if a.group() == b.group():
        if name in maps:
            start, length = int(a.group(1)), int(a.group(2))
            span = _at_original(maps[name][2], start)
            if (span is not None and span.new_start != span.original_start and start <= key[1][3] < start + length
                    and re.match(rb"switch\b", original[name][start:start + length])):
                raise ValueError("switch_location_or_operand_mismatch")
        return None
    start, mapped, length, digest = _mapped_switch(name, original, repaired, maps, a, b, sites, physical)
    if (not start <= key[1][3] < start + length or not mapped <= target[1][3] < mapped + length
            or (start != mapped and not kept)):
        raise ValueError("switch_location_or_operand_mismatch")
    return dict(file=name, repaired_file=physical, old=a.group(), new=b.group(),
                src_before=":".join(a.groups()[:3]), src_after=":".join(b.groups()[:3]), span_sha256=digest)


def _align_switches(truth, actual, positions, sites, original, repaired, names, maps, kept_positions):
    """Match source offsets through byte provenance and file indices through compiler witnesses."""
    left, right = _nodes(truth), _nodes(actual)
    forward, reverse, changes = {}, {}, {}
    defined, used = set(), set()
    for key, target in positions.items():
        name = key[0]
        physical = names.get(name, name)
        for old, new in zip(left[key]["ir"], right[target]["ir"]):
            if "switch_expr_" not in old and "switch_expr_" not in new:
                continue
            old_tokens = list(_YUL_SWITCH.finditer(old))
            new_tokens = list(_YUL_SWITCH.finditer(new))
            if len(old_tokens) != len(new_tokens):
                raise ValueError("switch_ir_token_count_mismatch")
            for a, b in zip(old_tokens, new_tokens):
                old_name, new_name = a.group(), b.group()
                if (forward.setdefault((name,old_name),new_name) != new_name or
                        reverse.setdefault((name,new_name),old_name) != old_name):
                    raise ValueError("switch_mapping_not_bijective")
                proof = _switch_proof(key, target, a, b, maps, sites, original, repaired, physical, key in kept_positions)
                if proof is None:
                    continue
                identity = name, old_name
                field = defined if a.start() == 0 and re.match(r"\([^)]*\) := ", old[a.end():]) else used
                field.add(identity)
                changes[identity] = proof
    if changes.keys() - (defined & used):
        raise ValueError("switch_definition_or_use_unverified")
    if changes:
        protected = {row[k].encode("ascii") for row in changes.values() for k in ("old","new")}
        protected.update(b"switch_expr_" + row[k].replace(":", "_").encode("ascii")
                         for row in changes.values() for k in ("src_before","src_after"))
        _guard_counter_sources(original, repaired, protected, imports_only=positions is not kept_positions)
        def replace(name, text):
            return _YUL_SWITCH.sub(lambda m: reverse[(name,m.group())], text)
        actual = _map_graph_ir(actual, replace, set(positions.values()))
    return actual, [changes[key] for key in sorted(changes)]


def _guard_counter_sources(original, repaired, protected, imports_only=True):
    if imports_only and original.keys() != repaired.keys():
        raise ValueError("migration_source_set_differ")
    for name, before in (original.items() if imports_only else ()):
        after = repaired[name]
        if before != after and _outside_import_paths(before) != _outside_import_paths(after):
            raise ValueError("migration_changed_non_import_bytes")
    for source in set(original.values()) | set(repaired.values()):
        _check_counter_names(source, protected)


_GENERATED_NAME = re.compile(r"(?<![\w$])((?:TMP|REF|TUPLE)_[0-9]+|switch_expr_\d+_\d+_\d+_[\w$]+)(?![\w$])")
_NodeNames = namedtuple("_NodeNames", "pairs definitions invalid_switches proofs")


_REFERENCE_BINDING = re.compile(r"^(REF_[0-9]+)(?:\(.*\))? -> (.+)$")
_DELETE_REFERENCE = re.compile(r"^(?:REF|TMP)_[0-9]+ = delete (REF_[0-9]+) *$")


def _bound_reference_write(op, name, instructions, index):
    """Only classify writes with a preceding local binding and, for delete, a matching selector."""
    array = name.startswith("REF_") and re.fullmatch(r"REF_[0-9]+\(.+\) = \[.*\]", op)
    deletion = _DELETE_REFERENCE.fullmatch(op)
    if not array and not deletion:
        return False
    bound = False
    selectors = []
    for previous in instructions[:index]:
        ref = _REFERENCE_BINDING.fullmatch(previous)
        if ref and ref[1] == name:
            bound = True
        elif name.startswith("TMP_"):
            prior = _COUNTER_DEFINITION.match(previous)
            if prior and prior[1] == name and not _DELETE_REFERENCE.fullmatch(previous):
                bound = True
        if deletion and ref and ref[1] == deletion[1]:
            selectors.append(bound and ref[2].startswith((name+"[", name+".")))
    return bound if array else selectors == [True]


def _ordinary_definition(op, instructions=(), index=0):
    """Identify a binding; an annotated REF lvalue writes through an existing reference."""
    counter = _COUNTER_DEFINITION.match(op)
    if counter:
        if counter[1].startswith("REF_") and "(->" in counter[0]:
            return None
        if _bound_reference_write(op, counter[1], instructions, index):
            return None
        return counter[1]
    switch = _YUL_SWITCH.match(op)
    if switch and re.match(r"\([^)]*\) := ", op[switch.end():]):
        return switch[0]
    return None


def _ordinary_node_names(key, target, old, new, maps, sites, original, repaired):
    if old["node_type"] != new["node_type"] or len(old["ir"]) != len(new["ir"]):
        return None
    pairs, definitions, invalid, proofs = set(), [], set(), {}
    for i, (left, right) in enumerate(zip(old["ir"], new["ir"])):
        a, b = _GENERATED_NAME.split(left), _GENERATED_NAME.split(right)
        if a[::2] != b[::2]:
            return None
        old_def = _ordinary_definition(left, old["ir"], i)
        new_def = _ordinary_definition(right, new["ir"], i)
        for index, (ltoken, rtoken) in enumerate(zip(a[1::2], b[1::2])):
            lscope = key[0] if ltoken.startswith("switch_expr_") else None
            rscope = key[0] if rtoken.startswith("switch_expr_") else None
            lname, rname = (lscope, ltoken), (rscope, rtoken)
            pairs.add((lname, rname))
            if index == 0 and old_def == ltoken:
                peer = rname if new_def == rtoken and ltoken.partition("_")[0] == rtoken.partition("_")[0] else None
                definitions.append((lname, peer))
            if lscope is None:
                continue
            x, y = _YUL_SWITCH.fullmatch(ltoken), _YUL_SWITCH.fullmatch(rtoken)
            if not x or not y:
                invalid.add(lname)
                continue
            try:
                proof = _switch_proof(key, target, x, y, maps, sites, original, repaired, key[0], True)
            except ValueError:
                invalid.add(lname)
            else:
                if proof:
                    proofs[lname] = proof
    return _NodeNames(pairs, definitions, invalid, proofs)


def _definition_anchors(nodes):
    """Count definition occurrences (including repeats within one node), independent of graph order."""
    definitions = defaultdict(list)
    disputed = set()
    for node in nodes.values():
        disputed.update(node.invalid_switches)
        for name, image in node.definitions:
            definitions[name].append(image)
    anchors, origins = {}, defaultdict(set)
    for name, peers in definitions.items():
        if len(peers) != 1 or peers[0] is None:
            disputed.add(name)
        else:
            anchors[name] = peers[0]
            origins[peers[0]].add(name)
    for peers in origins.values():
        if len(peers) > 1:
            disputed.update(peers)
    return {a:b for a,b in anchors.items() if a not in disputed}, disputed, set(origins)


def _ordinary_correspondence(truth, actual, positions, maps, sites, original, repaired, counts):
    expected, observed = _nodes(truth), _nodes(actual)
    nodes, protected, excluded_defs = {}, set(), set()
    for key, target in positions.items():
        old = expected[key]
        node = _ordinary_node_names(key, target, old, observed[target], maps, sites, original, repaired)
        if node is None:
            counts["structural"] += 1
            for i, op in enumerate(old["ir"]):
                token = _ordinary_definition(op, old["ir"], i)
                if token:
                    excluded_defs.add((key[0] if token.startswith("switch_expr_") else None, token))
            continue
        nodes[key] = node
        for a, b in node.pairs:
            if a != b:
                for scope, token in (a, b):
                    protected.add(token.encode("ascii"))
                    if scope is not None:
                        protected.add("_".join(token.split("_")[:5]).encode("ascii"))
    counts["candidate"] = len(nodes)
    if protected:
        _guard_counter_sources(original, repaired, protected, imports_only=False)
    anchors, disputed, images = _definition_anchors(nodes)
    equal, switches = set(), {}
    for key, node in nodes.items():
        if any(a in disputed for a, b in node.pairs):
            counts["disputed"] += 1
        if any(a != b and a in excluded_defs and a not in anchors and a not in disputed for a, b in node.pairs):
            counts["unanchored_shift"] += 1
        if all(a not in disputed and (anchors[a] == b if a in anchors else a == b and b not in images)
               for a, b in node.pairs):
            equal.add(key)
        switches.update((a, proof) for a, proof in node.proofs.items() if a in anchors and proof["new"] == anchors[a][1])
    counts["name_mismatch"] = len(nodes) - len(equal)
    renamed = {a[1]:b[1] for a,b in anchors.items() if a[0] is None and a != b}
    if renamed or switches:
        reverse = {b:a[1] for a,b in anchors.items() if a != b}
        def replace(name, op):
            def token(match):
                value = match.group()
                return reverse.get((name if value.startswith("switch_expr_") else None, value), value)
            return _GENERATED_NAME.sub(token, op)
        actual = _map_graph_ir(actual, replace, {positions[key] for key in equal})
    return actual, renamed, [switches[key] for key in sorted(switches)], equal


def _counter_correspondence(expected, observed, positions):
    """Derive one bijection from aligned IR instructions, including unchanged names and repeated uses."""
    forward, reverse, defined = {}, {}, set()
    for key, target in positions.items():
        old, new = expected[key], observed[target]
        facts = dict(old, key5=list(target[1]), ir=[])
        if "filename" in old:
            facts["filename"] = target[0]
        if facts != dict(new, ir=[]):
            raise ValueError("node_facts_differ")
        if len(old["ir"]) != len(new["ir"]):
            raise ValueError("ir_instruction_count_differ")
        for left, right in zip(old["ir"], new["ir"]):
            a, b = _IR_COUNTER.split(left), _IR_COUNTER.split(right)
            if a[::2] != b[::2]:
                raise ValueError("ir_operation_type_or_operand_differ")
            for name, other in zip(a[1::2], b[1::2]):
                if name.partition("_")[0] != other.partition("_")[0]:
                    raise ValueError("counter_family_differ")
                if forward.setdefault(name, other) != other or reverse.setdefault(other, name) != name:
                    raise ValueError("counter_mapping_not_bijective")
            definition = _COUNTER_DEFINITION.match(left)
            if definition:
                defined.add(definition.group(1))
    changes = {name: other for name, other in forward.items() if name != other}
    if not changes.keys() <= defined:
        raise ValueError("counter_definition_unverified")
    return changes, reverse


def _migration_relations(graph, positions):
    """Compare complete declarations, CFG and calls with endpoint identity and multiplicity."""
    def endpoint(ref):
        filename, key = positions[_identity(ref)]
        return dict(ref if isinstance(ref, dict) else {}, filename=filename, key5=list(key))

    nodes = _nodes(graph)
    for call in graph.get("calls", ()):
        if "text" in call["callee"]:
            ops = nodes[_identity(call["node"])]["ir"]
            index = call.get("ir_index")
            if type(index) is not int or not 0 <= index < len(ops) or ops[index] != call["callee"]["text"]:
                raise ValueError("textual_call_disagrees_with_node_ir")

    def multiset(records):
        return Counter(json.dumps(row, sort_keys=True, ensure_ascii=False) for row in records)

    edges = (dict(edge, source=endpoint(edge["source"]), target=endpoint(edge["target"]))
             for edge in graph.get("cfg_edges", ()))
    calls = (dict(call, node=endpoint(call["node"])) for call in graph.get("calls", ()))
    return multiset(graph.get("declarations", ())), multiset(edges), multiset(calls)


def _verified_migration(truth, actual, positions, original, repaired):
    expected, observed = _nodes(truth), _nodes(actual)
    if (set(positions) != set(expected) or len(positions) != len(observed)
            or set(positions.values()) != set(observed)):
        raise ValueError("node_correspondence_incomplete")
    ignored = {"nodes", "declarations", "cfg_edges", "calls"}
    if {k:v for k,v in truth.items() if k not in ignored} != {k:v for k,v in actual.items() if k not in ignored}:
        raise ValueError("graph_metadata_differ")
    changes, reverse = _counter_correspondence(expected, observed, positions)
    if changes:
        protected = {name.encode("ascii") for pair in changes.items() for name in pair}
        _guard_counter_sources(original, repaired, protected)
        actual = _map_graph_ir(actual, lambda name, text: _IR_COUNTER.sub(lambda m: reverse[m.group()], text))
    identity = {key:key for key in observed}
    if _migration_relations(truth, positions) != _migration_relations(actual, identity):
        raise ValueError("declarations_cfg_or_calls_differ")
    return actual, {"status": "verified" if changes else "identical", "nodes": len(expected),
                    "counter_count": len(reverse), "renamed": changes,
                    "cfg_edges": len(truth.get("cfg_edges", ())), "calls": len(truth.get("calls", ()))}


def _single_file_wrapper_graph(graph, filename):
    """Translate the project graph's one proven filename into the standalone representation."""
    def local(row):
        if not isinstance(row, dict) or row.get("filename") != filename:
            raise ValueError("wrapper_source_identity_differ")
        return {k: v for k, v in row.items() if k != "filename"}

    def endpoint(row):
        ref = local(row)
        if set(ref) != {"key5"}:
            raise ValueError("wrapper_endpoint_shape_differ")
        return ref["key5"]

    def callee(row):
        if "function" in row or "filename" in row:
            return local(row)
        return row

    return dict(graph, schema="compile-repair-graph-v1",
                nodes=[local(row) for row in graph["nodes"]],
                declarations=[local(row) for row in graph["declarations"]],
                cfg_edges=[dict(row, source=endpoint(row["source"]), target=endpoint(row["target"]))
                           for row in graph["cfg_edges"]],
                calls=[dict(row, node=endpoint(row["node"]), callee=callee(row["callee"]))
                       for row in graph["calls"]])


def score_graphs(truth, actual, original, damaged, repaired, damage_maps, repair_maps, solc_returncode, d3,
                 file_renames=None, normalize_creation_code=True, migration_compilations=None,
                 file_import_spans=None, single_file_wrapper=False):
    """Score actual graph facts under verified damage and repair provenance, without running tools.

    Source maps use project-relative names (the empty key for a single-file graph).
    Kept membership is based on the original node start. Edges and calls retain their
    multiplicities. Empty comparisons have ratio one; compilation and extra nodes are
    independently reported, so an absent result can never pass as an exact repair.
    """
    renames = file_renames or {}
    if any(old not in original or new not in repaired for old, new in renames.items()):
        raise ValueError("Rename must refer to existing original and repaired files")
    reverse = {new: old for old, new in renames.items()}
    aligned = {reverse.get(name, name): data for name, data in repaired.items()}
    if len(reverse) != len(renames) or len(aligned) != len(repaired):
        raise ValueError("Ambiguous scoring file rename")
    witness_input = None
    if migration_compilations is not None and actual is not None:
        def graph_digest(graph):
            return _digest((json.dumps(graph, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode("utf8"))
        witness_input = [(migration_compilations.get(side), graph_digest(g), files)
                         for side,g,files in (("truth",truth,original),("repaired",actual,repaired))]
    physical_actual = actual
    repaired = aligned
    truth, changed_truth = _comparison_graph(truth, {}, normalize_creation_code)
    changed_actual = 0
    if actual is not None:
        actual, changed_actual = _comparison_graph(actual, reverse, normalize_creation_code)
    maps,near,level=_correspondence(original,damaged,repaired,damage_maps,repair_maps,file_import_spans)
    normalization = {"metadata_normalized": bool(changed_truth or changed_actual),
                     "normalized_nodes": {"truth": changed_truth, "repaired": changed_actual}}
    compiled = solc_returncode == 0 and d3 is True
    positions = {} if renames and actual is not None else None
    kept_positions = {}
    raw = _score_facts(truth, actual, original, repaired, maps, near, level, compiled, normalization,
                       positions, kept_positions)
    counts = dict(candidate=0, structural=0, name_mismatch=0, disputed=0, unanchored_shift=0)
    def result(score, status, reason, changes=None, switches=()):
        count = len(changes or {}) + len(switches)
        proof = dict(status=status, reason=reason, renamed_count=count, renamed=changes or {})
        if not renames:
            proof["nodes"] = counts
        if switches:
            proof["yul_switches"] = switches
        return dict(score, raw=raw, counter_correspondence=proof)

    if actual is None:
        return result(raw, "rejected", "missing_repaired_graph")
    try:
        sites = None
        if witness_input is not None:
            compilers = [data["result"]["attempts"][-1]["solc"] for data, _, _ in witness_input]
            if compilers[0]["compiler"] != compilers[1]["compiler"] or compilers[0]["settings"] != compilers[1]["settings"]:
                raise ValueError("switch_compiler_or_settings_differ")
            sites = [_switch_sites(data, digest, files) for data,digest,files in witness_input]
        if not renames:
            graph, changes, switches, equal = _ordinary_correspondence(
                truth, actual, kept_positions, maps, sites, original, repaired, counts)
            if not changes and not switches and not counts["name_mismatch"]:
                return result(raw, "identical", "no_verified_renames")
            corrected = _score_facts(truth, graph, original, repaired, maps, near, level, compiled, normalization,
                                     equal_kept_positions=equal)
            if not changes and not switches:
                return result(corrected, "identical", "no_verified_renames")
            status = "partial" if counts["name_mismatch"] else "verified"
            return result(corrected, status, "aligned_generated_names", changes, switches)
        kept_graph, switches = _align_switches(truth, actual, kept_positions, sites, original, repaired,
                                             renames, maps, kept_positions)
        changes, reverse_names = _counter_correspondence(_nodes(truth), _nodes(kept_graph), kept_positions)
        if changes:
            protected = {name.encode("ascii") for pair in changes.items() for name in pair}
            _guard_counter_sources(original, repaired, protected, imports_only=False)
            kept_graph = _map_graph_ir(kept_graph, lambda name, text: _IR_COUNTER.sub(
                lambda m: reverse_names[m.group()], text), set(kept_positions.values()))
        if changes or switches:
            corrected = _score_facts(truth, kept_graph, original, repaired, maps, near, level, compiled, normalization)
            kept_score = result(corrected, "verified", "aligned_generated_names", changes, switches)
        else:
            kept_score = result(raw, "identical", "no_generated_name_changes")
    except (ValueError, KeyError, TypeError, IndexError) as error:
        kept_score = result(raw, "rejected", str(error))
    if positions is None:
        return kept_score
    try:
        if witness_input is not None and sites is None:
            raise ValueError(kept_score["counter_correspondence"]["reason"])
        actual, switches = _align_switches(truth, actual, positions, sites, original, repaired,
                                           renames, maps, kept_positions)
        previous_wrapper_score = None
        if single_file_wrapper:
            if not (set(original) == set(repaired) == {""} and set(renames) == {""}
                    and renames[""] and original[""] == repaired[""]
                    and truth.get("schema") == "compile-repair-graph-v1"
                    and actual.get("schema") == "compile-repair-project-graph-v1"):
                raise ValueError("wrapper_source_identity_differ")
            # Validate the physical names before the normal rename map can collapse them.
            converted = _single_file_wrapper_graph(physical_actual, renames[""])
            actual, _ = _comparison_graph(converted, {}, normalize_creation_code)
            previous_wrapper_score = dict(kept_score, exact=False, raw_migration_score=raw,
                migration_counters={"status": "rejected", "reason": "graph_metadata_differ"})
        verified, proof = _verified_migration(truth, actual, positions, original, repaired)
        if previous_wrapper_score is not None:
            proof["single_file_wrapper"] = {"filename": renames[""], "sha256": _digest(original[""])}
        if switches:
            proof.update(status="verified", yul_switches=switches)
    except (ValueError, KeyError, TypeError, IndexError) as error:
        return dict(kept_score, exact=False, raw_migration_score=raw,
                    migration_counters={"status": "rejected", "reason": str(error)})
    corrected = raw
    if proof["renamed"] or switches:
        corrected = _score_facts(truth, verified, original, repaired, maps, near, level, compiled, normalization)
    score = dict(corrected, raw=raw, raw_migration_score=raw, migration_counters=proof,
                 counter_correspondence=kept_score["counter_correspondence"])
    if previous_wrapper_score is not None:
        score["previous_wrapper_score"] = previous_wrapper_score
    return score


def _score_facts(truth, actual, original, repaired, maps, near, level, compiled, normalization,
                 positions=None, kept_positions=None, equal_kept_positions=None):
    expected,observed=_nodes(truth),_nodes(actual or {})
    old_kept,new_kept={},{}
    removed = set()
    live_functions, unmapped_functions = set(), set()
    matched=set();affected=deleted=lost=missing_kept=equal_kept=0
    for identity,row in expected.items():
        file,key=identity;offset=key[3]
        if file not in original or not 0<=offset<=len(original[file]):
            raise ValueError("Truth graph offset outside source")
        changed=False;can_recover=True;target=offset
        if file in maps:
            first,_,composed=maps[file]
            if offset==len(original[file]):
                if row["length"]!=0:raise ValueError("Nonempty truth node begins at EOF")
                target=len(repaired.get(file,b""))
            else:
                before=_at_original(first.segments,offset)
                changed=before is None or before.kind!="original"
                deleted+=int(before is None)
                span=_at_original(composed,offset)
                target=span.new_start+offset-span.original_start if span is not None else None
                can_recover=span is not None and span.kind in ("original","restored")
        mapped=(file,key[:3]+(target,)+key[4:])
        byte_survives = target is not None and file in repaired
        function = (file, key[0], key[1])
        (live_functions if byte_survives else unmapped_functions).add(function)
        present=mapped in observed and byte_survives
        same=present and all(row[k]==observed[mapped][k] for k in ("node_type","ir"))
        if present:
            matched.add(mapped)
            if positions is not None:
                positions[identity] = mapped
        if changed:
            affected+=1
            lost+=int(not (same and can_recover))
        else:
            # Missing expected keys still contribute to the truth edge/call denominator.
            old_kept[identity]=mapped if present else ("absent",identity)
            if not byte_survives:
                removed.add(identity)
            if present and kept_positions is not None:
                kept_positions[identity] = mapped
            if present:new_kept[mapped]=mapped
            else:missing_kept+=1
            equal_kept += int(same if equal_kept_positions is None else identity in equal_kept_positions)
    extra=set(observed)-matched
    only_added=True
    for file,key in extra:
        offset=key[3];length=observed[(file,key)]["length"]
        if file not in repaired or file not in maps or not 0<=offset<=offset+length<=len(repaired[file]):
            only_added=False;continue
        second=maps[file][1]
        if not length:
            offset=max(0,min(offset,len(repaired[file])-1));length=1
        parts=[s for s in second.segments if s.new_start<offset+length and offset<s.new_end]
        only_added=only_added and bool(parts) and all(s.original_start is None for s in parts)
    def retention(keys, removed_functions=()):
        e1,c1 = _edges_and_calls(truth, keys, removed_functions)
        e2,c2 = _edges_and_calls(actual or {}, new_kept, removed_functions)
        count = len(keys)
        return {"kept":{"units":count, "equal":equal_kept, "ratio":equal_kept/count if count else 1.0},
                "cfg_edges":_multiset_score(e1,e2), "calls":_multiset_score(c1,c2)}

    main = retention(old_kept)
    # Resolved callees are functions. Textual calls are facts of their call-site node.
    removed_functions = unmapped_functions - live_functions
    surviving = (retention({k:v for k,v in old_kept.items() if k not in removed}, removed_functions)
                 if removed or removed_functions else main)
    return {"compiled":compiled, **main, "surviving":surviving, "removed_by_repair":len(removed),
            **normalization,"affected_by_damage":affected,"affected_by_deletion":deleted,
            "lost":lost,"missing_kept":missing_kept,"added":len(extra),"added_only_in_repair_bytes":only_added,
            "added_bytes_near_damage":near,"change_level":level,
            "exact":bool(compiled and actual is not None and equal_kept==len(old_kept) and not removed and not lost
                         and not extra and near and main["cfg_edges"]["ratio"]==1 and main["calls"]["ratio"]==1)}

def benchmark_entry(catalog, unit_id, operator, output, seed=20261122):
    """Run one control or one of the compiler/input operators on a catalogued base in a new store."""
    import gzip
    from compile_repair.toolchain.slither import check_profile
    from compile_repair.toolchain.solc import load_trusted_compilers
    opener=gzip.open if Path(catalog).suffix==".gz" else open
    with opener(catalog,"rt",encoding="utf8") as fp:
        base=next((r for r in (json.loads(line) for line in fp) if r["unit_id"]==unit_id),None)
    if base is None:
        raise ValueError("Unknown benchmark unit: "+unit_id)
    if operator!="control" and operator not in OPERATORS:
        raise ValueError("No live source operator for "+operator)
    check_profile("production")
    compilers,versions,_=load_trusted_compilers()
    if operator=="control":
        store=ArtifactStore(output)
        with store.journal("invocations.jsonl") as journal:
            result=control_observation(base,compilers,versions,store,journal)
        store.write_json("control.json",result)
        return {"status":"complete" if result["passed"] else "stopped","summary":result}
    sources=base_contents(base)
    layouts={n:SourceLayout(data) for n,data in sources.items()}
    imports=(json.loads(Path(base["result"]["result_path"]).with_name("project.json").read_bytes())["imports"]
             if base["project_root"] else [])
    sites=mutation_sites(base,sources,layouts,imports)
    if operator in sites:
        result=assess_mutation(base,operator,seed,sources,sites[operator],compilers,versions,output)
    else:
        result={"outcome":"not_applicable","unit_id":unit_id,"operator":operator,"reason":"no qualifying site: "+OPERATORS[operator]}
        ArtifactStore(output).write_json("observation.json",result)
    return {"status":"complete","summary":result}


def score_request(request_path, output):
    """Score checked files and recorded core edits from JSON; write one exclusive score receipt."""
    spec=json.loads(Path(request_path).read_bytes())
    def content(ref):
        if ref is None:
            return None
        raw=Path(ref["path"]).read_bytes()
        if _digest(raw)!=ref["sha256"]:
            raise ValueError("Score input SHA256 mismatch: "+ref["path"])
        return raw

    def decoded(value):
        if value.get("encoding")!="hex":
            raise ValueError("Expected a hexadecimal byte record")
        return bytes.fromhex(value["data"])

    def replay(before,after,changes):
        patches=[Patch(c["start"],c["end"],decoded(c["old"]),decoded(c["new"]),c["step"],
                       c.get("round",1),c.get("reason","")) for c in changes]
        result,record=apply_patches(before,patches)
        if result!=after:
            raise ValueError("Score edits do not explain the supplied bytes")
        return record

    original,damaged,repaired,first,second={},{},{},{},{}
    names=set()
    for row in spec["files"]:
        n=row["name"]
        if n in names:
            raise ValueError("Duplicate score source: "+n)
        names.add(n)
        for part,files in (("original",original),("damaged",damaged),("repaired",repaired)):
            raw=content(row.get(part))
            if raw is not None:
                name = spec.get("file_renames", {}).get(n, n) if part == "repaired" else n
                if name in files:
                    raise ValueError("Duplicate physical source in score request: " + name)
                files[name] = raw
        if row.get("damage_changes"):
            first[n]=replay(original.get(n,b""),damaged.get(n,b""),row["damage_changes"])
        if row.get("repair_changes"):
            second[n]=replay(damaged.get(n,b""),repaired.get(spec.get("file_renames", {}).get(n,n),b""),row["repair_changes"])
    truth=json.loads(content(spec["truth_graph"]))
    candidate=content(spec.get("repaired_graph"))
    actual=json.loads(candidate) if candidate is not None else None
    witnesses = spec.get("migration_compilations")
    if witnesses is not None:
        witnesses = {side: {"combined_json":content(ref["combined_json"]), "result":json.loads(content(ref["result"]))}
                     for side,ref in witnesses.items()}
    file_damage = spec.get("file_damage")
    spans = file_damage_import_spans(file_damage["base"], original, file_damage["mutation"]) if file_damage else None
    score=score_graphs(truth,actual,original,damaged,repaired,first,second,spec["solc_returncode"],spec["d3"],
                       migration_compilations=witnesses, file_import_spans=spans,
                       single_file_wrapper=bool(file_damage and file_damage["mutation"]["operator"] == "standard_json_input"
                                                and not file_damage["base"].get("project_root") and "" in spec.get("file_renames", {})),
                       file_renames=spec.get("file_renames"),normalize_creation_code=spec.get("normalize_creation_code",True))
    ArtifactStore(output).write_json("score.json",score)
    return {"status":"complete","summary":score}


def dependency_repair_observation(base, mutation, original, damaged, damage_maps, damaged_root,
                                  compilers, frozen_versions, offline_index, policy, output, dependency_limit=None):
    """Run ordinary CP5 repair on the damaged inputs, then score against separately checked truth."""
    store = ArtifactStore(output)
    entry_name = next(iter(original))
    damaged_root = Path(damaged_root)
    for name, data in damaged.items():
        if (damaged_root / (name or "input.sol")).read_bytes() != data:
            raise ValueError("Damaged input differs from benchmark receipt")
    move_operator = mutation["operator"] in ("missing_relative_file_moved", "missing_relative_file_moved_v2")
    moved = mutation.get("file_renames", {}) if move_operator else {}
    for old, new in moved.items():
        mapped = damage_maps.get(old)
        v2 = mutation["operator"] == "missing_relative_file_moved_v2"
        expected = mapped.result_sha256 if v2 and mapped is not None else _digest(original[old])
        if (old in damaged or new in original or new not in damaged or _digest(damaged[new]) != expected
                or (damaged_root / old).exists() or (damaged_root / old).is_symlink()):
            raise ValueError("Moved dependency differs from the recorded physical move")
        if v2 and mapped is not None:
            verify_provenance(original[old], damaged[new], mapped)
    entry = damaged_root / (entry_name or "input.sol")
    regression = "mando" if base["corpus"] == "MANDO" else None
    raw = damaged[entry_name]
    known = mando_known_version(raw, frozen_versions)[0] if regression else None
    project = resolve_project(damaged_root, entry, base["remappings"]) if base["project_root"] else None
    sources = project.files if project else (SourceFile(str(entry), _digest(raw), raw, base["kind"]),)
    unit = CompilationUnit(base["unit_id"], sources, known, regression)
    with store.journal("invocations.jsonl") as journal:
        result = repair_unit(unit, compilers, store, journal, project=project, offline_index=offline_index,
                             dependency_policy=policy, dependency_limit=dependency_limit)
    report = score_dependency_repair(base, mutation, original, damaged, damage_maps, store.path, result,
                                     policy, dependency_limit)
    store.write_json("evaluation.json", report)
    return report


def score_dependency_repair(base, mutation, original, damaged, damage_maps, directory, result, policy,
                            dependency_limit, file_level=True):
    """Score a completed repair from its actual receipts, including sealed earlier observations."""
    directory = Path(directory)
    entry_name = next(iter(original))
    move_operator = mutation["operator"] in ("missing_relative_file_moved", "missing_relative_file_moved_v2")
    moved = mutation.get("file_renames", {}) if move_operator else {}
    logical_damage = dict(damaged)
    for old, new in moved.items():
        logical_damage[old] = logical_damage.pop(new)
    unit_dir = directory / "units" / result.unit_id
    step_path = unit_dir / "repair_steps.json"
    steps = json.loads(step_path.read_bytes()) if step_path.is_file() else []
    accepted = [s for s in steps if s.get("accepted")]
    receipt = directory / accepted[-1]["receipt"] if accepted else unit_dir / "result.json"
    project_file = receipt.parent / "project.json"
    layout = json.loads(project_file.read_bytes()) if project_file.is_file() else None
    released = {}
    for step in accepted:
        released.update(step.get("releases", {}))
    final, repair_maps, renames = dict(damaged), {}, dict(moved)
    if accepted:
        if layout is None:
            raise ValueError("CP5 candidate is missing its project receipt")
        for source in result.inputs:
            name = Path(source["path"]).relative_to(layout["root"]).as_posix()
            raw = Path(source["path"]).read_bytes()
            if _digest(raw) != source["sha256"]:
                raise ValueError("Stored candidate source changed")
            final[name] = raw
            proof = result.provenance[source["path"]]
            if proof.changes:
                repair_maps[name] = proof
        for old, logical in mutation.get("logical_package_paths", {}).items():
            for package, release in released.items():
                if not logical.startswith(package + "/"):
                    continue
                new = ".compile_repair/deps/" + package + "@" + release["version"] + logical[len(package):]
                if new in final:
                    renames[old] = new
                    repair_maps[old] = repair_maps.pop(new)
        if mutation["operator"] == "standard_json_input":
            # The operator serializes the checked source units. Score the extraction
            # as an inverse edit of the wrapper. Step 2 itself changes no Solidity bytes.
            key = entry_name or "input.sol"
            if key not in final or key not in dict(layout["source_units"]):
                raise ValueError("Unpacked entry absent from the compiler's source-unit manifest")
            before, after = damaged[entry_name], final[key]
            repair_maps[entry_name] = apply_patches(before, (
                Patch(0, len(before), before, after, "unpack_verified_source_unit"),))[1]
            if entry_name != key:
                del final[entry_name]
                renames[entry_name] = key
    graph_path = unit_dir / "graph.json"
    actual = json.loads(graph_path.read_bytes()) if result.status == "success" else None
    truth = read_checked_json(base["graph_path"], base["graph_sha256"])
    last = next((r for r in reversed(result.attempts) if r.get("solc")), {})
    slither = last.get("slither") or {}
    for old, new in moved.items():
        if new in repair_maps:
            repair_maps[old] = repair_maps.pop(new)
    score = score_graphs(truth, actual, original, logical_damage, final, damage_maps, repair_maps,
                         last.get("solc", {}).get("returncode"), slither.get("d3") and result.status == "success",
                         file_renames=renames, file_import_spans=file_damage_import_spans(base, original, mutation) if file_level else None,
                         single_file_wrapper=(file_level and mutation["operator"] == "standard_json_input" and
                                              not base.get("project_root") and "" in renames))
    levels = {p.level for p in result.provenance.values()}
    physical = {old: bool(old in renames and final[renames[old]] == original[old])
                for old in mutation.get("logical_package_paths", {})}
    report = dict(unit_id=result.unit_id, operator=mutation["operator"], corpus=base["corpus"], split=base["split"],
                  status=result.status, reason=result.reason, policy=policy, selected_version=result.selected_version,
                  score=score, releases=released, original_package_bytes_equal=physical,
                  truncated="dependency_search_truncated" in result.flags, dependency_limit=dependency_limit,
                  change_level="rewrite" if "rewrite" in levels else "additive" if "additive" in levels else "none",
                  accepted_steps=[s["step"] for s in accepted], result_path=str(receipt), result_sha256=sha256(receipt),
                  graph_sha256=sha256(graph_path) if actual is not None else None)
    return report


# ---- CP10: damage-repair samples for the evaluation runner (PROMPTS 3.9) ------------------

# Swarm/IPFS hashes of solc metadata embedded in bytecode literals depend on the source-unit
# name, not on the code; graphs are also compared with them masked.
_METADATA_HASH = re.compile(r"(a165627a7a72305820|a265627a7a72315820|a2646970667358221220)[0-9a-f]{64}")


def _masked_metadata(graph):
    return dict(graph, nodes=[dict(n, ir=[_METADATA_HASH.sub(r"\1" + "0" * 64, op) for op in n["ir"]])
                              for n in graph["nodes"]])


def single_file_run(raw, directory, compilers, agent=None, group=None):
    """Repair one standalone file (written as input.sol) in a new store; (record, graph or None)."""
    path = Path(directory) / "input.sol"
    path.parent.mkdir(parents=True)
    path.write_bytes(raw)
    store = ArtifactStore(Path(directory) / "run")
    record = repair_unit(CompilationUnit("u", (SourceFile(str(path), hashlib.sha256(raw).hexdigest(), raw),)),
                         compilers, store, io.StringIO(), agent=agent, group=group)
    graph = store.path / "units/u/graph.json"
    return record, json.loads(graph.read_bytes()) if graph.exists() else None


def damage_repair_sample(raw, truth, operator, site, base, compilers, directory, agent=None, group=None):
    """Damage one compilable single-file base with a CP4 operator, repair it, score the graph.

    `truth` is this pipeline's graph of the unchanged base. Returns a row with the repair
    status, change level and the CP4 scores (score_graphs): exact (graph equal and every
    added node near the damage), graph_equal (every condition except that proximity) and
    the same exactness with metadata hashes masked. The CP6 mini-benchmark logic, made
    reusable so every evaluation variant (rules only, agents, ablations) is scored alike.
    """
    damaged_files, _, damage = build_mutation(dict(base, project_root=None), {"": raw}, site, operator)
    damaged = damaged_files[""]
    record, graph = single_file_run(damaged, directory, compilers, agent, group)
    row = dict(operator=operator, status=record.status, reason=record.reason, selected_version=record.selected_version,
               steps=sorted({c.step for p in record.provenance.values() for c in p.changes}))
    if graph is None:
        return row, record
    proof = next(iter(record.provenance.values()))
    repaired, trace = apply_patches(damaged, tuple(Patch(c.start, c.end, c.old, c.new, c.step, c.round, c.reason)
                                                   for c in proof.changes))
    schema = graph.get("schema")
    if schema == "compile-repair-project-graph-v1":
        graph = _single_file_wrapper_graph(graph, "input.sol")
    score = score_graphs(truth, graph, {"": raw}, {"": damaged}, {"": repaired}, {"": damage}, {"": trace}, 0, True)
    masked = score_graphs(_masked_metadata(truth), _masked_metadata(graph), {"": raw}, {"": damaged}, {"": repaired},
                          {"": damage}, {"": trace}, 0, True)
    row.update(level=proof.level, exact=score["exact"], exact_masking_metadata_hash=masked["exact"],
               near_damage=score["added_bytes_near_damage"], repair_equals_original=repaired == raw,
               graph_equal=bool(score["kept"]["equal"] == score["kept"]["units"] and not score["lost"]
                                and not score["removed_by_repair"] and not score["added"]
                                and score["cfg_edges"]["ratio"] == 1 and score["calls"]["ratio"] == 1))
    return row, record
