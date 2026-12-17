"""Identifier normalisation of a Solidity file, with a map from original byte offsets.

``normalize(source, declared)`` rewrites one whole file so that every name declared in it
(contracts, structs and enums, events, modifiers, functions, state variables, parameters and
locals: ``extract`` records them) is replaced by an alias of its kind (C1, T1, E1, M1, F1,
S1, V1, numbered by first occurrence). The alias is per name within the file, so every
definition and every reference of a name get the same alias; a name declared with two
kinds takes the first kind in ``KIND_ORDER``. Kept as they are: Solidity built-ins and
keywords (never declared), and the external API names in ``API_KEEP`` (standard token and
ownership interfaces, SafeMath and Address helpers), whose names carry their meaning.

Comments are removed (each becomes one space, or the newlines it spanned), string literals
become ``""``, and any other byte outside ASCII becomes ``?``. The result is plain ASCII.

``offsets[b]`` is the normalised character offset of original byte ``b`` (``len(source)+1``
entries), so a Slither source span [start, start+length) maps to
[offsets[start], offsets[start+length]).
"""
import re

VERSION = "normalize-v1"
KIND_ORDER = ("contract", "type", "event", "modifier", "function", "state", "local")
PREFIX = {"contract": "C", "type": "T", "event": "E", "modifier": "M", "function": "F", "state": "S", "local": "V"}
API_KEEP = frozenset("""
transfer transferFrom approve allowance balanceOf totalSupply name symbol decimals mint burn burnFrom
increaseAllowance decreaseAllowance safeTransfer safeTransferFrom safeApprove permit nonces
ownerOf setApprovalForAll isApprovedForAll getApproved tokenURI supportsInterface onERC721Received
balanceOfBatch safeBatchTransferFrom onERC1155Received onERC1155BatchReceived
owner transferOwnership renounceOwnership onlyOwner Ownable
add sub mul div mod tryAdd trySub tryMul tryDiv SafeMath
sendValue functionCall functionCallWithValue functionStaticCall functionDelegateCall isContract Address
deposit withdraw
fallback receive constructor
Transfer Approval ApprovalForAll OwnershipTransferred
ERC20 IERC20 ERC721 IERC721 ERC1155 IERC1155 IERC165 ERC165
""".split())

_TOKEN = re.compile(r"""
    (?P<line>//[^\n]*)
  | (?P<block>/\*.*?(?:\*/|\Z))
  | (?P<string>"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?)
  | (?P<name>[A-Za-z_$][A-Za-z0-9_$]*)
  | (?P<other>.)
""", re.S | re.X)


def aliases(declared):
    """{name: alias} for the declared names (``extract`` extras["declared"])."""
    kind_of = {}
    for kind in KIND_ORDER:
        for name in declared.get(kind, ()):
            if name and name not in API_KEEP:
                kind_of.setdefault(name, kind)
    return kind_of


def normalize(source, declared):
    """(normalised text, offsets) of ``source`` (bytes)."""
    text = source.decode("latin-1")               # one character per byte: offsets stay byte offsets
    kinds = aliases(declared)
    numbers, out, offsets, length = {k: 0 for k in KIND_ORDER}, [], [], 0
    names = {}
    for m in _TOKEN.finditer(text):
        piece, kind = m.group(0), m.lastgroup
        if kind in ("line", "block"):
            new = "\n" * piece.count("\n") or " "
        elif kind == "string":
            new = '""'
        elif kind == "name":
            if piece in kinds:
                if piece not in names:
                    k = kinds[piece]
                    numbers[k] += 1
                    names[piece] = f"{PREFIX[k]}{numbers[k]}"
                new = names[piece]
            else:
                new = piece
        else:
            new = piece if ord(piece) < 128 else "?"
        # every original byte of the token maps to the token's start, its end to the end
        offsets.extend([length] * len(piece))
        out.append(new)
        length += len(new)
    offsets.append(length)
    return "".join(out), offsets, names


def span(offsets, start, length):
    """The normalised [begin, end) of an original byte span."""
    return offsets[start], offsets[start + length]
