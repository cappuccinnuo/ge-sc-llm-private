"""Small deterministic unit tests for the B2 policy (no GPU or compiler)."""
import hashlib
import unittest
from hcg.datasets.dataset_b2 import Similarity, Union, patch_view, negative_order, dapp_path

class B2Test(unittest.TestCase):
    def test_patch(self):
        raw="pragma solidity ^0.4.0;\ncontract C {}"
        fixed="pragma solidity 0.4.25;\ncontract C {}"
        p=dict(name="x", labels={"arithmetic":[2]},other_labels={},
               line_patches=[dict(line=1,before=raw.split("\n")[0],after=fixed.split("\n")[0])],
               original_edits=[dict(line=1,kind="pragma")],
               compiled_sha256=hashlib.sha256(fixed.encode()).hexdigest())
        self.assertEqual(patch_view(raw,p),fixed)
        p["labels"]={"arithmetic":[1]}
        with self.assertRaises(ValueError):patch_view(raw,p)

    def test_exact_and_near_groups(self):
        idx=Similarity()
        idx.add("a","pragma solidity ^0.4.0; contract X { uint a; }")
        idx.add("b","pragma solidity ^0.4.25; /*comment*/ contract X { uint a; }")
        pairs=idx.pairs(lambda a,b:True)
        self.assertEqual(len(pairs),1);self.assertTrue(pairs[0]["exact"])
        u=Union(["a","b","c"]);u.join("b","c");u.join("a","b")
        self.assertEqual(u.root("c"),"a")

    def test_seed_and_dappscan(self):
        rows=[{"name":str(i),"origin":str(i)} for i in range(20)]
        self.assertEqual(negative_order(rows,"arithmetic","LLMAV"),
                         negative_order(list(reversed(rows)),"arithmetic","LLMAV"))
        self.assertEqual(dapp_path("DASP-DAppSCAN-datasets/DAppSCAN-source/cleaned_SWCsource/p/cleaned_C.sol"),
                         "DAppSCAN-source/contracts/p/C.sol")

if __name__=="__main__":unittest.main()
