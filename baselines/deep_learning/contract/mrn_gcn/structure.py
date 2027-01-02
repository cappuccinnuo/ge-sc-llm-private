"""Produce one label-free nested graph from a benchmark source unit.

Liu et al. (2023), Table 1, Figures 8/11 and Sections 4.1–4.2. We read the
benchmark's compact solc AST. Each function has a local index space, an
entry-to-return statement chain and typed expression and data edges. Only
compiler declarations resolve direct calls. No global symbol dictionary,
function annotations or upstream positive-function replication is used.

For file-level evaluation include implemented modifiers as callable bodies
and keep signature-only declarations only if the file has no bodies. Each
outer node and each inner node has a self-loop. The inner loop is an
adapter choice so a tree node can retain its own features through message
passing. Bodies of imported source units never enter the target graph.
"""
import re


# Fixed compiler field names, in semantic order. Descriptions, comments,
# locations and user-chosen identifiers never become model inputs.
_FIELDS = {
    "BinaryOperation": (("leftExpression", "left"), ("rightExpression", "right")),
    "UnaryOperation": (("subExpression", "operand"),),
    "MemberAccess": (("expression", "MemberAccess"),),
    "FunctionCall": (("expression", "FunctionCall"), ("arguments", "argument")),
    "FunctionCallOptions": (("expression", "expression"), ("options", "option")),
    "ModifierInvocation": (("modifierName", "FunctionCall"), ("arguments", "argument")),
    "IndexAccess": (("baseExpression", "base"), ("indexExpression", "index")),
    "IndexRangeAccess": (("baseExpression", "base"), ("startExpression", "start"),
                         ("endExpression", "end")),
    "Conditional": (("condition", "if"), ("trueExpression", "then"), ("falseExpression", "else")),
    "TupleExpression": (("components", "item"),),
    "InlineAssembly": (("AST", "assembly"),),
    "YulBlock": (("statements", "statement"),),
    "YulVariableDeclaration": (("variables", "left"), ("value", "right")),
    "YulAssignment": (("variableNames", "left"), ("value", "right")),
    "YulFunctionCall": (("functionName", "FunctionCall"), ("arguments", "argument")),
    "YulFunctionDefinition": (("parameters", "argument"), ("body", "body"),
                              ("returnVariables", "return")),
    "YulExpressionStatement": (("expression", "expression"),),
    "YulIf": (("condition", "if"), ("body", "then")),
    "YulForLoop": (("pre", "init"), ("condition", "for"), ("body", "body"), ("post", "step")),
    "YulSwitch": (("expression", "switch"), ("cases", "case")),
    "YulCase": (("value", "value"), ("body", "body")),
}
_ELEMENTARY = re.compile(r"(?:u?int\d*|bytes?\d*|bool|string|address|u?fixed[\dx]*)")


def _type(t):
    """Retain elementary data types on edges, collapse user-defined names."""
    if isinstance(t, dict):
        kind = t["nodeType"]
        if kind != "ElementaryTypeName":
            return kind
        t = t.get("name")
    return t if isinstance(t, str) and _ELEMENTARY.fullmatch(t) else "type"


def _token(node):
    kind = node["nodeType"]
    if kind in ("Identifier", "IdentifierPath", "MemberAccess", "YulIdentifier", "YulTypedName"):
        return "str"
    if kind in ("Literal", "YulLiteral"):
        if node.get("kind") == "bool":
            return "true" if node.get("value") == "true" else "false"
        return "num" if node.get("kind") in ("number", "rational") else "str"
    if kind in ("BinaryOperation", "UnaryOperation"):
        return node["operator"]
    if kind == "ElementaryTypeNameExpression":
        return _type(node.get("typeName"))
    return kind


def _callee(expr):
    """Resolve direct calls and value-bearing call sites, including old solc syntax."""
    value = False
    while expr:
        kind = expr["nodeType"]
        if kind == "FunctionCallOptions":
            value |= "value" in expr.get("names", ())
            expr = expr["expression"]
        elif kind == "FunctionCall":
            option = expr["expression"]
            if (option["nodeType"] != "MemberAccess" or option.get("referencedDeclaration")
                    or option["memberName"] not in ("gas", "value")):
                break
            value |= option["memberName"] == "value"
            expr = option["expression"]
        elif kind == "NewExpression":
            expr = expr["typeName"]
        else:
            ref = expr.get("referencedDeclaration")
            if kind == "MemberAccess" and not ref and expr["memberName"] in ("send", "transfer"):
                value = True
            return ref, value
    return None, value


