"""Teacher prompts, constrained answers, cache and acquisition ledger (docs/stage2_n3v2.md 2.2, 7).

The prompt shows normalised code only: no file names, sources, labels, scores or category
names. The function's code appears once with ``/*Lk*/`` markers; ``H`` is its signature, ``X``
statements of other functions, ``D`` declarations. Every question is closed: "yes" when the code
shown establishes it, with one to three citations, "no" otherwise, with none. ``FORMAT`` selects
the answer form (protocol ``teacher.format``):

  binary   {"q", "a": yes|no, "ids"}                      (default)
  reason   {"q", "why": <= 120 chars, "a": yes|no, "ids"}  short reason before the answer
  abstain  {"q", "a": yes|no|unknown, "ids"}              unknown only for code not shown

Select25 round 1 had 4,131 unknowns in 5,483 property questions. The probe compares
three answer formats on the same questions. A closed negative is scoped to the view.
One fixed demonstration fixes the answer format and the use of H; it is invented code with
generic questions, never a dataset example. ``parse`` enforces each property's evidence rule on
"yes". Responses are cached by a key over the version, format, prompt, schema, model hash and
decoding parameters, in a namespace of their own.
"""
import hashlib
import json
import re
import time
from contextlib import contextmanager
from pathlib import Path

from semgraph.stage2.n3v2 import properties as P

VERSION = "n3v2-teacher-v2"
FORMATS = ("binary", "reason", "abstain")
ANSWER_TOKENS = {"binary": 24, "reason": 56, "abstain": 24}
FORMAT = "binary"
MAX_TOKENS = ANSWER_TOKENS[FORMAT] * (8 + 2)    # MAX_Q + canary, with headroom
WHY_CHARS = 120

SYSTEM = ("You answer questions about Solidity code for program-analysis research. The code of one function is "
          "shown once. Comments such as /*L3*/ mark statements; /*H*/ marks the function signature (its "
          "parameters, visibility and modifiers); X statements belong to other functions of the same contract and "
          "D lines declare state variables. Answer yes when the code shown establishes the property and cite "
          "one to three supporting IDs. For a question about one statement, cite that ID when it supplies "
          "the evidence. Use only the displayed code. Do not judge whether the code is correct or safe.")
CLOSED = (" If the displayed code does not establish the property, answer no with an empty ids list."
          " This is a claim about the displayed code only.")
EXTRA = {
    "binary": CLOSED,
    "reason": CLOSED + " Before each answer, give a reason of at most fifteen words.",
    "abstain": (" Answer unknown when necessary code is missing, for example a called function or modifier "
                "body. Cite the call if visible. Otherwise answer no with an empty ids list if the property "
                "does not hold."),
}

# One invented function and four generic questions: two yes, two no, one citing H.
DEMO_CODE = """Code:
/*H*/ function F1(uint V1) public
{
    /*L1*/ require(V1 > 0);
    /*L2*/ S1[msg.sender] = S1[msg.sender] + V1;
    /*L3*/ emit E1(msg.sender, V1);
}
Declarations:
/*D1*/ mapping(address => uint) S1"""
DEMO = [("Does L2 write to contract storage (a state variable)?", "yes", ["L2"],
         "L2 assigns to the state mapping S1."),
        ("Does L3 read the block timestamp or block number?", "no", [], "L3 only emits an event."),
        ("Can whoever calls this function choose a value used in L2?", "yes", ["H"],
         "V1 is a parameter of the public function."),
        ("Does L1 make a call to another contract or send Ether?", "no", [], "L1 is a require on V1.")]


def configure(fmt):
    """Select the answer format for every later prompt, schema, parse and cache key."""
    global FORMAT, MAX_TOKENS
    if fmt not in FORMATS:
        raise ValueError(f"Unknown teacher format {fmt!r}; expected one of {FORMATS}")
    FORMAT = fmt
    MAX_TOKENS = ANSWER_TOKENS[fmt] * (8 + 2)


@contextmanager
def using(fmt):
    old = FORMAT
    configure(fmt)
    try:
        yield
    finally:
        configure(old)


def parameters():
    from semgraph.stage2.teacher import llm
    return dict(llm.PARAMETERS, max_tokens=MAX_TOKENS)


def evidence_ids(request):
    head = ["H"] if request.get("header") else []
    return head + [s["id"] for s in request["statements"] + request["related"] + request["declarations"]]


def questions(request):
    out = list(request["questions"])
    if request.get("canary"):
        out.append(request["canary"])
    return out


def answer_enum():
    return ["yes", "no", "unknown"] if FORMAT == "abstain" else ["yes", "no"]


def _answer(q, a, ids, why):
    item = {"q": q}
    if FORMAT == "reason":
        item["why"] = why
    item.update(a=a, ids=ids)
    return item


def _instructions():
    item = '{"q": ..., ' + ('"why": ..., ' if FORMAT == "reason" else "") + '"a": ' + \
        " | ".join(f'"{a}"' for a in answer_enum()) + ', "ids": [...]}'
    return f'Return {{"answers": [{item}]}}, one answer per question, in order.'


