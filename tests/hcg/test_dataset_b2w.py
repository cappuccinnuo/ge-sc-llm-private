"""B2W: composition from frozen B2R, audit decisions, screening rules and grouped splits.

    PYTHONPATH=. python tests/hcg/test_dataset_b2w.py

Needs only the repository (no corpus, compiler or network). ``dataset_b2w check``
verifies the source files as well.
"""
import collections
import csv
import hashlib
import unittest

from hcg.datasets import dataset_b2w as b2w
from hcg.datasets.b2w import screen


class Composition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.old_ov = b2w.parent()
        cls.doc, cls.ov = b2w.document(), b2w.overlay()

    def rows(self, category):
        return self.doc["categories"][category]["contracts"]

    def test_only_dappscan_clean_changes(self):
        b2w.verify(self.doc, self.ov)
        for c in b2w.CATEGORIES:
            kept = [r for r in self.old["categories"][c]["contracts"] if r["source"] != "DAppSCAN-clean"]
            now = {r["origin"]: r for r in self.rows(c)}
            self.assertTrue(all(now[r["origin"]] == r for r in kept))
            added = [r for r in self.rows(c) if r["origin"] not in {k["origin"] for k in kept}]
            positives = sum(r["target"] for r in added)
            removed = len(self.old["categories"][c]["contracts"]) - len(kept)
            self.assertEqual(len(added) - positives, removed + positives)

    def test_new_wild_contracts_are_new_and_used_once(self):
        new = [r for c in b2w.CATEGORIES for r in self.rows(c) if r.get("cohort") == "wild_for_dappscan_2026_12"]
        self.assertEqual(len(new), len({r["name"].lower() for r in new}))
        old_names = {o.rsplit("/", 1)[-1].lower() for o in self.old_ov["files"]}
        self.assertFalse(old_names & {r["name"].lower() for r in new})
        old_text = {e["sha256"] for e in self.old_ov["files"].values()}
        self.assertFalse(old_text & {r["sha256"] for r in new})

    def test_no_file_is_both_positive_and_negative(self):
        positive = {r["origin"] for c in b2w.CATEGORIES for r in self.rows(c) if r["target"]}
        negative = {r["origin"] for c in b2w.CATEGORIES for r in self.rows(c) if not r["target"]}
        self.assertFalse(positive & negative)

    def test_additions_follow_the_audit(self):
        with (b2w.HERE / "audit_dappscan_26.csv").open(encoding="utf8", newline="") as f:
            audit = list(csv.DictReader(f))
        self.assertEqual(len(audit), 27)
        accepted = {(r["file"], r["category"]): r["level"] for r in audit if r["decision"] == "accept"}
        found = {}
        for f in b2w.additions():
            text = (b2w.REPO / f["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(text).hexdigest(), f["compiled_sha256"])
            for c in f["labels"]:
                level = "contract+line" if f["line_eligible"][c] else "contract"
                found[f["name"].split("_", 2)[2], c] = level
                self.assertEqual(f["line_eligible"][c], not f["statement_missing"][c])
        self.assertEqual(found, accepted)


class Screening(unittest.TestCase):
    def reject(self, body, category):
        return category in screen.rejections("contract C { %s }" % body)

    def test_rules(self):
        bad = {
            "unchecked_low_level_calls": ["function f() public { msg.sender.call.value(this.balance); }",
                                          "function f() public { token.transfer(a, b); }", "function f() public { token.transfer.gas(4000)(a, b); }", "function f() public { a.send(1); }"],
            "time_manipulation": ["function f() public { require(now >= end); }", "function currentTime() public view returns (uint) { return block.timestamp; }"],
            "front_running": ["function approve(address s, uint v) public returns (bool) { allowed[msg.sender][s] = v; return true; }",
                              "function f() public { (, uint m) = k.getExpectedPrice(a, b, q); k.executeTrade.value(q)(a, b, q, m, r); }"],
            "denial_of_service": ["function f() public { for (uint i = 0; i < users.length; i++) { x = 1; } }"],
            "arithmetic": ["function f(uint v) public { balances[msg.sender] -= v; }", "function f(uint a, uint b) constant returns (uint) { uint c = a - b; return c; }", "function f(uint m) public { x = v.mul(10-m); }"],
            "reentrancy": ["function f() public { require(msg.sender.call.value(x)()); }",
                           "function f(address t, uint a) public { require(IERC20(t).transfer(msg.sender, a)); bal[t][msg.sender] = bal[t][msg.sender].sub(a); }"],
            "access_control": ["function f() public { selfdestruct(msg.sender); }", "function f() public { require(tx.origin == owner); }",
                               "function move(address _from, address _to, uint256 _v) public returns (bool) { balances[_from] = balances[_from].sub(_v); balances[_to] = balances[_to].add(_v); }",
                               "function setup(Registry _registry) public { registry = _registry; }"],
        }
        good = {
            "unchecked_low_level_calls": ["function f() public { require(token.transfer(a, b)); }", "function f() public { a.transfer(1); }"],
            "time_manipulation": ["function f() public { nowhere = 1; }"],
            "front_running": ["function approve(address s, uint v) public returns (bool) { require(v == 0 || allowed[msg.sender][s] == 0); allowed[msg.sender][s] = v; return true; }"],
            "arithmetic": ["function f(uint v) public { balances[msg.sender] = balances[msg.sender].sub(v); }", "uint constant X = A * B; function f() public { s = 5 * 10 ** uint(d); }"],
            "access_control": ["function f() public onlyOwner { selfdestruct(owner); }", "function setup(address _a) public onlyOwner { a = _a; }",
                               "function setup(address _a) public { require(msg.sender == owner); a = _a; }",
                               "function transfer(address _to, uint256 _v) public { balances[msg.sender] = balances[msg.sender].sub(_v); }"],
            "reentrancy": ["function f(uint a) public { bal[msg.sender] = 0; require(t.transfer(msg.sender, a)); }"],
        }
        for expected, cases in ((True, bad), (False, good)):
            for category, bodies in cases.items():
                for body in bodies:
                    self.assertEqual(self.reject(body, category), expected, (category, body))


class Splits(unittest.TestCase):
    def test_grouped_splits_have_no_leakage(self):
        from mandohgt import dataset_b, splits
        for category in b2w.CATEGORIES:
            rows = {r["name"]: r for r in dataset_b.rows(category, dataset="B2W")[0]}
            for level in ("node", "contract"):
                names = [n for n, r in rows.items() if level == "contract" or (r["target"] and r.get("line_eligible", True))]
                document = splits.draw(names, "B2W", "grouped", level, category)
                self.assertEqual(len(document["repeats"]), splits.REPEATS)
                for repeat in document["repeats"]:
                    train, test = set(repeat["train"]), set(repeat["test"])
                    self.assertEqual(train | test, set(names))
                    self.assertFalse(train & test)
                    for key in ("split_group", "project", "sha256"):
                        a, b = ({rows[n].get(key) for n in side} - {None} for side in (train, test))
                        self.assertFalse(a & b, (category, level, key))
                    if level == "contract":
                        share = collections.Counter(b2w.family(rows[n]) + str(rows[n]["target"]) for n in test)
                        self.assertTrue(all(share[f + "1"] and share[f + "0"] for f in ("SolidiFI", "DAppSCAN")))


if __name__ == "__main__":
    unittest.main()
