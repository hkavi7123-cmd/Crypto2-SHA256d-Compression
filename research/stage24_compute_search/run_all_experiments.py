"""Stage 24 — Master Orchestration Script: Run All Compute-Search Experiments.

Executes all Stage 24 Research Tracks:
- Track A & B: Exact Nonce-Search Compression & Nonce Intervals
- Track C & D: Exact Output-Predicate Representation & Partitioning
- Track E: Exact Meet-in-the-Middle Decomposition
- Track F: Exact Backward Constraint Propagation
- Track G: Differential Structure & Invariant Search
- Track H: Multi-Nonce Symbolic Execution Growth
- Track I: Exact Range Arithmetic & Disjoint Interval Collapse
- Track K & L: System-Level Energy Minimization & Search Work Accounting
- Track M: Generalization Beyond Bitcoin
- Benchmarks: Cross-Stage Progression Table Generator

Saves all experimental artifacts and structured data into results/stage24_compute_search/.
"""

import sys
import os
import json
import time

sys.path.insert(0, os.path.abspath("."))

from research.stage24_compute_search.interval_search.interval_search import analyze_interval_diffusion
from research.stage24_compute_search.predicate_representation.predicate_representation import analyze_predicate_representation
from research.stage24_compute_search.meet_in_middle.meet_in_middle import analyze_meet_in_the_middle
from research.stage24_compute_search.backward_constraints.backward_constraints import analyze_backward_constraint_propagation
from research.stage24_compute_search.differential.differential_analysis import analyze_differential_structure
from research.stage24_compute_search.symbolic_nonce.symbolic_nonce import analyze_symbolic_execution_growth
from research.stage24_compute_search.range_arithmetic.range_arithmetic import analyze_range_arithmetic_collapse
from research.stage24_compute_search.system_energy.system_energy import analyze_system_energy_and_search
from research.stage24_compute_search.generalization.generalization_test import test_generalization_frontiers
from research.stage24_compute_search.benchmarks.benchmark_stage24 import generate_stage24_benchmark_table

