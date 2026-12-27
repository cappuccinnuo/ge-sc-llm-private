"""Text rules that decide whether a tool-clean Wild contract may be a negative.

A tool-clean contract is not proof of safety. These rules reject a contract as a
negative for a category when its code holds a pattern that the category's own
positives are labelled for. They are deliberately broad: a match means "do not use
as a negative here", never "this contract is vulnerable".
"""
import re

_TOK = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*.*?\*/', re.S)
_HEAD = re.compile(r"\b(?:function\b\s*\w*|constructor|fallback|receive)\s*(?=\()|\bmodifier\s+\w+")
_DROPPED_CALL = re.compile(r"^(?!.*(?:\brequire\b|\bif\b|\bassert\b|\breturn\b|=)).*\.(?:send|call|delegatecall|callcode)\b", re.S)
_DROPPED_TOKEN = re.compile(r"^(?!return\b|require\b|if\b|assert\b|emit\b|super\.)[^=]*?[\w\)\]]\s*\.\s*(?:transfer|transferFrom)(?:\s*\.\s*(?:gas|value)\s*\([^)]*\))*\s*\([^;]*,[^;]*\)\s*$", re.S)
_TIME = re.compile(r"\b(?:now|block\s*\.\s*timestamp)\b")
_VALUE_CALL = re.compile(r"\.call\s*\.\s*value\s*\(|\.call\s*\{[^}]*value|\.callcode\s*\(")
_GUARD = re.compile(r"only\w*|require\s*\([^;]*msg\.sender|if\s*\([^;{]*msg\.sender|\bauth\b|isOwner", re.I)


def blank(text):
    """Comments replaced by spaces; line numbers and strings unchanged."""
    return _TOK.sub(lambda m: m.group(0) if m.group(0)[0] in "\"'" else re.sub(r"[^\n]", " ", m.group(0)), text)


def functions(text):
    """[(header, first line, last line, text without whitespace)] of functions and modifiers with a body."""
    b, out = blank(text), []
    for m in _HEAD.finditer(b):
        i, n = m.end(), len(b)
        while i < n and b[i] not in "{;":
            i += 1
        if i >= n or b[i] == ";":
            continue
        depth, j = 0, i
        while j < n:
            depth += (b[j] == "{") - (b[j] == "}")
            if depth == 0:
                break
            j += 1
        out.append((" ".join(m.group(0).split()), b.count("\n", 0, m.start()) + 1, b.count("\n", 0, j) + 1,
                    re.sub(r"\s+", "", b[m.start():j + 1])))
    return out


def _without_libraries(b):
    """Source text without ``library`` bodies (checked-arithmetic helpers live there)."""
    out, i = [], 0
    for m in re.finditer(r"\blibrary\s+\w+\s*\{|\bcontract\s+SafeMath\w*\s*\{", b):
        if m.start() < i:
            continue
        depth, j = 0, m.end() - 1
        while j < len(b):
            depth += (b[j] == "{") - (b[j] == "}")
            if depth == 0:
                break
            j += 1
        out.append(b[i:m.start()])
        i = j + 1
    return "".join(out) + b[i:]


def _loops(b):
    """Text of every for/while statement (header and body)."""
    for m in re.finditer(r"\b(?:for|while)\s*\(", b):
        depth, j = 0, m.end() - 1
        while j < len(b):
            depth += (b[j] == "(") - (b[j] == ")")
            if depth == 0:
                break
            j += 1
        k = j + 1
        while k < len(b) and b[k].isspace():
            k += 1
        if k < len(b) and b[k] == "{":
            depth, e = 0, k
            while e < len(b):
                depth += (b[e] == "{") - (b[e] == "}")
                if depth == 0:
                    break
                e += 1
        else:
            e = b.find(";", k)
        yield b[m.start():j + 1], b[k:e + 1]


def unchecked_low_level_calls(b):
    for s in re.split(r"[;{}]", b):
        s = s.strip()
        if _DROPPED_CALL.search(s):
            return "result of a low-level call or send dropped"
        if _DROPPED_TOKEN.search(s) and not re.match(r"(?:function|event|using)\b", s):
            return "result of a token transfer dropped"


def time_manipulation(b):
    # any use: a condition is often reached through a helper such as currentTime()
    if _TIME.search(b):
        return "block time used"


def front_running(b):
    for name, _, _, body in functions(b):
        if name == "function approve" and re.search(r"\w+\[(?:msg\.sender|_msgSender\(\))\]\[\w+\]=\w+;|_approve\(", body) \
                and not re.search(r"==0\)?\|\||\|\|\(?\w+\[[^]]*\]\[\w+\]==0", body):
            return "approve overwrites a non-zero allowance"
    if re.search(r"swapExact\w*\s*\(\s*[^,;]+,\s*0\s*,", b):
        return "swap accepts a zero minimum output"
    if re.search(r"\.\s*(?:getExpected(?:Price|Rate|Return)|\w*Swap(?:Output|Input)|executeTrade|swap\w*)\s*(?:\.\s*value\s*\([^)]*\)\s*)?\(", b):
        return "exchange trade (price limit not assessed)"


