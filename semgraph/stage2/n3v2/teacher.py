"""Teacher prompts, constrained answers, cache and acquisition ledger (docs/stage2_n3v2.md 2, 7).

The prompt shows normalised code only: no file names, sources, labels, scores or category
names. Answers are constrained to ``{"answers": [{"q", "a", "ids"}]}`` with one item per
question, ``a`` in yes/no/unknown and ``ids`` among the request's statement IDs (at most
three). ``parse`` enforces each property's evidence rule; a yes without the required citation
becomes unknown and is counted. Responses are cached by a key over the prompt, schema, model
hash and decoding parameters, in a namespace of their own (never v1's cache).
"""
import hashlib
import json
import time
from pathlib import Path

from semgraph.stage2.n3v2 import properties as P

VERSION = "n3v2-teacher-v1"
ANSWER_TOKENS = 24
MAX_TOKENS = ANSWER_TOKENS * (8 + 2)          # MAX_Q + canary, with headroom
SYSTEM = ("You read Solidity code for program-analysis research. Answer each question with yes, no or unknown, "
          "using only the code shown. For yes or no, cite up to three statement IDs that justify the answer. "
          "Answer unknown when the code shown does not decide the question. Do not judge whether the code is "
          "correct or safe, and do not suggest changes.")


def parameters():
    from semgraph.stage2.teacher import llm
    return dict(llm.PARAMETERS, max_tokens=MAX_TOKENS)


def evidence_ids(request):
    return [s["id"] for s in request["statements"] + request["related"] + request["declarations"]]


def questions(request):
    out = list(request["questions"])
    if request.get("canary"):
        out.append(request["canary"])
    return out


def prompt(request):
    lines = []
    if request.get("header"):
        lines.append("Function: " + request["header"].strip())
    lines.append("Statements of this function:")
    lines += [f"{s['id']}: {(s['text'] or '').strip()}" for s in request["statements"]]
    if request["related"]:
        lines.append("Statements of other functions that write state read here:")
        lines += [f"{x['id']} (in {x['function']}): {(x['text'] or '').strip()}" for x in request["related"]]
    if request["declarations"]:
        lines.append("Declarations:")
        lines += [f"{d['id']}: {(d['text'] or '').strip()}" for d in request["declarations"]]
    lines.append("Questions:")
    lines += [f"{q['q']}: {q['text']}" for q in questions(request)]
    lines.append('Return {"answers": [{"q": ..., "a": "yes" | "no" | "unknown", "ids": [...]}]}, one answer per '
                 "question, in order.")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def schema(request):
    qs = [q["q"] for q in questions(request)]
    item = {"type": "object", "additionalProperties": False, "required": ["q", "a", "ids"],
            "properties": {"q": {"enum": qs}, "a": {"enum": ["yes", "no", "unknown"]},
                           "ids": {"type": "array", "maxItems": 3, "items": {"enum": evidence_ids(request)}}}}
    return {"type": "object", "additionalProperties": False, "required": ["answers"],
            "properties": {"answers": {"type": "array", "minItems": len(qs), "maxItems": len(qs), "items": item}}}


def cache_key(request, model_sha256, params):
    raw = json.dumps([VERSION, prompt(request), schema(request), model_sha256, params], sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def _rule_ok(q, ids):
    rule = P.BY_ID[q["prop"]].evidence if q["prop"] in P.BY_ID else ""
    if rule == "other":
        return any(i != q.get("anchor") for i in ids)
    if rule == "writer":
        return any(i.startswith("X") for i in ids)
    if rule == "any":
        return bool(ids)
    return True


def parse(request, response, stats=None):
    """{"answers": [per question], "canary": {...} or None}; answer 1/0/None (unknown or invalid)."""
    stats = stats if stats is not None else {}
    valid = set(evidence_ids(request))
    found = {}
    finish = response.get("finish_reason")
    if finish in ("length", "context_overflow"):
        stats[finish] = stats.get(finish, 0) + 1
    try:
        items = json.loads(response["content"])["answers"] if response.get("content") else []
    except (ValueError, KeyError, TypeError):
        stats["unparsable"] = stats.get("unparsable", 0) + 1
        items = []
    for it in items if isinstance(items, list) else []:
        if isinstance(it, dict) and it.get("q") not in found:
            found[it.get("q")] = it
    out = []
    for q in questions(request):
        it = found.get(q["q"])
        reason, value, ids = None, None, []
        if it is None:
            reason = "missing"
        else:
            ids = [i for i in (it.get("ids") or []) if i in valid]
            a = it.get("a")
            if a == "yes":
                value, reason = (1, None) if _rule_ok(q, ids) else (None, "evidence")
            elif a == "no":
                value = 0
            elif a == "unknown":
                reason = "unknown"
            else:
                reason = "invalid"
        if reason:
            stats[reason] = stats.get(reason, 0) + 1
        row = {"q": q["q"], "prop": q["prop"], "kind": q.get("kind", "stmt"), "value": value, "ids": ids,
               "reason": reason}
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
