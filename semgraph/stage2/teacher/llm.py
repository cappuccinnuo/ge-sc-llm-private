"""The LLM teacher: a frozen local model fills the schema for each request's candidate uses.

Model: the GGUF pinned as ``teacher`` in ``models.lock.json`` (Qwen2.5-Coder-7B-Instruct,
Q4_K_M by default), through llama-cpp-python, greedy, with the response constrained to the
request's JSON schema (``schema.response_schema``: only its anchors, operands, values and
statement IDs can appear). Responses are cached by the prompt, the model file's SHA-256 and
the decoding parameters, so a run resumes and a cached response is never regenerated.

Prompts contain normalised code (``names="normalized"``) or the original source slices
(``names="original"``, for the renaming check on a sample); never comments, file names,
source names, category names or labels. The task excludes vulnerability judgements.

Every record is validated (``schema.validate``): a field citing an ID that was not supplied
or holding a value outside the vocabulary is dropped and counted; nothing invalid reaches
training. Generation statistics (tokens, seconds) give the cost (gate G7).
"""
import hashlib
import json
import time
from pathlib import Path

from semgraph.stage2.teacher import schema

VERSION = "teacher-llm-v1"
PARAMETERS = dict(n_ctx=8192, n_gpu_layers=-1, n_batch=512, n_threads=8, temperature=0.0, top_k=1, seed=0,
                  max_tokens=3072, repeat_penalty=1.0)

SYSTEM = ("You annotate Solidity code for program-analysis research. For each candidate use (a statement "
          "that reads an operand) you describe, from the code shown only, the operand's role in that use, what "
          "the statement does with it (purpose), and what the statement's result affects (effect). Choose values "
          "only from the allowed lists. Cite, for every value, the statement IDs that support it. Answer "
          "\"unknown\" (role, purpose) or an empty list (effect) when the code shown does not justify a value. "
          "Do not judge whether code is correct, vulnerable or safe, and do not suggest changes.")

GLOSSARY = {
    "role": "amount: a quantity moved or computed; scale_factor: multiplies or divides another quantity; bound: a "
            "limit compared against; counter: counts events or iterations; time_point: a moment or duration; "
            "account: an address acting or receiving; flag: an on/off state; running_total: a stored sum updated "
            "over time; identifier: a key into stored data; other",
    "purpose": "proportional_adjustment, increment, decrement, comparison_guard (a condition that stops or "
               "branches), authorization_check (compares the caller), time_check, value_transfer, state_update, "
               "iteration (loop control), lookup, other",
    "effect": "changes_stored_value, gates_execution, sends_value, calls_external, emits_record, returned",
}


def prompt(request, names="normalized"):
    key = "text" if names == "normalized" else "original"
    lines = []
    header = request["header"] if names == "normalized" else request["header_original"]
    if header:
        lines.append("Function: " + header.strip())
    lines.append("Statements of this function:")
    lines += [f"{s['id']}: {(s[key] or '').strip()}" for s in request["statements"]]
    if request["related"]:
        lines.append("Statements of other functions that write the state variables read here:")
        lines += [f"{x['id']} (in {x['function']}): {(x[key] or '').strip()}" for x in request["related"]]
    if request["declarations"]:
        lines.append("Declarations:")
        lines += [f"{d['id']}: {(d[key] or '').strip()}" for d in request["declarations"]]
    lines.append("Candidate uses (anchor statement reads operand):")
    for u in request["uses"]:
        operand = u["operand"] if names == "normalized" else u["operand_original"]
        lines.append(f"- {u['anchor']} reads {operand}")
    lines.append("Allowed values:")
    lines += [f"{f}: {g}" for f, g in GLOSSARY.items()]
    lines.append('Return {"records": [...]}, one record per candidate use, in the order listed.')
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def ids(request, names="normalized"):
    evidence = [s["id"] for s in request["statements"] + request["related"] + request["declarations"]]
    operands = sorted({u["operand"] if names == "normalized" else u["operand_original"] for u in request["uses"]})
    anchors = sorted({u["anchor"] for u in request["uses"]})
    return anchors, operands, evidence


