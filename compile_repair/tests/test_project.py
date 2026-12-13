"""CP3 closed-project boundaries, common pipeline and approved file identities."""
import hashlib
import io
import json
from pathlib import Path
import pytest
from compile_repair.core.model import CompilationUnit
from compile_repair.core.store import ArtifactStore
from compile_repair.pipeline import repair_unit
from compile_repair.toolchain.project import (resolve_project, materialize_project,
    import_directives, source_unit_name, parse_remapping, verify_project, compile_project,
    project_command, slither_arguments, ProjectIndex)
from compile_repair.toolchain.slither import run_slither
from compile_repair.tests.test_production import production_required, trusted_compilers

F=Path(__file__).parent/"fixtures"

def test_all_import_forms_and_comments():
    raw=(b'// import "fake.sol";\nimport "./A.sol"; import * as X from "./B.sol";'
         b'import {C as D, E} from "./C.sol"; import "./D.sol" as D;'
         b'contract C { string s="import \\"fake.sol\\";"; }')
    rows=list(import_directives(raw))
    assert [r["path"] for r in rows]==["./A.sol","./B.sol","./C.sol","./D.sol"]
    assert all(r["supported_literal"] for r in rows)
    for r in rows: assert raw[r["start"]:r["end"]].startswith(b"import")

@pytest.mark.parametrize("parent,imported,remaps,expected",[
 ("a/b/C.sol","../D.sol",(),"a/D.sol"),
 ("a/b/C.sol","pkg//D.sol",(),"pkg//D.sol"),
 ("a/C.sol","./D.sol",("a/=one/","a/C.sol:a/=two/"),"two/D.sol"),
 ("a/C.sol","pkg/n/X.sol",("pkg/=a/","pkg/n/=b/"),"b/X.sol"),
 ("a/C.sol","pkg/X.sol",("pkg/=a/","a/=b/"),"a/X.sol"),
 ("a/C.sol","pkg/X.sol",("pkg/=a","pkg/=b"),"bX.sol")])
def test_documented_vfs_and_remapping_rules(parent,imported,remaps,expected):
    assert source_unit_name(parent,imported,remaps)==expected

@pytest.mark.parametrize("bad",["", "=target", "--optimize=x", "pkg/", "x=bad\n"])
def test_reject_option_like_or_malformed_remap(bad):
    with pytest.raises(ValueError): parse_remapping(bad)

def test_closure_cycles_missing_candidates_and_read_only(tmp_path):
    (tmp_path/"A.sol").write_text('import "./B.sol"; import "./missing/C.sol"; import "@pkg/x/Q.sol"; contract A {}')
    (tmp_path/"B.sol").write_text('import "./A.sol"; contract B {}')
    (tmp_path/"C.sol").write_text("contract C {}")
    before={p:p.read_bytes() for p in tmp_path.iterdir()}
    p=resolve_project(tmp_path,"A.sol")
    assert len(p.files)==2
    assert [x["category"] for x in p.issues]==["missing_relative_file","unresolved_package_import"]
    assert p.issues[0]["candidate_kind"]=="unique"
    assert p.issues[1]["package"]=="@pkg/x"
    assert all(f.read_bytes()==raw for f,raw in before.items())
    (tmp_path/"other").mkdir(); (tmp_path/"other/C.sol").write_text("contract X {}")
    p=resolve_project(tmp_path,"A.sol")
    assert p.issues[0]["candidate_kind"]=="multiple"

def test_utf8_filenames_and_symlink_escape(tmp_path):
    (tmp_path/"A.sol").write_text('import "./Example–1.sol"; contract A {}')
    (tmp_path/"Example–1.sol").write_text("contract B {}")
    project=resolve_project(tmp_path,"A.sol")
    assert len(project.files)==2 and not project.issues
    (tmp_path/"Escape.sol").symlink_to(tmp_path/"Example–1.sol")
    (tmp_path/"A.sol").write_text('import "./Escape.sol"; contract A {}')
    project=resolve_project(tmp_path,"A.sol")
    assert project.issues[0]["reason"]=="symlink_import_not_followed"

def test_outside_root_is_issue_not_a_read(tmp_path):
    child=tmp_path/"project";child.mkdir()
    (tmp_path/"outside.sol").write_text("contract Secret {}")
    (child/"A.sol").write_text('import "../outside.sol"; contract A {}')
    p=resolve_project(child,"A.sol")
    assert len(p.files)==1 and p.issues[0]["reason"]=="import_outside_project"

