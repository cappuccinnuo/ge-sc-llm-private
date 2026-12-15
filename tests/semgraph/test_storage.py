"""Storage layer v2 (``layers.storage``) and the format-v8 storage declarations.

probe_store.sol (solc 0.8.4): a write before a call that always reverts, a write before a
conditional failure, whole and partial (mapping, struct through a storage pointer, array
push) writes, an overwrite, a variable that is read but never written, a constant, an
immutable, an initializer, a constructor, a write in an internal callee, a try over
``this.f()`` whose write is rolled back in the catch clause, an internal function no entry
reaches, and a derived contract with its own copies. probe_ip.sol: two copies of an
inherited function writing the inherited variable, and an inherited constructor copy.
"""
import json
from pathlib import Path

import pytest

from semgraph import build
from semgraph.layers import dependence, exceptions as X, storage as S

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    facts = build._normalize(json.loads((FIXTURES / f"{name}.facts.json").read_text()))
    storage = S.Storage(facts["functions"], facts["state_variables"], X.Summary(facts["functions"]))
    return facts["functions"], storage, storage.edges()


def fn(functions, contract, name):
    return next(i for i, f in enumerate(functions) if f["contract"] == contract and f["full_name"].split("(")[0] == name)


def at(functions, contract, name, text):
    fi = fn(functions, contract, name)
    return fi, next(p for p, (_, _, e) in enumerate(functions[fi]["sig"]) if e and e.startswith(text))


@pytest.fixture(scope="module")
def store():
    return load("probe_store")


def writers(edges, contract, var):
    return {a for a, b in edges["swrite"] if b == S.location(contract, var)}


def readers(edges, contract, var):
    return {b for a, b in edges["sread"] if a == S.location(contract, var)}


def test_declarations_and_slots(store):
    functions, storage, _ = store
    decl = {(v["contract"], v["canonical"]): v for v in json.loads((FIXTURES / "probe_store.facts.json").read_text())["state_variables"]}
    assert decl[("Store", "Store.CAP")]["constant"] and decl[("Store", "Store.born")]["immutable"]
    assert decl[("Store", "Store.limit")]["initialized"] and decl[("Child", "Store.total")]["lines"] == [3]
    assert {decl[("Store", f"Store.{n}")]["type_class"] for n in ("bal", "s", "arr", "owner", "total")} == \
        {"mapping", "struct", "array", "address", "integer"}
    assert storage.slots["Store"] == storage.slots["Child"] == {f"Store.{n}" for n in
                                                                ("total", "limit", "never", "owner", "bal", "s", "arr")}
    assert storage.converged


def test_writes_survive_only_successful_paths(store):
    functions, _, edges = store
    total = writers(edges, "Store", "Store.total")
    assert at(functions, "Store", "setAndFail", "total = x") not in total        # before a call that always reverts
    assert at(functions, "Store", "setThenCheck", "total = x") in total          # before a conditional failure
    assert at(functions, "Store", "overwrite", "total = 1") not in total         # overwritten
    assert at(functions, "Store", "overwrite", "total = x") in total
    assert at(functions, "Store", "helper", "total = x") in total                # in a callee, through its entry


def test_partial_writes_and_storage_pointers(store):
    functions, _, edges = store
    assert at(functions, "Store", "deposit", "bal[msg.sender] += x") in writers(edges, "Store", "Store.bal")
    assert at(functions, "Store", "viaPointer", "p.a = x") in writers(edges, "Store", "Store.s")
    assert at(functions, "Store", "push", "arr.push(x)") in writers(edges, "Store", "Store.arr")
    assert at(functions, "Store", "deposit", "bal[msg.sender] += x") in readers(edges, "Store", "Store.bal")


def test_deployment_seeds_and_reads_of_the_incoming_value(store):
    functions, _, edges = store
    assert at(functions, "Store", "constructor", "owner = msg.sender") in writers(edges, "Store", "Store.owner")
    assert at(functions, "Store", "slitherConstructorVariables", "limit = 100") in writers(edges, "Store", "Store.limit")
    assert at(functions, "Store", "onlyOwner", "require(bool)(msg.sender == owner)") in readers(edges, "Store", "Store.owner")
    assert readers(edges, "Store", "Store.never") == {at(functions, "Store", "readAll", "total + never")}   # default only
    assert not writers(edges, "Store", "Store.never")
    assert at(functions, "Store", "unreached", "never") not in readers(edges, "Store", "Store.never")       # no entry reaches it
    constructors = {fi for fi, f in enumerate(functions) if f["entry_kind"] in S.DEPLOYMENT_KINDS}
    assert not any(b[0] in constructors for _, b in edges["sread"])                # no earlier transaction
    locations = {b for _, b in edges["swrite"]} | {a for a, _ in edges["sread"]}
    assert not any(l[2] in ("Store.CAP", "Store.born") for l in locations)         # constant, immutable


def test_catch_clause_sees_the_state_before_the_call(store):
    functions, _, edges = store
    total = readers(edges, "Store", "Store.total")
    assert at(functions, "Store", "tryIt", "total + 1") in total       # catch: the callee's write is rolled back
    assert at(functions, "Store", "tryIt", "total") not in total       # success: the callee wrote it


def test_each_contract_copy_has_its_own_locations(store):
    functions, _, edges = store
    child = writers(edges, "Child", "Store.total")
    assert at(functions, "Child", "childSet", "total = x") in child
    assert at(functions, "Child", "setThenCheck", "total = x") in child
    assert not child & writers(edges, "Store", "Store.total")
    ip, _, ip_edges = load("probe_ip")
    bump_derived = at(ip, "Derived", "bump", "total = total + a")
    assert ip_edges["swrite"] >= {(bump_derived, S.location("Derived", "Base.total"))}
    assert at(ip, "Derived", "deposit", "total = a") not in writers(ip_edges, "Derived", "Base.total")  # replaced by bump
    assert not writers(ip_edges, "Base", "Base.total")                 # no Base entry writes it
    assert at(ip, "Derived", "constructor", "owner = o") in writers(ip_edges, "Derived", "Base.owner")  # inherited constructor copy


def test_every_location_has_an_edge_and_the_audit_counts(store):
    _, storage, edges = store
    audit = storage.audit(edges)
    assert audit["converged"] and audit["locations"] == len({b for _, b in edges["swrite"]} | {a for a, _ in edges["sread"]})
    assert audit["swrite"] == len(edges["swrite"]) and audit["sread"] == len(edges["sread"])


@pytest.mark.parametrize("name", ["probe_store", "probe_ip", "probe08", "probe04", "probe_calls", "probe_exc"])
def test_intratransaction_storage_edges_are_unchanged(name):
    """The storage layer adds edges; the legacy flow within a transaction is not touched."""
    facts = build._normalize(json.loads((FIXTURES / f"{name}.facts.json").read_text()))
    before = dependence.storage_edges(facts["functions"])
    S.Storage(facts["functions"], facts["state_variables"], X.Summary(facts["functions"])).edges()
    assert dependence.storage_edges(facts["functions"]) == before