def cache_key(messages, model_sha256, parameters, response_schema):
    raw = json.dumps([VERSION, schema.VERSION, messages, model_sha256, parameters, response_schema], sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


class LlamaBackend:
    def __init__(self, path, parameters=PARAMETERS, *, device="auto"):
        if device in ("auto", "cuda"):
            from semgraph.stage2.device import resolve
            device = resolve(device)
        import llama_cpp
        self.parameters = dict(parameters)
        placement = {}
        if device == "cpu":
            self.parameters["n_gpu_layers"] = 0
            placement["offload_kqv"] = False
        else:
            if not llama_cpp.llama_supports_gpu_offload():
                raise RuntimeError("Teacher generation needs a CUDA build of llama-cpp-python or --device cpu")
            # The default layer-splitting mode ignores main_gpu and spans other visible cards.
            placement.update(split_mode=llama_cpp.LLAMA_SPLIT_MODE_NONE, main_gpu=int(device.split(":")[1]))
        options = {k: self.parameters[k] for k in ("n_ctx", "n_gpu_layers", "n_batch", "n_threads", "seed")}
        self.model = llama_cpp.Llama(model_path=str(path), verbose=False, **options, **placement)

    def generate(self, messages, response_schema):
        start = time.monotonic()
        result = self.model.create_chat_completion(
            messages=messages, response_format={"type": "json_object", "schema": response_schema},
            **{k: self.parameters[k] for k in ("temperature", "top_k", "seed", "max_tokens", "repeat_penalty")})
        return {"content": result["choices"][0]["message"]["content"],
                "finish_reason": result["choices"][0]["finish_reason"], "usage": result.get("usage"),
                "seconds": time.monotonic() - start}


def shared_cache(category_folder):
    """The response cache shared by all categories of one variant (keys include model and decoding)."""
    return Path(category_folder).parent / "llm-cache"


def generate(requests, backend, model_sha256, cache_dir, names="normalized", log=print, limit=None):
    """[{"request", "producer", "record", ...}] for every candidate use of ``requests``."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    out, stats = [], {"requests": 0, "generated": 0, "cached": 0, "seconds": 0.0, "completion_tokens": 0,
                      "prompt_tokens": 0, "unparsable": 0, "truncated": 0, "context_overflow": 0}
    for n, request in enumerate(requests[:limit] if limit else requests):
        messages = prompt(request, names)
        anchors, operands, evidence = ids(request, names)
        rs = schema.response_schema(anchors, operands, evidence)
        key = cache_key(messages, model_sha256, backend.parameters if backend else PARAMETERS, rs)
        path = cache_dir / f"{key}.json"
        stats["requests"] += 1
        if path.exists():
            response = json.loads(path.read_text())
            stats["cached"] += 1
        else:
            try:
                response = backend.generate(messages, rs)
            except ValueError as exc:
                if "exceed context window" not in str(exc):
                    raise
                response = {"content": None, "finish_reason": "context_overflow", "seconds": 0.0}
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(response))
            tmp.replace(path)
            stats["generated"] += 1
        stats["seconds"] += response.get("seconds") or 0.0
        usage = response.get("usage") or {}
        stats["completion_tokens"] += usage.get("completion_tokens", 0)
        stats["prompt_tokens"] += usage.get("prompt_tokens", 0)
        out.extend(parse(request, response, names, stats))
        if (n + 1) % 100 == 0:
            log(f"  teacher {n + 1}/{len(requests)} ({stats['cached']} cached)")
    return out, stats


def parse(request, response, names, stats):
    """Validated records of one response, one entry per candidate use (missing: abstained)."""
    operand_key = "operand" if names == "normalized" else "operand_original"
    to_normalized = {u[operand_key]: u["operand"] for u in request["uses"]}
    candidates = {(u["anchor"], u[operand_key]) for u in request["uses"]}
    evidence = {s["id"] for s in request["statements"] + request["related"] + request["declarations"]}
    found, cited = {}, {}
    if response.get("finish_reason") == "context_overflow":
        stats["context_overflow"] += 1
    elif response.get("finish_reason") == "length":
        stats["truncated"] += 1
    try:
        records = json.loads(response["content"])["records"] if response.get("content") else []
    except (ValueError, KeyError, TypeError):
        stats["unparsable"] += 1
        records = []
    reasons_of = {}
    for record in records if isinstance(records, list) else []:
        clean, reasons = schema.validate(record if isinstance(record, dict) else {}, candidates, evidence)
        key = (record.get("anchor"), record.get("operand")) if isinstance(record, dict) else None
        if clean is not None and key not in found:
            clean["operand"] = to_normalized.get(clean["operand"], clean["operand"])
            found[key] = clean
            # Preserve the model's own citations before validation adds an implicit anchor.
            cited[key] = {f: list(record["fields"][f]["evidence"]) for f, v in clean["fields"].items()
                          if v["value"] != schema.UNKNOWN}
        reasons_of.setdefault(key, []).extend(reasons)
    out = []
    for u in request["uses"]:
        key = (u["anchor"], u[operand_key])
        out.append({"request": request["request"], "producer": "llm", "names": names, "record": found.get(key),
                    "abstained": key not in found, "reasons": reasons_of.get(key, []),
                    "use": [u["anchor"], u["operand"]], "cited": cited.get(key, {})})
    return out


def model_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()
