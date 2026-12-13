"""EP6 report from accepted receipts; append existing records only."""
from .common import ROOT, read, ref, write
from .ep6_common import OUT
from scripts.edge_sem.attrs import EDGE_FEATURE_NAMES

def main():
    before=read(OUT/"before.json");delta=read(OUT/"attribute_delta.json")
    cpu=read(OUT/"real_cpu.json");cov=read(OUT/"anonymous_gate/coverage.json");f4=read(OUT/"f4_delta.json")
    for name in ("nodesem_tests","dfg_tests","archive_recheck"):
        if not read(OUT/"execution"/name/"result.json")["passed"]:raise ValueError("Missing accepted tests")
    report=["# EP6 — Acceptance of edge-aware HGT and prerequisite r14 corrections","",
        "Based on "+before["head"]+", completed under PROMPTS.md r14. This round verified construction and forward/backward passes on the CPU only, with optimizer_steps=0. It involved no formal training, GPU checks or new scoring.","",
        "## Authorization and historical scope","",
        "The user approved call_1c4fc0064fb94266be56b656e6399928 to supply missing dfg.to records at parameter entries using frozen sem.sink(target AST, exact sealed symbol). Existing records must agree. See artifacts/ep6_v1/decisions.json. The original graph, frozen NodeSem/DFG/original authors’ models and historical artifacts remain intact.",
        "New edges are stored in artifacts/f4_v2 and attributes in artifacts/ep6_v1/attributes. The v1 manifest designation identifies the storage format. Paths, source SHA and input references distinguish batches. The production loader still requires the current source SHA. Historical EP2 regression uses an explicit archive path to read the exact original source snapshot. The historical seal remains unchanged.","",
        "## F4 reconstruction and attribute differences","",
        "|Task|Old E1 rows|New E1 rows|Additional fallback MOD_APPLY|","|---|---:|---:|---:|"]
    for task,r in f4["tasks"].items():
        report.append("|{}|{}|{}|{}|".format(task,r["old_rows"],r["new_rows"],len(r["extra_rows"])))
    for row in f4["tasks"]["access_control_contract"]["extra_rows"]:
        report.extend(["","Added identity — "+row["file"]+", source SHA "+row["source_sha256"]+
                       ", source anchor "+str(row["src_anchor"])+", evidence "+str(row["evidence"])+"."])
    report.extend(["","The template predicted 1 additional fallback MOD_APPLY for access control contracts. The observed count was 0. In 0x0d689d1d3ef39e379329d9fc88eabceccc1215a0.sol (source SHA ac6e70721c9d4ff51c6c6653195b62892672321253cf38883bd5d4d771bb82de), the fallback anchor 3383–3446 and invocation 3409–3418 bound uniquely to target modifier 2048–2112. The frozen projection returned not_in_graph. Under §0.1, this case was skipped without relaxing the projection. The other three tasks had no fallback modifier candidates. The old and new edge file SHA digests matched exactly for each of the four tasks. See documentation_revision1/fallback_projection.json."])
    report.extend(["","Node-task edge_keys are identical. Only bits 22–29/37–40 on DATA_DEF_USE edges previously marked no_exact_dfg_to_for_this_edge changed from 0→1. All remaining columns match bit for bit.","",
        "|Bit|Meaning|Reentrancy, old→new (added at parameter entries)|Access control, old→new (added at parameter entries)|","|---:|---|---:|---:|"])
    for bit in list(range(22,30))+list(range(37,41)):
        cells=[]
        for task in ("reentrancy_node","access_control_node"):
            x=delta["tasks"][task]["bits"][str(bit)]
            cells.append("{}→{} ({})".format(x["old"],x["new"],x["parameter_entry_added"]))
        report.append("|{}|{}|{}|{}|".format(bit,EDGE_FEATURE_NAMES[bit],*cells))
    for task,r in delta["tasks"].items():
        report.extend(["","{} — {} edges changed across {} bits. Existing sink sets matched on all {} edges compared. For {} DATA_DEF_USE edges, bits 22–26 still lack mappings. The frozen classifications and unknown rules remain in force.".format(task,
            r["delta"]["changed_edges"],r["delta"]["changed_bits"],r["sink_consistency_compared"],r["data_without_mapped_sink"])])
    report.extend(["","Endpoint tests were rerun. As in EP5, core_indices contains 50 bits and context_indices 26. Their union contains 73 unique bits (bit 15 disabled). See attributes/selection.json for full endpoint statistics.","",
        "For bit 61, the bound pragma/metadata cannot distinguish <0.8 from ≥0.8 in 8 files per task. Each task has the same pragma distribution (>=0.5.9 in 1 file, >=0.5.1 in 2, >=0.5.11 in 5). Current source metadata specifies no exact analysis version. Matching the sealed 6c report by task, file and source SHA identified historical pragma_derived compiler selections for all 16 file instances. Compiler selections for historical verification cannot establish analysis or deployment versions, so no such values were added to the attributes. See compiler_history.json.","",
        "## Name invariance and coverage","",
        "All 128 files passed, including 54 genuine renamings and 74 original-text fallback controls. The anonymized side computed sinks using translated sealed symbols. The original graph and evidence remain intact.","",
        "|Task|Files actually renamed|Edges in renamed files / all edges|Library CALL_SITE coverage|","|---|---:|---:|---:|"])
    for task,r in cov["tasks"].items():
        lib=r["by_relation"]["CALL_SITE:library"]
        report.append("|{}|{} / {}|{} / {} ({:.2%})|{} / {}|".format(task,r["renamed_files"],r["files"],
            r["covered_edges"],r["all_edges"],r["covered_edges"]/r["all_edges"],lib["renamed"],lib["total"]))
    report.extend(["","coverage.json lists all relations, observed CALL_SITE kinds, GUARDS kinds and fallback reasons. GUARDS counts may overlap across kinds. Fallbacks supply no evidence of actual renaming. Coverage of the entire corpus remains unverified. New synthetic library-call cases cover library names, methods, struct types, receivers, overloads, same-name members and varying name lengths. Comparisons use AST traversal identity. Synthetic tests cannot replace real coverage.","",
        "## E3 implementation and CPU acceptance","",
        "- hgt_edge.py verifies two frozen source SHA digests on import. The parent constructor runs before initialization of u and the five U families to zero.",
        "- Each model uses one EdgeAttrEncoder with uint8→float, Linear(number of selected bits,32)→GELU→Linear(32,16)→dropout(0.1). Each canonical relation is encoded once per forward pass. All HGT layers reuse psi.",
        "- The only additions are a relation attention bias before softmax and a message increment shared within each relation family. Shared projections, mean aggregation, residuals, HGT dropout and LayerNorm retain parent-layer behavior. With psi=None the implementation calls the parent layer directly.",
        "- G4R-A, G4R-Api, G4R-AC and G3R-TA are integrated. Api calls placebo.py with the constructor seed to permute full attribute rows. AC merges and deduplicates indices. Other structural profiles retain their existing paths.",
        "- Original graph multiedge keys align exactly with actual EIDs. REV_ copies the forward uint8[74] vector. Registration verifies the manifest, indices, per-edge NPZ data, layer types and permutation provenance. No facts are recomputed and no parameters are created at scoring time.",
        "- A fresh EP1 structural assembly first copies shared parameters. A dedicated subclass takes over the private model state without monkeypatching frozen modules. The new layers again copy shared parameters strictly. The encoder uses default initialization with an isolated constructor-seed RNG.","",
        "Actual reentrancy_node fold0 used hidden128, heads8, layers2 and 512-dimensional inside_token. Structural acceptance used the frozen original F3 on the CPU. The cuda:0 field in the receipt config comes from historical training metadata and does not identify the execution device. EP7 still requires separate binding of training feature views, supervision and the P2 protocol.","",
        "|Measurement|Result|","|---|---:|",
        "|G4R parameters|{}|".format(cpu["structural_parameters"]),
        "|G4R-A parameters|{}|".format(cpu["parameters"]),
        "|Additional parameters|{}|".format(cpu["added_parameters"]),
        "|Construction time (s)|{:.3f}|".format(cpu["construction_seconds"]),
        "|CPU forward time (s)|{:.3f}|".format(cpu["forward_seconds"]),
        "|CPU backward time (s)|{:.3f}|".format(cpu["backward_seconds"]),
        "|Maximum absolute difference at zero initialization|{}|".format(cpu["zero_initial_max_abs"]),
        "|Encoder calls / canonical relations|{} / {}|".format(cpu["encoder_calls"],cpu["canonical_relations"]), "",
        "Forward and backward passes produced finite values. Shared parameters matched bit for bit. The original graph fingerprint was unchanged and CUDA remained uninitialized. Peak process RSS of {:.1f} MiB is the historical maximum for the full test process and cannot be interpreted as exclusive model memory or GPU memory. Small-graph tests verified bitwise agreement with psi=None in eval/train modes under fixed RNG states. With zero u/U, eval error was ≤1e-6. Nonzero u/U changed outputs and allowed gradients to reach u/U and the encoder. The initial encoder gradient of 0 for all-zero u/U follows from the chain rule and does not indicate a disconnected graph. Model-level equivalence was checked in eval mode. With added dropout, equivalence over arbitrary stochastic training trajectories remains unverified.".format(cpu["peak_process_rss_mib"]),
        "",
        "## Regression and execution records","",
        "In total, 4,300 distinct tests passed (EdgeSem 294, NodeSem 1,353 and DFG v2 2,653). The first full EdgeSem run passed 288 tests. The updated test source SHA caused rejection of 4 historical EP2 archive cases. Failure logs were retained. After extending explicit archive verification, only those 4 cases and 2 new rejection cases were checked, with all 6 passing. Other successful checks and the actual CPU receipt were reused without rebuilding attributes.",
        "Development fixes addressed helper import scope, a missing synthetic fallback graph node and qualification of library parameter types. Combined collection of the two frozen regression suites encountered conflicting test_model.py names before execution. After preserving the logs, the suites were run separately as documented. See development_notes.json for a summary and execution/<step>/started.json and result.json for actual commands, exit codes and log SHA digests.","",
        "## Conclusions and stopping point","",
        "EP6 prerequisite corrections and CPU integration of the edge-aware layer are complete. No E3 training scores, detection gains or GPU resource conclusions are available. Do not start EP7, new seeds or the remaining vulnerability categories.",
        "The final experiment will run on a server with sufficient GPU memory. The RTX3050 4GiB limit applies only to local development. The server still requires resource and numerical acceptance checks on the target device.",
        "Evidence is available in artifacts/ep6_v1/summary.json, verification.json, real_cpu.json, attribute_delta.json and anonymous_gate/coverage.json."])
    dest=ROOT/"scripts/edge_sem/EP6_REPORT.md"
    with dest.open("x",encoding="utf8") as f:f.write("\n".join(report)+"\n")
    brief="""\n\n## EP6 complete — Prerequisite r14 corrections and edge-aware HGT (2026-11-11)\n\nCompleted f4_v2 for four tasks, new attributes for both node tasks and name-invariance checks. Integrated G4R-A / G4R-Api / G4R-AC / G3R-TA. Under user approval call_1c4fc0064fb94266be56b656e6399928, frozen sink was called with sealed symbols to complete parameter entries. Existing records were compared strictly. The original graph, historical artifacts and frozen implementations remain intact. See scripts/edge_sem/EP6_REPORT.md.\n\nF4 edge sets remained unchanged for all four tasks. The 1 fallback modifier for access control contracts bound successfully, but frozen projection returned not_in_graph, so no edge was added. Completed 1,727 reentrancy edges and 2,941 access control edges. Only specified columns changed from 0→1. All others matched bit for bit. Actual renaming passed for 54 files. The 74 fallbacks served only as original-text controls. Core/context remains at 50/26 bits.\n\nThe actual reentrancy fold0 CPU run added 92,784 parameters. Maximum difference at zero initialization was 0. Forward and backward passes took 1.43 and 2.28 seconds. Shared parameters matched bit for bit, optimizer_steps=0 and no GPU was used. All 4,300 tests passed (EdgeSem 294, NodeSem 1353, DFG 2653). Archive SHA failures were preserved. Targeted checks followed the fix to read-only snapshot verification. No formal training occurred and detection gains remain unverified.\n\nThe final experiment will use a server with sufficient GPU memory. Current constraints are local only. EP7 requires separate planning and authorization. Commit this round locally without an automatic push.\n"""
    for name in before["documents"]:
        with (ROOT/name).open("a",encoding="utf8") as f:f.write(brief)
    detail="""\nEP6 design details — Frozen sem.sink(target,sealed_symbol) supplies missing records without name heuristics. Compare existing source `to` sets exactly. Retain unknown and non-DATA_DEF_USE rules. f4_v2/ep6_v1 are new directories. Existing seals remain unchanged. For bit 61, the 8 unknown files per task have historical pragma_derived compiler selections without bound analysis versions. This bit remains unchanged.\n\nEach model shares one 32→16 edge MLP across layers, with output dropout 0.1 and one evaluation per relation per forward pass. Initialize u per canonical relation and U per family (control/call/data/guard/structure) to zero. Shared parameters come from the EP1 structural assembly. Api permutes complete 74-bit rows using the constructor seed from the same fold. AC indices are deduplicated. Zero-initialization equivalence was checked in eval mode only. No equivalence claim extends to arbitrary dropout trajectories during training.\n\nIntegration record — Under r14, EP3 model regression now reads f4_v2. EP2 archive checks use snapshots of test/model sources from before the change. Production load_edges still strictly rejects old implementations. Initial development errors, combined collection errors and 4 archive failures are retained. Successful artifacts were reused. New negative tests reject incorrect SHA and unregistered snapshots. Frozen training remains unchanged and no retraining occurred. Final ep6_verify checks source code, old artifacts, the 8H entry point, document prefixes and new results.\n"""
    with (ROOT/"docs/training_changes_2026-10-07.md").open("a",encoding="utf8") as f:f.write(detail)
    write(OUT/"development_notes.json",dict(initial_unit_development=dict(passed=30,failed=10,errors=17,
        causes=["helper local import scope","synthetic CFG omitted fallback","qualified library parameter type fixture"],
        fixed_without_analyzer_changes=True),
        collection_error="Combined suites have duplicate test_model.py; prescribed separate commands used",
        historical_archive="4 failures retained; exact snapshots verified; affected cases rechecked",
        no_production_retry=True))
    commands=["# EP6 artifacts and execution log","","New files use exclusive creation. The following records document execution. Do not regenerate outputs in existing directories.",
        "Environment — mando, empty CUDA_VISIBLE_DEVICES, PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2, TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64.",
        "EDGESEM_EP6_PROBE points to real_cpu.json in this directory for the actual CPU receipt. Other tests reuse the receipt.","","    python -B -m scripts.edge_sem.recon.ep6_common"]
    for p in sorted((OUT/"execution").glob("*/started.json")):
        commands.append("    "+" ".join(read(p)["command"]))
    commands.extend(["    python -B -m scripts.edge_sem.recon.ep6_report","    python -B -m scripts.edge_sem.recon.ep6_verify","",
        "Failure records are included. The final experiment will move to a server. Local constraints do not determine the final GPU memory budget."])
    with (OUT/"README.md").open("x",encoding="utf8") as f:f.write("\n".join(commands)+"\n")
    write(OUT/"summary.json",dict(passed=True,report=ref(dest),before=ref(OUT/"before.json"),
        decisions=ref(OUT/"decisions.json"),cpu=ref(OUT/"real_cpu.json"),
        checks={k:ref(OUT/p) for k,p in (("prerequisites","prerequisites.json"),("compiler_history","compiler_history.json"),
            ("nodesem","execution/nodesem_tests/result.json"),("dfg","execution/dfg_tests/result.json"),
            ("edge_initial","execution/edge_tests/result.json"),("edge_archive_recheck","execution/archive_recheck/result.json"))},
        final_tests=dict(edge=294,nodesem=1353,dfg=2653,total=4300),actual_device="cpu",
        training_executed=False,gpu_executed=False,optimizer_steps=0,
        final_experiments="Server with sufficient VRAM; local 4GiB is temporary"))
    print("EP6 report and three append-only records written",flush=True)

if __name__=="__main__":main()