def test_missing_closure_never_runs_compiler(tmp_path):
    root=tmp_path/"p";root.mkdir()
    (root/"A.sol").write_text('import "./missing.sol"; contract A {}')
    project=resolve_project(root,"A.sol")
    unit=CompilationUnit("test",project.files)
    def forbidden(*args,**kwargs): raise AssertionError("unresolved source reached compiler")
    store=ArtifactStore(tmp_path/"run")
    record=repair_unit(unit,{},store,io.StringIO(),project=project,project_compile_fn=forbidden)
    assert record.reason=="unresolved_imports" and record.attempts[0]["stage"]=="project_assembly"

def test_all_closure_integrity_checked(tmp_path):
    root=tmp_path/"p";root.mkdir()
    (root/"A.sol").write_text('import "./B.sol"; contract A {}')
    (root/"B.sol").write_text("contract B {}")
    p=resolve_project(root,"A.sol")
    store=ArtifactStore(tmp_path/"out"); copied=materialize_project(p,store,"tree")
    assert copied.files[1].sha256==p.files[1].sha256
    (root/"B.sol").write_text("contract Modified {}")
    with pytest.raises(ValueError,match="Project source changed"): verify_project(p)
    verify_project(copied)

@pytest.mark.parametrize("version",["0.4.12","0.4.24","0.5.17","0.8.38"])
def test_production_project_same_parameters_and_full_d3(tmp_path,version):
    production_required()
    original=resolve_project(F/"cp3_project","Main.sol",["@vendor/=vendor/"])
    store=ArtifactStore(tmp_path/"project")
    copy=materialize_project(original,store,"copy")
    compiler=trusted_compilers()[version]
    compiled=compile_project(copy,compiler)
    assert compiled.returncode==0
    target,kwargs=slither_arguments(copy,compiler)
    assert target==copy.entry and kwargs["solc_working_dir"]==compiled.cwd
    assert list(compiled.command)==project_command(copy,compiler)
    analysis=run_slither(compiled,profile="production",project=copy)
    assert analysis["d3"] and analysis["d3_a"] and analysis["d3_b"]
    assert analysis["graph"]["schema"]=="compile-repair-project-graph-v1"
    assert set(n["filename"] for n in analysis["nodes"])=={"Main.sol","sub/Base.sol","vendor/Numbers.sol"}
    assert analysis["command"]["solc_remaps"]==["@vendor/=vendor/"]
    verify_project(original)

@pytest.mark.parametrize("fixture,version", [
    ("cp3_alias", "0.8.38"), ("cp31_alias_cast", "0.8.0"),
    ("cp31_alias_cast", "0.8.24"), ("cp31_alias_cast", "0.8.38")])
def test_duplicate_names_retain_d3_and_refuse_graph(tmp_path, fixture, version):
    production_required()
    project = resolve_project(F / fixture, "Main.sol")
    unit = CompilationUnit("alias", project.files, known_version=version)
    store = ArtifactStore(tmp_path / "alias")
    with store.journal("invocations.jsonl") as journal:
        record = repair_unit(unit, {version: trusted_compilers()[version]}, store, journal, project=project)
    analysis = record.attempts[0]["slither"]
    assert record.status == "unrepaired" and record.reason == "slither_side_failure"
    assert analysis["d3_a"] and analysis["d3_b"] and analysis["d3"]
    assert analysis["project_binding"]["complete"] and analysis["project_binding"]["checked"] == 0
    assert analysis["duplicate_contract_names"] == ["C"] and not analysis["graph_usable"]
    assert analysis["graph_unusable_reason"] == "duplicate_contract_names"
    assert set(record.provenance) == {f.path for f in project.files}
    assert not (store.path / "units/alias/graph.json").exists()

def test_directory_cli_expands_entries_with_same_remapping(tmp_path):
    production_required()
    from compile_repair.cli import main
    import shutil
    root=tmp_path/"project"
    shutil.copytree(str(F/"cp3_project"),str(root))
    before={str(p.relative_to(root)):p.read_bytes() for p in root.rglob("*.sol")}
    out=tmp_path/"out"
    assert main(["repair",str(root),"--known-version","0.4.12",
                 "--remapping","@vendor/=vendor/","--output",str(out)])==0
    records=[json.loads(x) for x in (out/"manifest.jsonl").read_text().splitlines()]
    assert len(records)==3 and all(r["status"]=="success" for r in records)
    assert sorted(len(r["inputs"]) for r in records)==[1,1,3]
    assert all(p.read_bytes()==before[str(p.relative_to(root))] for p in root.rglob("*.sol"))

def test_closure_version_conflict_stops_before_any_tool(tmp_path):
    root=tmp_path/"project";root.mkdir()
    (root/"A.sol").write_text('pragma solidity ^0.4.12; import "./B.sol"; contract A {}')
    (root/"B.sol").write_text('pragma solidity ^0.5.0; contract B {}')
    project=resolve_project(root,"A.sol")
    def forbidden(*args,**kwargs):raise AssertionError("Empty interval reached compiler")
    store=ArtifactStore(tmp_path/"out")
    record=repair_unit(CompilationUnit("conflict",project.files),{},store,io.StringIO(),
                       project=project,project_compile_fn=forbidden)
    assert record.flags==["unsupported_version_constraints"]
    assert "across compilation unit" in record.attempts[0]["error_first_line"]


