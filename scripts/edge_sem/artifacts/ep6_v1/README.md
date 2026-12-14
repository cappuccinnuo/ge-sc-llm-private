# EP6 artifacts and execution record

New files are created exclusively. The commands below record prior execution. Do not regenerate outputs in existing directories.
The mando environment used an empty CUDA_VISIBLE_DEVICES with PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64.
EDGESEM_EP6_PROBE points to real_cpu.json in this directory for the actual CPU receipt. Other tests reuse the receipt.

    python -B -m scripts.edge_sem.recon.ep6_common
    /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep6_anon_run
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_build_f4_guards.py::test_archived_ep2_is_explicit_and_current_loader_still_rejects scripts/edge_sem/tests/test_build_f4_model.py::test_real_g4r_empty_and_added_edges scripts/edge_sem/tests/test_ep6_archive.py
    /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep6_prereq attributes
    /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep6_v1/attributes
    /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep6_compilers
    /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep6_coverage
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
    /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep6_prereq f4
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests scripts/DFG/dfg_v2/tests
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_hgt_edge.py scripts/edge_sem/tests/test_ep6_delta.py
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_build_f4_calls.py
    python -B -m scripts.edge_sem.recon.ep6_report
    python -B -m scripts.edge_sem.recon.ep6_verify

Failure records are included. The final experiments will move to a server. Local constraints do not determine the final GPU memory budget.

The definitive report and verification records are documentation_revision1/summary.json and documentation_revision1/verification.json. This revision corrects the expected fallback count in the handover draft and adds not_in_graph evidence. Earlier summaries, receipts and drafts are retained. Training and attribute computations remain unchanged.