def run_all_stage24():
    print("=" * 80)
    print("STAGE 24 — EXACT 100x SYSTEM-LEVEL COMPUTE / ENERGY COMPRESSION MASTER RUN")
    print("=" * 80)
    
    results_dir = os.path.join("results", "stage24_compute_search")
    os.makedirs(results_dir, exist_ok=True)
    
    t_start = time.perf_counter()
    master = {}
    
    # Track A & B
    print("\n[1/10] Running Track A & B: Nonce Interval & Search Compression...")
    res_ab = analyze_interval_diffusion()
    with open(os.path.join(results_dir, "track_a_b_interval_search.json"), "w") as f:
        json.dump(res_ab, f, indent=2)
    master["track_a_b_interval_search"] = res_ab
    print(f"  -> Interval pruning verdict: {res_ab['analysis']}")
    
    # Track C & D
    print("\n[2/10] Running Track C & D: Output-Predicate Representation & Partitioning...")
    res_cd = analyze_predicate_representation()
    with open(os.path.join(results_dir, "track_c_d_predicate_representation.json"), "w") as f:
        json.dump(res_cd, f, indent=2)
    master["track_c_d_predicate_representation"] = res_cd
    print(f"  -> Circuit complexity: {res_cd['circuit_complexity']['total_logic_gates']} gates ({res_cd['sat_solver_comparison']['verdict']})")
    
    # Track E
    print("\n[3/10] Running Track E: Exact Meet-in-the-Middle...")
    res_e = analyze_meet_in_the_middle()
    with open(os.path.join(results_dir, "track_e_meet_in_middle.json"), "w") as f:
        json.dump(res_e, f, indent=2)
    master["track_e_meet_in_middle"] = res_e
    print(f"  -> Meet-in-the-middle verdict: {res_e['mitm_verdict']}")
    
    # Track F
    print("\n[4/10] Running Track F: Exact Backward Constraint Propagation...")
    res_f = analyze_backward_constraint_propagation()
    with open(os.path.join(results_dir, "track_f_backward_constraints.json"), "w") as f:
        json.dump(res_f, f, indent=2)
    master["track_f_backward_constraints"] = res_f
    print(f"  -> Backward propagation verdict: {res_f['pruning_verdict']}")
    
    # Track G
    print("\n[5/10] Running Track G: Differential Structure & Invariant Search...")
    res_g = analyze_differential_structure(25_000)
    with open(os.path.join(results_dir, "track_g_differential.json"), "w") as f:
        json.dump(res_g, f, indent=2)
    master["track_g_differential"] = res_g
    print(f"  -> Differential invariants found: {res_g['deterministic_invariants_count']} ({res_g['differential_verdict']})")
    
    # Track H
    print("\n[6/10] Running Track H: Multi-Nonce Symbolic Execution Growth...")
    res_h = analyze_symbolic_execution_growth()
    with open(os.path.join(results_dir, "track_h_symbolic_nonce.json"), "w") as f:
        json.dump(res_h, f, indent=2)
    master["track_h_symbolic_nonce"] = res_h
    print(f"  -> Symbolic degree saturation: Round {res_h['anf_saturation_round']} ({res_h['symbolic_verdict']})")
    
    # Track I
    print("\n[7/10] Running Track I: Exact Range Arithmetic Collapse...")
    res_i = analyze_range_arithmetic_collapse()
    with open(os.path.join(results_dir, "track_i_range_arithmetic.json"), "w") as f:
        json.dump(res_i, f, indent=2)
    master["track_i_range_arithmetic"] = res_i
    print(f"  -> Exact range collapse round: Round {res_i['exact_range_collapse_round']} ({res_i['memory_growth_verdict']})")
    
    # Track K & L
    print("\n[8/10] Running Track K & L: System Energy Minimization & Search Work Accounting...")
    res_kl = analyze_system_energy_and_search()
    with open(os.path.join(results_dir, "track_k_l_system_energy.json"), "w") as f:
        json.dump(res_kl, f, indent=2)
    master["track_k_l_system_energy"] = res_kl
    print(f"  -> CCF: {res_kl['compression_factors']['ccf_computational']:.2f}x | ECF Peak: {res_kl['compression_factors']['ecf_whole_package_peak']:.2f}x | ECF 30-trial: {res_kl['compression_factors']['ecf_whole_package_median']:.2f}x")
    print(f"  -> Core-only PP0: {res_kl['compression_factors']['ecf_core_only_pp0']:.2f}x")
    
    # Track M
    print("\n[9/10] Running Track M: Generalization Beyond Bitcoin...")
    res_m = test_generalization_frontiers()
    with open(os.path.join(results_dir, "track_m_generalization.json"), "w") as f:
        json.dump(res_m, f, indent=2)
    master["track_m_generalization"] = res_m
    print(f"  -> Generalization taxonomy: {res_m['taxonomy']['overall_classification']}")
    
    # Benchmarks
    print("\n[10/10] Compiling Cross-Stage Historical Progression Table...")
    res_prog = generate_stage24_benchmark_table()
    with open(os.path.join(results_dir, "progression_table.json"), "w") as f:
        json.dump(res_prog, f, indent=2)
    master["progression_table"] = res_prog
    
    t_total = time.perf_counter() - t_start
    master["orchestration"] = {
        "total_runtime_seconds": t_total,
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": "COMPLETED_SUCCESSFULLY"
    }
    
    with open(os.path.join(results_dir, "stage24_master_summary.json"), "w") as f:
        json.dump(master, f, indent=2)
        
    print("\n" + "=" * 80)
    print(f"STAGE 24 ALL EXPERIMENTS COMPLETED IN {t_total:.2f} SECONDS")
    print(f"Results stored in: {results_dir}")
    print("=" * 80)

if __name__ == "__main__":
    run_all_stage24()
