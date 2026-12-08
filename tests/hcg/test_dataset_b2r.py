"""Unit-test conservative selection, exact topology signature, and balanced splits."""
import unittest
import networkx as nx
from hcg.datasets.dataset_b2r import template,decisions,CATEGORY,VARIANTS
from hcg.datasets.b2_graph_check import model_signature
from mandohgt.b2r_splits import balanced_groups

class AuditTests(unittest.TestCase):
    def test_template_only_two_slots(self):
        a=["x"]*109;b=list(a)
        a[73]="  uint256 public fifty_two_weeks = 30412800;"
        b[73]="  uint256 public fifty_two_weeks = 28857600;"
        a[79]="    beneficiary =  0x"+"a"*40+";"
        b[79]="    beneficiary =  0x"+"b"*40+";"
        self.assertEqual(template("\n".join(a))[0],template("\n".join(b))[0])
        b[96]="return current_time < end_time;"
        self.assertNotEqual(template("\n".join(a))[0],template("\n".join(b))[0])
    def test_mixed_label_quarantine(self):
        def row(name,kind,topology="x",eligible=True):
            labels={CATEGORY:[97]} if kind=="buggy" else {}
            return dict(name=name,kind=kind,eligible=eligible,original_labels=labels,compiler="0.4.22",
                        model_signatures={v:{"topology":topology} for v in VARIANTS},
                        raw_template_sha256="raw",compiled_template_sha256="compiled",
                        line_coverage={CATEGORY:{"statement_missing":[]}},compile_step="pragma")
        k,d,a,s=decisions([row("a","buggy"),row("b","buggy"),row("c","clean"),row("d","buggy","y"),row("e","buggy","y")])
        self.assertEqual(k,{"d"});self.assertEqual(s,["a"])
        self.assertIn("mixed_author_labels",d["a"]);self.assertIn("mixed_author_labels",d["c"])
    def test_typed_graph(self):
        g=nx.MultiDiGraph()
        for n,t,l in ((11,"EXPRESSION",1),(99,"RETURN",2)):
            g.add_node(n,contract_name="C",function_fullname="f()",node_type=t,node_source_code_lines=[l],label="Node Type:",node_expression="different")
        g.add_edge(11,99,edge_type="next")
        h=nx.relabel_nodes(g,{11:3,99:4})
        self.assertEqual(model_signature(g)["topology"],model_signature(h)["topology"])
        h.add_edge(3,4,edge_type="ddep")
        self.assertNotEqual(model_signature(g)["topology"],model_signature(h)["topology"])
    def test_balanced_grouped_splits(self):
        groups=[["p"+str(i),"n"+str(i)] for i in range(30)]
        strata={n:n[0] for g in groups for n in g}
        reps=balanced_groups(groups,strata,20)
        self.assertEqual(reps,balanced_groups(groups,strata,20))
        for r in reps:
            self.assertEqual(len(r["test"]),18)
            for g in groups:self.assertIn(len(set(g)&set(r["test"])),(0,2))
        for g in groups:self.assertTrue(any(g[0] in r["test"] for r in reps) and any(g[0] in r["train"] for r in reps))

if __name__=="__main__":
    unittest.main()