def code_block(request):
    lines = ["Code:"]
    if request.get("header"):
        lines.append("/*H*/ " + request["header"].strip())
    lines.append(request["source"])
    if request["related"]:
        lines.append("Other functions of this contract that write state read here:")
        shown = None
        for x in request["related"]:
            if x["function"] != shown:
                shown = x["function"]
                lines.append((x.get("signature") or "function " + x["function"]) + ":")
            lines.append(f"    /*{x['id']}*/ {(x['text'] or '').strip()}")
    if request["declarations"]:
        lines.append("Declarations:")
        lines += [f"/*{d['id']}*/ {(d['text'] or '').strip()}" for d in request["declarations"]]
    return "\n".join(lines)


def _user(code, qs):
    return "\n".join([code, "Questions:"] + [f"{name}: {text}" for name, text in qs] + [_instructions()])


def prompt(request):
    demo_q = [(f"Q{k}", q) for k, (q, *_) in enumerate(DEMO, 1)]
    demo_a = {"answers": [_answer(f"Q{k}", a, ids, why) for k, (_, a, ids, why) in enumerate(DEMO, 1)]}
    real = [(q["q"], q["text"]) for q in questions(request)]
    return [{"role": "system", "content": SYSTEM + EXTRA[FORMAT]},
            {"role": "user", "content": _user(DEMO_CODE, demo_q)},
            {"role": "assistant", "content": json.dumps(demo_a)},
            {"role": "user", "content": _user(code_block(request), real)}]


def schema(request):
    qs = [q["q"] for q in questions(request)]
    props = {"q": {"enum": qs}}
    order = ["q"]
    if FORMAT == "reason":
        props["why"] = {"type": "string", "maxLength": WHY_CHARS}
        order.append("why")
    props.update(a={"enum": answer_enum()},
                 ids={"type": "array", "maxItems": 3, "items": {"enum": evidence_ids(request)}})
    order += ["a", "ids"]
    item = {"type": "object", "additionalProperties": False, "required": order,
            "properties": {k: props[k] for k in order}}
    return {"type": "object", "additionalProperties": False, "required": ["answers"],
            "properties": {"answers": {"type": "array", "minItems": len(qs), "maxItems": len(qs), "items": item}}}