def test_project_calls_reject_native_alias_binding(tmp_path):
    production_required()
    project = resolve_project(F / "cp3_alias_calls", "Main.sol")
    store = ArtifactStore(tmp_path / "out")
    with store.journal("invocations.jsonl") as journal:
        record = repair_unit(CompilationUnit("calls", project.files, "0.8.38"),
                             {"0.8.38": trusted_compilers()["0.8.38"]},
                             store, journal, project=project)
    assert record.status != "success" and record.reason == "slither_side_failure"
    analysis = record.attempts[0]["slither"]
    assert analysis["d3"] and analysis["d3_a"] and analysis["d3_b"]
    assert not analysis["graph_usable"]
    bindings = analysis["project_binding"]["bindings"]
    assert len(bindings) == 2
    bad = [row for row in bindings if not row["complete"]]
    assert len(bad) == 1 and bad[0]["variable"] == "b"
    assert bad[0]["reason"] == "contract_binding_mismatch"
    assert bad[0]["expected"]["filename"] == "B.sol"
    assert {x["filename"] for x in bad[0]["actual"]} == {"A.sol"}
    assert not (store.path / "units/calls/graph.json").exists()
    from compile_repair.evaluation.report import classify_record
    from dataclasses import asdict
    failures = classify_record(asdict(record))
    assert {row["subtype"] for row in failures} == {"project_binding_rejected", "duplicate_contract_names"}
    assert all(row["repair_route"] == "tool_limitation" for row in failures)


@pytest.mark.parametrize("version", ["0.4.12", "0.4.24", "0.5.17", "0.8.38"])
def test_direct_contract_bindings_and_callee_namespaces(tmp_path, version):
    production_required()
    root = tmp_path / "project"
    root.mkdir()
    for name in ["A", "B"]:
        (root / (name + ".sol")).write_text(
            "pragma solidity >=0.4.12; contract " + name +
            " { function f() public returns(uint) { return 1; } }")
    (root / "Main.sol").write_text(
        'pragma solidity >=0.4.12; import "./A.sol"; import "./B.sol"; '
        'contract Main { A state; struct S { B member; } event E(A item); '
        'function useBoth(A a, B b) public returns(A result) { '
        'A local = a; a.f(); b.f(); return local; } }')
    project = resolve_project(root, "Main.sol")
    compiled = compile_project(project, trusted_compilers()[version])
    assert compiled.returncode == 0
    analysis = run_slither(compiled, profile="production", project=project)
    assert analysis["d3"] and analysis["graph_usable"]
    binding = analysis["project_binding"]
    assert binding["complete"] and binding["checked"] == 7
    assert {r["variable"] for r in binding["bindings"]} == {
        "state", "member", "item", "a", "b", "result", "local"}
    calls = [r for r in analysis["graph"]["calls"] if r["kind"] == "high-level"]
    assert len(calls) == 2
    assert {r["callee"]["filename"] for r in calls} == {"A.sol", "B.sol"}
    assert all(r["node"]["filename"] == "Main.sol" for r in calls)


@pytest.mark.parametrize("legacy", [False, True])
def test_binding_check_missing_native_or_ast_evidence_fails_closed(tmp_path, legacy):
    from types import SimpleNamespace as NS
    from compile_repair.toolchain.slither import project_bindings
    path = str(tmp_path / "Main.sol")
    if legacy:
        nodes = [
            {"name": "ContractDefinition", "attributes": {"name": "C"},
             "id": 1, "src": "0:15:0"},
            {"name": "VariableDeclaration", "attributes": {"name": "c", "type": "contract C"},
             "id": 2, "src": "20:3:0", "children": [
                 {"name": "UserDefinedTypeName", "attributes": {"referencedDeclaration": 1},
                  "id": 3, "src": "20:1:0"}]}]
        tree = {"name": "SourceUnit", "children": nodes}
    else:
        nodes = [
            {"nodeType": "ContractDefinition", "name": "C", "id": 1, "src": "0:15:0"},
            {"nodeType": "VariableDeclaration", "name": "c", "id": 2, "src": "20:3:0",
             "typeName": {"nodeType": "UserDefinedTypeName", "referencedDeclaration": 1,
                          "id": 3, "src": "20:1:0"}}]
        tree = {"nodeType": "SourceUnit", "nodes": nodes}
    unit = NS(crytic_compile_compilation_unit=NS(asts={path: tree}), contracts=[],
              variables_top_level=[], functions_top_level=[], structures_top_level=[],
              events_top_level=[], custom_errors=[])
    slither = NS(compilation_units=[unit])
    result = project_bindings(slither, [path], tmp_path)
    assert not result["complete"] and result["checked"] == 1
    assert result["bindings"][0]["reason"] == "native_variable_not_observed"
    assert result["bindings"][0]["expected"] == {"filename": "Main.sol", "start": 0}
    unit.crytic_compile_compilation_unit.asts = {}
    with pytest.raises(ValueError, match="Input AST not observed"):
        project_bindings(slither, [path], tmp_path)


