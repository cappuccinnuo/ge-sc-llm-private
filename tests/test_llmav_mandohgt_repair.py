"""Guard rails for the narrow syntax overlays (no compiler required)."""
import unittest
from hcg.datasets.llmav_mandohgt_repair import patch_source, TRAILING


class RepairTest(unittest.TestCase):
    def test_modifier_only(self):
        src='contract C {\n modifier m { if (true) _ }\n function f() public { uint _ = 1; }\n}'
        fixed, edits, blocked=patch_source("test.sol",src,set())
        self.assertEqual(fixed,src.replace("true) _ }","true) _; }"))
        self.assertEqual([e["line"] for e in edits],[2])
        self.assertEqual(blocked,[])

    def test_protected(self):
        src='contract C {\n modifier m { if (true) _ }\n}'
        fixed, edits, blocked=patch_source("test.sol",src,{2})
        self.assertEqual(fixed,src)
        self.assertEqual(edits,[])
        self.assertEqual(blocked[0]["line"],2)

    def test_do_not_invent_placeholder_or_touch_strings(self):
        src='contract C { modifier m { if (false) throw; } modifier n { string s="_ }"; /* _ } */ _; } }'
        self.assertEqual(patch_source("test.sol",src,set())[0],src)

    def test_named_trailing_comma(self):
        src='contract C { function f() { D({\n  payed: 0,\n }); (x,) = g(); } }'
        name=sorted(TRAILING)[0]
        fixed,edits,_=patch_source(name,src,set())
        self.assertEqual(fixed,src.replace("payed: 0,","payed: 0"))
        self.assertEqual(len(edits),1)
        self.assertEqual(patch_source("unlisted.sol",src,set())[0],src)

    def test_nested_and_multiline(self):
        src="contract C {\nmodifier m {\n if (true) {\n _\n }\n}\n}"
        self.assertEqual(patch_source("test.sol",src,set())[0],src.replace("\n _\n","\n _;\n"))


if __name__=="__main__":
    unittest.main()
