"""Regenerate the compact FastText table for Solidity node kinds, with fasttext 0.9.3."""
import argparse
from pathlib import Path

from .semantic import file_hash

# facebook/fasttext-en-vectors at a80392390daaee1a91000da45c376d512e1dc555.
FASTTEXT_SHA256 = "14c7167b130056944cbdc37b7451f055867fe9a4e3fed3bbc1ecc0e74f6763ca"
TYPES = """
ArrayTypeName Assignment BinaryOperation Block Break Conditional Continue
ContractDefinition DoWhileStatement ElementaryTypeName ElementaryTypeNameExpression
EmitStatement EnumDefinition EnumValue ErrorDefinition EventDefinition
ExpressionStatement ForStatement FunctionCall FunctionCallOptions FunctionDefinition
FunctionTypeName Identifier IdentifierPath IfStatement ImportDirective IndexAccess
IndexRangeAccess InheritanceSpecifier InlineAssembly Literal Mapping MemberAccess
ModifierDefinition ModifierInvocation NewExpression OverrideSpecifier ParameterList
PlaceholderStatement PragmaDirective Return RevertStatement SourceUnit StructDefinition
Throw TryCatchClause TryStatement TupleExpression UnaryOperation UncheckedBlock
UserDefinedTypeName UserDefinedValueTypeDefinition UsingForDirective VariableDeclaration
VariableDeclarationStatement WhileStatement
""".split()


def export(output, lookup):
    with output.open("w", encoding="ascii", newline="\n") as stream:
        for name in sorted(TYPES):
            stream.write(name + "\t" + " ".join("%.9g" % v for v in lookup(name)) + "\n")


if __name__ == "__main__":
    import fasttext
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if file_hash(args.model) != FASTTEXT_SHA256:
        raise ValueError("expected the full pinned English FastText crawl model")
    model = fasttext.load_model(str(args.model))
    export(args.output, model.get_word_vector)