@pytest.mark.parametrize("version", ["0.4.12", "0.4.24", "0.5.17", "0.8.38"])
def test_leading_dash_entry_same_target_and_accepted_graph(tmp_path, version):
    from dataclasses import asdict
    production_required()
    original = resolve_project(F / "cp3_leading_dash", "-contracts/Entry.sol")
    store = ArtifactStore(tmp_path / "project")
    project = materialize_project(original, store, "copy")
    compiler = trusted_compilers()[version]
    compiled = compile_project(project, compiler)
    store.write_json("compiled.json", asdict(compiled))
    assert compiled.returncode == 0
    target, kwargs = slither_arguments(project, compiler)
    assert target == "./-contracts/Entry.sol"
    assert compiled.command[1] == target
    assert list(compiled.command) == project_command(project, compiler)
    assert kwargs["solc_working_dir"] == compiled.cwd
    analysis = run_slither(compiled, profile="production", project=project)
    store.write_json("analysis.json", analysis)
    assert analysis["command"]["target"] == target
    assert analysis["equivalent_solc_argv"] == compiled.command
    assert analysis["constructed"] and analysis["d3_a"] and analysis["d3_b"]
    assert analysis["d3"] and analysis["graph_usable"]
    assert analysis["project_binding"]["complete"]
    assert analysis["project_binding"]["checked"] == 2
    assert {n["filename"] for n in analysis["nodes"]} == {
        "-contracts/Entry.sol", "lib/Dependency.sol"}
    calls = [c for c in analysis["graph"]["calls"] if c["kind"] == "high-level"]
    assert len(calls) == 1
    assert calls[0]["node"]["filename"] == "-contracts/Entry.sol"
    assert calls[0]["callee"]["filename"] == "lib/Dependency.sol"
    verify_project(original)


@pytest.mark.parametrize("version", ["0.4.12", "0.4.24", "0.5.17", "0.8.38"])
def test_ordinary_nested_entry_allows_existing_sibling_import(tmp_path, version):
    from dataclasses import asdict
    production_required()
    root = tmp_path / "ordinary"
    (root / "contracts").mkdir(parents=True)
    (root / "lib").mkdir()
    fixture = F / "cp3_leading_dash"
    (root / "contracts/Entry.sol").write_bytes(
        (fixture / "-contracts/Entry.sol").read_bytes())
    (root / "lib/Dependency.sol").write_bytes(
        (fixture / "lib/Dependency.sol").read_bytes())
    original = resolve_project(root, "contracts/Entry.sol")
    store = ArtifactStore(tmp_path / "project")
    project = materialize_project(original, store, "copy")
    compiler = trusted_compilers()[version]
    compiled = compile_project(project, compiler)
    store.write_json("compiled.json", asdict(compiled))
    assert compiled.returncode == 0
    target, kwargs = slither_arguments(project, compiler)
    assert target == "contracts/Entry.sol" and compiled.command[1] == target
    assert list(compiled.command) == project_command(project, compiler)
    allowed_root = str(Path(project.root).resolve())
    assert compiled.command[compiled.command.index("--allow-paths") + 1] == allowed_root
    assert kwargs["solc_args"] == "--allow-paths " + allowed_root
    analysis = run_slither(compiled, profile="production", project=project)
    store.write_json("analysis.json", analysis)
    assert analysis["command"]["target"] == target
    assert analysis["equivalent_solc_argv"] == compiled.command
    assert analysis["constructed"] and analysis["d3_a"] and analysis["d3_b"]
    assert analysis["d3"] and analysis["graph_usable"]
    assert analysis["project_binding"]["complete"]
    assert analysis["project_binding"]["checked"] == 2
    assert {n["filename"] for n in analysis["nodes"]} == {
        "contracts/Entry.sol", "lib/Dependency.sol"}
    calls = [c for c in analysis["graph"]["calls"] if c["kind"] == "high-level"]
    assert len(calls) == 1
    assert calls[0]["node"]["filename"] == "contracts/Entry.sol"
    assert calls[0]["callee"]["filename"] == "lib/Dependency.sol"
    verify_project(original)