class _Function:
    def __init__(self):
        self.nodes = ["ENTRY"]
        self.edges = []
        self.pos = 0
        self.variables = {}
        self.uses = []
        self.callees = set()

    def add(self, parent, relation, name):
        index = len(self.nodes)
        self.nodes.append(name)
        if relation == "Sequential":
            self.edges.append([parent, index, relation, self.pos])
            self.pos += 1
        else:
            self.edges.append([parent, index, relation, -1])
        return index

    def declare(self, parent, declarations):
        targets = []
        for decl in declarations:
            if decl:  # Tuple destructuring may omit slots.
                index = self.add(parent, _type(decl.get("typeName")), "str")
                self.variables[decl["id"]] = index
                targets.append(index)
        return targets

    def assignment(self, parent, assign):
        if assign["nodeType"] == "VariableDeclarationStatement":
            targets = self.declare(parent, assign["declarations"])
            rhs = assign.get("initialValue")
            op = "="
        else:
            left = assign["leftHandSide"]
            if left["nodeType"] == "TupleExpression":
                targets = [self.expr(parent, "left", item) for item in left["components"] if item]
            else:
                targets = [self.expr(parent, "left", left)]
            rhs = assign["rightHandSide"]
            op = assign["operator"]
        if rhs:
            self.add(parent, "operator", op)
            start = self.expr(parent, "right", rhs)
            # The operands of the RHS in Fig. 8. A tuple conservatively
            # links each assigned variable to all RHS operands.
            for i in range(start, len(self.nodes)):
                if self.nodes[i] in ("str", "num", "true", "false"):
                    for target in targets:
                        self.edges.append([target, i, "compute_from", -1])

    def expr(self, parent, relation, node):
        """Depth-first walk. Use a stack for long chains of binary expressions."""
        if not isinstance(node, dict):
            return None
        first = len(self.nodes)
        stack = [(parent, relation, node)]
        while stack:
            src, rel, cur = stack.pop()
            index = self.add(src, rel, _token(cur))
            kind = cur["nodeType"]
            if kind == "Identifier":
                self.uses.append((index, cur.get("referencedDeclaration")))
            elif kind == "Assignment":
                self.assignment(index, cur)
            elif kind in ("FunctionCall", "ModifierInvocation"):
                callee = cur["expression" if kind == "FunctionCall" else "modifierName"]
                ref, value = _callee(callee)
                if ref is not None:
                    self.callees.add(ref)
                if value:
                    self.edges.append([index, 0, "fallback", -1])
            for key, edge in reversed(_FIELDS.get(kind, ())):
                children = cur.get(key)
                if isinstance(children, list):
                    stack.extend((index, edge, c) for c in reversed(children) if isinstance(c, dict))
                elif isinstance(children, dict):
                    stack.append((index, edge, children))
        return first

    def statement(self, parent, node, rel="Sequential"):
        if node is None:
            return parent
        kind = node["nodeType"]
        if kind in ("Block", "UncheckedBlock"):
            if kind == "UncheckedBlock":
                parent = self.add(parent, rel, kind)
                rel = "Sequential"
            for stmt in node["statements"]:
                parent = self.statement(parent, stmt, rel)
                rel = "Sequential"
            return parent
        if kind == "ExpressionStatement":
            index = self.add(parent, rel, "Statement")
            expr = node["expression"]
            if expr["nodeType"] == "Assignment":
                self.assignment(index, expr)
            else:
                self.expr(index, "expression", expr)
            return index

        index = self.add(parent, rel, kind)
        if kind == "VariableDeclarationStatement":
            self.assignment(index, node)
        elif kind == "IfStatement":
            self.expr(index, "if", node["condition"])
            self.statement(index, node.get("trueBody"), "then")
            self.statement(index, node.get("falseBody"), "else")
        elif kind in ("ForStatement", "WhileStatement", "DoWhileStatement"):
            self.statement(index, node.get("initializationExpression"), "init")
            self.expr(index, "for" if kind == "ForStatement" else "while", node.get("condition"))
            self.statement(index, node.get("body"), "body")
            self.statement(index, node.get("loopExpression"), "step")
        elif kind == "TryStatement":
            self.expr(index, "try", node["externalCall"])
            for clause in node["clauses"]:
                branch = self.add(index, "clause", "TryCatchClause")
                self.declare(branch, (clause.get("parameters") or {}).get("parameters", []))
                self.statement(branch, clause["block"])
        elif kind == "InlineAssembly":
            # Older compiler releases supply free text only. Retain a
            # statement token, never raw assembly, symbol names or comments.
            self.expr(index, "assembly", node.get("AST"))
        else:
            for key in ("expression", "eventCall", "errorCall"):
                self.expr(index, key, node.get(key))
        return index

    def graph(self, fn):
        entry = self.add(0, "Sequential", "Parameters")
        self.declare(entry, fn["parameters"]["parameters"])
        for item in fn.get("modifiers", ()):
            entry = self.expr(entry, "Sequential", item)
        tail = self.statement(entry, fn.get("body"))
        end = self.add(tail, "Sequential", "ReturnParameters")
        self.declare(end, (fn.get("returnParameters") or {}).get("parameters", []))
        # Resolve after the full walk so named return parameters are visible.
        for src, ref in self.uses:
            if ref in self.variables:
                self.edges.append([src, self.variables[ref], "value_from", -1])
        self.edges.extend([i, i, "self", -1] for i in range(len(self.nodes)))
        return {"nodes": self.nodes, "edges": self.edges}


def build(unit):
    """Construct MRFGs and caller-to-callee MRNG edges in stable source order."""
    if unit.get("nodeType") != "SourceUnit":
        raise ValueError("expected compact SourceUnit")
    definitions = []
    for item in unit["nodes"]:
        members = item["nodes"] if item["nodeType"] == "ContractDefinition" else (item,)
        for member in members:
            if member["nodeType"] in ("FunctionDefinition", "ModifierDefinition"):
                definitions.append(member)
    if not definitions:
        raise ValueError("no function or modifier declarations")
    selected = [fn for fn in definitions if fn.get("body") is not None] or definitions
    ids = {fn["id"]: i for i, fn in enumerate(selected)}
    if len(ids) != len(selected):
        raise ValueError("duplicate function declaration ID")
    for i, fn in enumerate(selected):
        if (fn.get("kind") == "constructor" or fn.get("isConstructor")) and "scope" in fn:
            ids[fn["scope"]] = i  # new and explicit base constructor calls
    graphs, calls = [], []
    for i, fn in enumerate(selected):
        local = _Function()
        graphs.append(local.graph(fn))
        targets = {ids[ref] for ref in local.callees if ref in ids}
        calls.extend([i, j] for j in sorted(targets | {i}))
    return {"functions": graphs, "calls": calls}