def denial_of_service(b):
    for head, body in _loops(b):
        if re.search(r"\.\s*length\b|\blength\b|count\b|total\w*", head, re.I):
            return "loop bounded by a growing length or counter"
        if re.search(r"\.\s*(?:transfer|send|call|transferFrom)\b", body):
            return "external call inside a loop"


def arithmetic(b):
    code = _without_libraries(b)
    code = re.sub(r"\b(?:for)\s*\([^)]*\)", " ", code)
    code = re.sub(r"\bconstant\b[^;{}()=]*=[^;]*;|\"[^\"\n]*\"|'[^'\n]*'", ";", code)
    code = re.sub(r"\d[\d_]*\s*\*\*?\s*(?:\(\s*)?(?:uint\d*\s*\(\s*)?\w+(?:\s*\))*(?:\s*\*\*\s*\w+)?", "1", code)
    if re.search(r"[\w\)\]]\s*(?:\+=|-=|\*=)", code):
        return "compound arithmetic outside a checked library"
    if re.search(r"[A-Za-z_\)\]][\w\)\]]*\s*[-+*]\s*[A-Za-z_\(]", code) or \
            re.search(r"\w\]\s*(?:\+\+|--)|\b\d+\s*-\s*[A-Za-z_]|[A-Za-z_]\w*\s*-\s*\d", code):
        return "unchecked arithmetic outside a checked library"


_CALL_OUT = re.compile(r"\.(?:transfer|transferFrom|send|call|safeTransfer|safeTransferFrom)\b")
_STATE_WRITE = re.compile(r"[;{})]\w+(?:\[[^;=]+\])+(?:=|\+=|-=)[^=]|[;{})]\w+(?:\+=|-=)[^=]")


def reentrancy(b):
    for _, _, _, body in functions(b):
        found = _CALL_OUT.search(body)
        if found and _STATE_WRITE.search(body, body.find(";", found.end())):
            return "state written after a transfer or call"
    if _VALUE_CALL.search(b):
        return "low-level call that forwards value and gas"
    if re.search(r"\.\s*(?:receiveApproval|tokenFallback|onERC721Received)\s*\(", b):
        return "callback into a caller-chosen contract"


_PUBLIC = re.compile(r"\bfunction\s+(\w+)\s*\(([^)]*)\)([^{;]*)\{")


def _unguarded(b, contracts):
    """Name of a public function, without modifier or caller check, that sets state from its arguments."""
    for m in _PUBLIC.finditer(b):
        name, arguments, head = m.groups()
        if name in contracts or re.search(r"\b(?:internal|private|view|constant|pure)\b", head):
            continue
        head = re.sub(r"\breturns\s*\([^)]*\)", "", head)
        if re.sub(r"\b(?:public|external|payable|virtual|override)\b", "", head).strip():
            continue                                     # a modifier: its content is not judged
        depth, j = 0, m.end() - 1
        while j < len(b):
            depth += (b[j] == "{") - (b[j] == "}")
            if depth == 0:
                break
            j += 1
        body = b[m.end() - 1:j + 1]
        if "msg.sender" in body or _GUARD.search(body):
            continue
        flat = re.sub(r"\s+", "", body)
        for argument in arguments.split(","):
            n = re.escape((argument.split() or [""])[-1])
            if n and (re.search(r"[;{}]\w+=%s;" % n, flat) or
                      re.search(r"\w+\[%s\]=\w+\[%s\](?:\.sub\(|-)|\w+\[%s\]-=" % (n, n, n), flat)):
                return name


def access_control(b):
    if re.search(r"\btx\s*\.\s*origin\b", b):
        return "tx.origin used"
    if re.search(r"\.\s*(?:delegatecall|callcode)\b|\bdelegatecall\s*\(", b):
        return "delegatecall used"
    if re.search(r"\becrecover\s*\(", b):
        return "signature check (replay and malleability not assessed)"
    for name, _, _, body in functions(b):
        if re.search(r"(?:selfdestruct|suicide)\(", body) and not _GUARD.search(body):
            return "unguarded selfdestruct"
        if re.search(r"(?:msg\.sender|_?to|owner)\.(?:transfer|send)\((?:this|address\(this\))\.balance", body) and not _GUARD.search(body):
            return "unguarded withdrawal of the balance"
    contracts = set(re.findall(r"\bcontract\s+(\w+)", b))
    if _unguarded(b, contracts):
        return "unguarded public function sets state from its arguments"
    for f in re.findall(r"\bfunction\s+(\w+)", b):
        if f not in contracts and f.lower() in {c.lower() for c in contracts}:
            return "misspelled constructor"


RULES = {f.__name__: f for f in (access_control, arithmetic, denial_of_service, front_running, reentrancy,
                                 time_manipulation, unchecked_low_level_calls)}


def rejections(text):
    """{category: reason} of the categories this contract may not serve as a negative for."""
    b = blank(text)
    return {c: r for c, r in ((c, rule(b)) for c, rule in RULES.items()) if r}
