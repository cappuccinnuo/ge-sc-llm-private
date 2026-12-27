"""Source/target-stratified grouped splits for the deduplicated time task.

Keep entire original clone/project groups together. Each group is required in
the test set once and in the train set once; choose further groups by a
deterministic seeded greedy objective over per-source/target test counts.
No model predictions or performance enter the selection.
"""
import collections
import math
import random
from mandohgt import splits
from mandohgt import dataset_b

FAMILIES={"SolidiFI":"solidifi","SmartBugs-Wild-clean":"solidifi",
          "DAppSCAN":"dappscan","DAppSCAN-clean":"dappscan",
          "LLMAV":"llmav","LLMAV-clean":"llmav"}


def balanced_groups(groups, strata, repeats=20, dataset="B2R"):
    """groups: nonoverlapping lists of names; strata: name->stratum."""
    if repeats<2:
        raise ValueError("at least two repeats required")
    groups=sorted(tuple(sorted(g)) for g in groups)
    names=[n for g in groups for n in g]
    assert len(names)==len(set(names)) and set(names)==set(strata)
    totals=collections.Counter(strata.values())
    keys=sorted(totals)
    targets=[int(totals[k]*.3+.5) for k in keys]
    weights=[max(1,totals[k]) for k in keys]
    vectors=[]
    for g in groups:
        counts=collections.Counter(strata[n] for n in g)
        vectors.append(tuple(counts[k] for k in keys))
    order=list(range(len(groups)))
    random.Random(20261208).shuffle(order)
    forced_test={g:i%repeats for i,g in enumerate(order)}
    forced_train={g:(r+repeats//2)%repeats for g,r in forced_test.items()}
    def loss(v):
        return sum((a-b)**2/w for a,b,w in zip(v,targets,weights))
    exposure=collections.Counter()
    results=[]
    for r in range(repeats):
        rng=splits._rng(dataset,"grouped","balanced","time_manipulation",r)
        priority=list(range(len(groups)));rng.shuffle(priority)
        rank={g:i for i,g in enumerate(priority)}
        test={g for g in order if forced_test[g]==r}
        current=[sum(vectors[g][i] for g in test) for i in range(len(keys))]
        while True:
            before=loss(current);best=None
            for g in priority:
                if forced_test[g]==r or forced_train[g]==r:
                    continue
                sign=-1 if g in test else 1
                proposed=[v+sign*x for v,x in zip(current,vectors[g])]
                gain=before-loss(proposed)
                if gain<=1e-12:
                    continue
                tie=-exposure[g] if sign==1 else exposure[g]
                score=(gain,tie,-rank[g])
                if best is None or score>best[0]:
                    best=(score,g,proposed)
            if best is None:
                break
            _,g,current=best
            if g in test:test.remove(g)
            else:test.add(g)
        assert all(abs(a-b)<=max(2,math.ceil(.02*totals[k])) for a,b,k in zip(current,targets,keys)), (r,dict(zip(keys,current)),targets)
        testing=sorted(n for g in test for n in groups[g])
        training=sorted(set(names)-set(testing))
        assert .28<=len(testing)/len(names)<=.32
        assert training and testing and not set(training)&set(testing)
        exposure.update(test)
        results.append({"repeat":r,"train":training,"test":testing})
    assert all(0<exposure[g]<repeats for g in range(len(groups)))
    return results


def balanced_time(files, units, level, repeats, dataset="B2R"):
    rows={r["name"]:r for r in dataset_b.rows("time_manipulation",dataset=dataset)[0]}
    source=lambda r:r["pairs_with"] if dataset=="B2W" and not r["target"] else r["source"]
    strata={n:FAMILIES[source(rows[n])]+(":"+str(rows[n]["target"]) if level=="contract" else "") for n in files}
    results=balanced_groups([g for _,g in units],strata,repeats,dataset)
    return {"version":"mandohgt-splits-v2-time-balanced","dataset":dataset,"protocol":"grouped",
            "level":level,"category":"time_manipulation","train_rate":.7,"files":files,"repeats":results}