def cache_key(request, model_sha256, params):
    raw = json.dumps([VERSION, FORMAT, prompt(request), schema(request), model_sha256, params], sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def _rule_ok(q, ids, texts):
    """Structural checks only. G4' judges whether the evidence supports the claim."""
    anchor = q.get("anchor")
    if q["prop"] in P.CANARIES:
        return anchor in ids
    rule = P.BY_ID[q["prop"]].evidence
    if rule == "writer":
        return any(i.startswith("X") for i in ids)
    local = any(i.startswith("L") and i != anchor for i in ids)
    own = texts.get(anchor) or ""
    if rule == "check":
        return local or (anchor in ids and bool(re.search(r"\b(?:require|assert)\s*\(", own)))
    if rule == "source":
        return (local or "H" in ids or any(i.startswith("X") for i in ids)
                or (anchor in ids and bool(re.search(r"\bmsg\s*\.\s*value\b", own))))
    return any(i.startswith("L") for i in ids)


def parse(request, response, stats=None):
    """{"answers": [per question], "canary": {...} or None}; answer 1/0/None.

    A yes needs citations that satisfy the property's rule. A canary yes cites its anchor.
    A no takes an empty citation list. Unknown, missing, invalid or rejected answers are None with a reason.
    """
    stats = stats if stats is not None else {}
    valid = set(evidence_ids(request))
    texts = {s["id"]: s.get("text") for s in request["statements"]}
    qs = questions(request)
    found = {}
    finish = response.get("finish_reason")
    if finish in ("length", "context_overflow"):
        stats[finish] = stats.get(finish, 0) + 1
    try:
        items = json.loads(response["content"])["answers"] if response.get("content") else []
    except (ValueError, KeyError, TypeError):
        stats["unparsable"] = stats.get("unparsable", 0) + 1
        items = []
    # The schema constrains each ID separately. It still allows duplicate IDs
    # and omissions. Do not turn a partial or ambiguous reply into supervision.
    if (not isinstance(items, list) or any(not isinstance(it, dict) for it in items)
            or [it.get("q") for it in items] != [q["q"] for q in qs]):
        if finish not in ("length", "context_overflow") and not stats.get("unparsable"):
            stats["malformed"] = stats.get("malformed", 0) + 1
    elif finish in ("stop", None):
        found = {it["q"]: it for it in items}
    else:
        stats["malformed"] = stats.get("malformed", 0) + 1
    out = []
    for q in qs:
        it = found.get(q["q"])
        reason, value, ids = None, None, []
        if it is None:
            reason = "missing"
        else:
            cited = it.get("ids")
            a = it.get("a")
            if (not isinstance(cited, list) or len(cited) > 3
                    or any(not isinstance(i, str) or i not in valid for i in cited)
                    or a not in answer_enum()
                    or (FORMAT == "reason" and (not isinstance(it.get("why"), str)
                                                or not it["why"].strip() or len(it["why"]) > WHY_CHARS))):
                reason = "invalid"
            else:
                ids = cited
                prop = P.BY_ID.get(q["prop"])
                if prop and prop.evidence == "writer" and not request["related"]:
                    reason = "context"
                elif a == "yes":
                    value, reason = (1, None) if _rule_ok(q, ids, texts) else (None, "evidence")
                elif a == "no":
                    value, reason = (None, "evidence") if ids else (0, None)
                else:
                    reason = "unknown"
        if reason:
            stats[reason] = stats.get(reason, 0) + 1
        row = {"q": q["q"], "prop": q["prop"], "kind": q.get("kind", "stmt"), "value": value, "ids": ids,
               "reason": reason}
        if it is not None and isinstance(it.get("why"), str):
            row["why"] = it["why"][:WHY_CHARS]
        if q is request.get("canary"):
            row.update(node=q["node"], expected=q["value"])
        elif q["kind"] == "stmt":
            row.update(node=q["node"], oid=q["oid"])
        else:
            row.update(nodes=q["nodes"], oid=q["oid"])
        out.append(row)
    canary = out.pop() if request.get("canary") else None
    return {"request": request["request"], "file": request["file"], "answers": out, "canary": canary}


class Teacher:
    """Cached generation with a ledger. ``backend`` has ``generate(messages, schema)`` or is a
    ``teacher.tuning.Replicas`` group (``run(jobs, tokens)``)."""

    def __init__(self, cache_dir, model_sha256, params, ledger, backend=None):
        self.cache = Path(cache_dir)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.model_sha256, self.params, self.ledger, self.backend = model_sha256, params, Path(ledger), backend

    def path(self, request):
        return self.cache / f"{cache_key(request, self.model_sha256, self.params)}.json"

    def cached(self, request):
        return self.path(request).is_file()

    def _store(self, path, response):
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(response))
        tmp.replace(path)

    def buy(self, requests, policy, round_, log=print, width=8, *, deadline=None):
        """Answers for ``requests`` in order; every logical purchase is a ledger row."""
        def serial(jobs):
            from semgraph.stage2.teacher import llm
            for p, q in jobs.items():
                if hasattr(self.backend, "model"):
                    self.backend.model.reset()
                yield p, llm.complete(self.backend, *q)

        out, done = [], 0
        for start in range(0, len(requests), width):
            part = requests[start:start + width]
            pending = {}
            ordered = []
            for r in part:
                p = self.path(r)
                new = p not in pending and not p.is_file()
                ordered.append((r, p, new))
                if new:
                    pending[p] = (prompt(r), schema(r))
            if pending:
                if self.backend is None:
                    raise RuntimeError(f"{len(pending)} uncached teacher requests and no backend (dry run)")
                if deadline is not None and time.monotonic() >= deadline:
                    raise TimeoutError("N3V2 teacher time budget exhausted before the next batch")
                if hasattr(self.backend, "run"):
                    # Start larger requests first to reduce the idle tail. Restore input order below.
                    jobs = dict(sorted(pending.items(), key=lambda i: -len(i[1][0][-1]["content"])))
                    results = self.backend.run(jobs, MAX_TOKENS)
                else:
                    results = serial(pending)
                got = set()
                for p, response in results:
                    if p not in pending or p in got:
                        raise RuntimeError("Unexpected or duplicate teacher response")
                    got.add(p)
                    self._store(p, response)
                if got != set(pending):
                    raise RuntimeError("Incomplete teacher response batch")
            with open(self.ledger, "a") as stream:
                for r, p, new in ordered:
                    response = json.loads(p.read_text())
                    stats = {}
                    parsed = parse(r, response, stats)
                    usage = response.get("usage") or {}
                    stream.write(json.dumps({
                        "time": time.time(), "policy": policy, "round": round_, "category": r["category"],
                        "request": r["request"], "key": p.stem, "new": new,
                        "seconds": response.get("seconds") or 0.0, "chars": r["chars"],
                        "questions": len(questions(r)), "prompt_tokens": usage.get("prompt_tokens", 0),
                        "completion_tokens": usage.get("completion_tokens", 0),
                        "finish": response.get("finish_reason"), "known": sum(a["value"] is not None
                                                                              for a in parsed["answers"]),
                        "stats": stats}) + "\n")
                    out.append(parsed)
            done += len(part)
            if done % 200 < width:
                log(f"  N3V2_TEACHER {policy}/{round_} {done}/{len(requests)}")
        return out


def replicas(path, device, params, width):
    """A parallel group of independent llama.cpp copies (teacher.tuning.Replicas)."""
    from semgraph.stage2.teacher.tuning import Replicas
    return Replicas(path, device, params, width)
