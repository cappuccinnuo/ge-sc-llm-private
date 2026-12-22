"""EHLR-Select budget allocation and the stratified random comparator (docs/stage2_n3v2.md 4)."""
import hashlib
import math
from collections import defaultdict

import numpy as np

RHO1 = 0.4          # round-1 share of the budget
KAPPA = 0.3         # minimum round-2 share per task


def budgets(inventory_seconds, concurrency, remaining_seconds, fraction):
    """Independent per-category limits in predicted serial seconds for each arm.

    The arms share round 1 and can request disjoint round-2 sets. Only a tight
    wall-clock ceiling can change the nominal fraction, and only downwards.
    """
    if not (0 < fraction < 1 and math.isfinite(concurrency) and concurrency > 0):
        raise ValueError("Invalid selection fraction or teacher throughput")
    if not math.isfinite(remaining_seconds) or remaining_seconds <= 0:
        raise ValueError("N3V2 teacher time budget exhausted")
    if not inventory_seconds or any(not math.isfinite(t) or t <= 0 for t in inventory_seconds.values()):
        raise ValueError("Expected a nonempty positive-cost training inventory for every category")
    nominal = {c: fraction * t for c, t in inventory_seconds.items()}
    union_wall = (2 - RHO1) * math.fsum(nominal.values()) / concurrency
    scale = min(1.0, remaining_seconds / union_wall)
    return {c: b * scale for c, b in nominal.items()}, scale


def strata(requests, rows):
    """(sampling family, request-length tertile) per request id."""
    chars = np.array([r["chars"] for r in requests]) if requests else np.zeros(0)
    cuts = np.quantile(chars, [1 / 3, 2 / 3]) if len(chars) else [0, 0]
    return {r["request"]: (rows[r["file"]]["family"], int(np.searchsorted(cuts, r["chars"], side="right")))
            for r in requests}


def stratified_random(requests, cost, budget, rows, seed, exclude=()):
    """Requests drawn uniformly within strata, each stratum's budget proportional to its cost.

    Within a stratum the seeded permutation is scanned once and a request is taken if it fits."""
    excluded = set(exclude)
    pool = [r for r in requests if r["request"] not in excluded]
    key = strata(pool, rows)
    groups = defaultdict(list)
    for r in pool:
        groups[key[r["request"]]].append(r["request"])
    total = sum(cost[r] for g in groups.values() for r in g)
    chosen, spent = [], 0.0
    if total <= 0 or budget <= 0:
        return chosen, spent
    for s in sorted(groups):
        ids = sorted(groups[s])
        share = budget * sum(cost[r] for r in ids) / total
        h = int(hashlib.sha256(repr((seed, s)).encode()).hexdigest()[:8], 16)
        order = np.random.default_rng(h).permutation(len(ids))
        used = 0.0
        for k in order:
            c = cost[ids[k]]
            if used + c <= share:
                chosen.append(ids[k])
                used += c
        spent += used
    # A stratum whose share is below one request's cost buys nothing in the first pass. Spend
    # what remains in one global seeded order, so small budgets are not silently left unused.
    selected = set(chosen)
    rest = sorted(r for g in groups.values() for r in g if r not in selected)
    h = int(hashlib.sha256(repr((seed, "rest")).encode()).hexdigest()[:8], 16)
    for k in np.random.default_rng(h).permutation(len(rest)):
        if spent + cost[rest[k]] <= budget:
            chosen.append(rest[k])
            spent += cost[rest[k]]
    return sorted(chosen), spent


def knapsack(values, cost, budget, taken):
    """Ratio greedy over positive values, compared with the best single affordable request; the
    better of the two (a 1/2-approximation for a modular objective under one budget)."""
    items = [(v / cost[r], v, r) for r, v in values.items() if v > 0 and r not in taken and cost[r] > 0]
    items.sort(key=lambda t: (-t[0], t[2]))
    greedy, used, value = [], 0.0, 0.0
    for _, v, r in items:
        if used + cost[r] <= budget:
            greedy.append(r)
            used += cost[r]
            value += v
    single = max(((v, r) for _, v, r in items if cost[r] <= budget), default=None)
    if single and single[0] > value:
        return [single[1]], cost[single[1]], single[0]
    return greedy, used, value


def request_values(requests, scores):
    """V_t(q) = sum of positive EHLR over q's objects, per task."""
    out = {t: {} for t in scores}
    for t, by_oid in scores.items():
        for r in requests:
            out[t][r["request"]] = sum(max(0.0, by_oid.get(q["oid"], 0.0)) for q in r["questions"])
    return out


def ehlr_round2(requests, round1, scores, cost, budget2):
    """Phase a: each task gets at least KAPPA * budget2; phase b: the sum on what remains."""
    values = request_values(requests, scores)
    taken, spent, log = set(round1), 0.0, {}
    for t in sorted(values):
        pick, used, value = knapsack(values[t], cost, KAPPA * budget2, taken)
        taken.update(pick)
        spent += used
        log[t] = {"requests": len(pick), "seconds": used, "value": value}
    combined = {r: sum(values[t].get(r, 0.0) for t in values) for r in values[next(iter(values))]} if values else {}
    pick, used, value = knapsack(combined, cost, budget2 - spent, taken)
    taken.update(pick)
    spent += used
    log["combined"] = {"requests": len(pick), "seconds": used, "value": value}
    return sorted(taken - set(round1)), spent, log
