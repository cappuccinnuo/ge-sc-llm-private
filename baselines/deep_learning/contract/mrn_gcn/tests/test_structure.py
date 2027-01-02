"""Compact AST fixtures for the paper's graph construction and adapter boundaries."""
import json
import unittest

from baselines.deep_learning.contract.mrn_gcn.structure import build


def ast(tag, **fields):
    return dict(nodeType=tag, **fields)


def params(*args):
    return ast("ParameterList", parameters=list(args))


def declaration(i, kind="uint"):
    return ast("VariableDeclaration", id=i, name="private_name",
               typeName=ast("ElementaryTypeName", name=kind))


def use(i):
    return ast("Identifier", referencedDeclaration=i, name="private_name")


def statement(expr):
    return ast("ExpressionStatement", expression=expr)


def call(expr, *args):
    return ast("FunctionCall", expression=expr, arguments=list(args))


def function(i, *body, **fields):
    return ast("FunctionDefinition", id=i, body=ast("Block", statements=list(body)),
               parameters=params(), returnParameters=params()) | fields


def unit(*members):
    return ast("SourceUnit", nodes=[ast("ContractDefinition", id=1, nodes=list(members))])


def one(fn):
    return build(unit(fn))["functions"][0]


def links(graph, relation):
    return [(u, v) for u, v, r, p in graph["edges"] if r == relation]


class StructureTests(unittest.TestCase):
    def test_fig8_assignment_and_parameter_data_flow(self):
        diff = ast("BinaryOperation", operator="-", leftExpression=use(12), rightExpression=use(13))
        assign = ast("Assignment", operator="=", leftHandSide=use(11), rightHandSide=diff)
        fn = function(10, statement(assign), parameters=params(*map(declaration, [11, 12, 13])),
                      returnParameters=params(declaration(14, "bool")))
        g = one(fn)
        self.assertEqual(g["nodes"], ["ENTRY", "Parameters", "str", "str", "str", "Statement",
                                      "str", "=", "-", "str", "str", "ReturnParameters", "str"])
        self.assertEqual(links(g, "Sequential"), [(0, 1), (1, 5), (5, 11)])
        self.assertEqual(links(g, "uint"), [(1, 2), (1, 3), (1, 4)])
        self.assertEqual(links(g, "bool"), [(11, 12)])
        self.assertEqual(links(g, "left"), [(5, 6), (8, 9)])
        self.assertEqual(links(g, "right"), [(5, 8), (8, 10)])
        self.assertEqual(links(g, "operator"), [(5, 7)])
        self.assertEqual(links(g, "compute_from"), [(6, 9), (6, 10)])
        self.assertEqual(links(g, "value_from"), [(6, 2), (9, 3), (10, 4)])

    def test_fig11_fallback_and_value_options(self):
        def member(e, name, ref=None):
            return ast("MemberAccess", expression=e, memberName=name, referencedDeclaration=ref)

        amount = ast("Literal", kind="number", value="29")
        low = member(use(45), "call")
        legacy = call(call(member(low, "value"), amount))
        modern = call(ast("FunctionCallOptions", expression=low, names=["value"], options=[amount]))
        send = call(member(use(45), "send"), amount)
        token_call = call(member(use(45), "transfer", 12), amount)
        g = one(function(10, *map(statement, (legacy, modern, send, token_call))))
        fallback = links(g, "fallback")
        self.assertEqual(len(fallback), 3)
        self.assertEqual({g["nodes"][i] for i, _ in fallback}, {"FunctionCall"})
        self.assertEqual({t for _, t in fallback}, {0})

    def test_names_comments_and_paths_are_excluded(self):
        literal = ast("Literal", kind="string", value="private_name")
        decl = ast("VariableDeclarationStatement", declarations=[declaration(20), None], initialValue=literal)
        fn = function(10, decl, statement(use(20)), name="private_name", documentation="private_name")
        source = unit(fn)
        source.update(absolutePath="private_name.sol", exportedSymbols={"private_name": [10]})
        result = build(source)
        self.assertNotIn("private_name", json.dumps(result))
        renamed = json.loads(json.dumps(source).replace("private_name", "another_identifier"))
        self.assertEqual(build(renamed), result)
        self.assertEqual(len(links(result["functions"][0], "value_from")), 1)
        self.assertEqual(len(links(result["functions"][0], "compute_from")), 1)

    def test_calls_follow_declarations_and_never_escape_unit(self):
        invocation = ast("ModifierInvocation", modifierName=use(41), arguments=[])
        main = function(10, statement(call(use(11))), statement(call(use(11))),
                        statement(call(use(900))), modifiers=[invocation])
        mod = ast("ModifierDefinition", id=41, parameters=params(), body=ast("Block", statements=[]))
        source = unit(main, function(11), function(12, body=None), mod)
        source["nodes"].append(function(42))
        g = build(source)
        self.assertEqual(len(g["functions"]), 4)
        self.assertEqual(g["calls"], [[0, 0], [0, 1], [0, 2], [1, 1], [2, 2], [3, 3]])
        self.assertEqual(len(build(unit(function(12, body=None)))["functions"]), 1)
        with self.assertRaises(ValueError):
            build(unit())

    def test_control_edges_and_loop_coverage(self):
        body = ast("IfStatement", condition=use(2), trueBody=ast("Break"),
                   falseBody=ast("Block", statements=[ast("Continue"), ast("Return", expression=use(3))]))
        loop = ast("ForStatement", body=body, condition=use(2), loopExpression=statement(use(3)))
        g = one(function(10, loop, ast("WhileStatement", condition=use(3), body=statement(use(3)))))
        for edge in ("for", "step", "if", "then", "else", "while"):
            self.assertTrue(links(g, edge))
        self.assertEqual(links(g, "self"), [(i, i) for i in range(len(g["nodes"]))])
        positions = [p for _, _, r, p in g["edges"] if r == "Sequential"]
        self.assertEqual(positions, list(range(len(positions))))
        self.assertTrue(all(p == -1 for _, _, r, p in g["edges"] if r != "Sequential"))

    def test_constructor_reference_and_named_return(self):
        constructor = function(2, kind="constructor", scope=1)
        create = call(ast("NewExpression", typeName=ast("UserDefinedTypeName",
                                                       referencedDeclaration=1)))
        ret = function(3, statement(create), ast("Return", expression=use(9)),
                       returnParameters=params(declaration(9)))
        graph = build(unit(constructor, ret))
        self.assertEqual(graph["calls"], [[0, 0], [1, 0], [1, 1]])
        g = graph["functions"][1]
        self.assertEqual(links(g, "value_from")[0][1], len(g["nodes"]) - 1)

    def test_long_binary_chain(self):
        expr = use(1)
        for _ in range(1200):
            expr = ast("BinaryOperation", operator="+", leftExpression=expr, rightExpression=use(2))
        g = one(function(8, statement(expr)))
        self.assertEqual(len(links(g, "right")), 1200)
        self.assertEqual(len(links(g, "left")), 1200)


if __name__ == "__main__":
    unittest.main()
