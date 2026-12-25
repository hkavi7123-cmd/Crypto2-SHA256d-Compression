"""Stage 23 — Master Orchestration Script: Run All Experiments.

Executes all Stage 23 Research Tracks:
- Track A: Independent Validation of the Uncore Power Floor
- Track B: Energy/Performance Operating-Point Search
- Track C: Core Affinity Optimization
- Track D: Inter-Stream Pipeline Restructuring & Interleaving
- Track E: SHA-NI Instruction-Schedule Search & Port 0 Saturation
- Track F: Constant and Fixed-Data Handling Audit
- Track G: Second-Hash Optimization & Recurrence Analysis
- Track H: Exact Output Comparison Optimization
- Track I: Memory and Front-End Energy Analysis
- Track J: Microarchitectural Bottleneck Verification & Profiler
- Track K & L: Combined Operating-Point Synthesis & 30-Trial Statistical Validation
- Benchmarks: Side-by-Side Required Comparison Table Generator

Saves all experimental artifacts and structured data into results/stage23_100x/.
"""

import sys
import os
import json
import time

sys.path.insert(0, os.path.abspath("."))

from research.stage23_100x.energy_floor.validate_energy_floor import run_floor_test
from research.stage23_100x.operating_points.operating_point_search import run_operating_point_search
from research.stage23_100x.affinity.affinity_optimizer import analyze_affinity_optimization
from research.stage23_100x.interleaving.interleaving_analysis import analyze_interleaving
from research.stage23_100x.instruction_schedule.schedule_optimizer import analyze_instruction_schedule
from research.stage23_100x.constant_handling.constant_audit import audit_constants_and_fixed_data
from research.stage23_100x.second_hash.second_hash_analysis import analyze_second_hash_structure
from research.stage23_100x.output_compare.output_compare_bench import benchmark_target_comparison_strategies
from research.stage23_100x.frontend.frontend_energy_bench import analyze_frontend_energy
from research.stage23_100x.microarchitecture.bottleneck_profiler import profile_microarchitectural_bottleneck
from research.stage23_100x.combined.combined_stage23_optimizer import run_30_trial_combined_benchmark
from research.stage23_100x.benchmarks.benchmark_stage23 import generate_comparison_table

def run_all_stage23():
    print("=" * 80)
    print("STAGE 23 — EXACT 100x WHOLE-PACKAGE ENERGY COMPRESSION MASTER EXECUTION")
    print("=" * 80)
    
    results_dir = os.path.join("results", "stage23_100x")
    os.makedirs(results_dir, exist_ok=True)
    
    t_start = time.perf_counter()
    master = {}
    
    # Track A
    print("\n[1/12] Running Track A: Uncore Power Floor Validation...")
    res_a = run_floor_test()
    with open(os.path.join(results_dir, "track_a_energy_floor.json"), "w") as f:
        json.dump(res_a, f, indent=2)
    master["track_a_energy_floor"] = res_a
    print(f"  -> Active uncore power mean: {res_a['active_uncore_gap_mean_watts']:.2f} W ({res_a['status']})")
    
    # Track B
    print("\n[2/12] Running Track B: Operating-Point Search...")
    res_b = run_operating_point_search()
    with open(os.path.join(results_dir, "track_b_operating_points.json"), "w") as f:
        json.dump(res_b, f, indent=2)
    master["track_b_operating_points"] = res_b
    if res_b["best_operating_point"]:
        print(f"  -> Best operating point: {res_b['best_operating_point']['operating_point']} ({res_b['best_operating_point']['joules_per_hash']:.4e} J/hash)")
        
    # Track C
    print("\n[3/12] Running Track C: Core Affinity Optimization...")
    res_c = analyze_affinity_optimization()
    with open(os.path.join(results_dir, "track_c_affinity.json"), "w") as f:
        json.dump(res_c, f, indent=2)
    master["track_c_affinity"] = res_c
    print(f"  -> Optimal affinity: {res_c['optimal_core_cluster']} ({res_c['optimal_affinity_mask']})")
    
    # Track D
    print("\n[4/12] Running Track D: Inter-Stream Pipeline & Interleaving Analysis...")
    res_d = analyze_interleaving()
    with open(os.path.join(results_dir, "track_d_interleaving.json"), "w") as f:
        json.dump(res_d, f, indent=2)
    master["track_d_interleaving"] = res_d
    print(f"  -> Optimal interleaving: 2-way ({res_d['maximum_zero_spill_streams']} streams max zero-spill)")
    
    # Track E
    print("\n[5/12] Running Track E: SHA-NI Instruction Schedule & Port 0 Saturation...")
    res_e = analyze_instruction_schedule()
    with open(os.path.join(results_dir, "track_e_instruction_schedule.json"), "w") as f:
        json.dump(res_e, f, indent=2)
    master["track_e_instruction_schedule"] = res_e
    print(f"  -> Port 0 SHA-NI verdict: {res_e['port0_saturation_verdict']} ({res_e['cycles_per_hash_measured']:.2f} cycles/hash)")
    
    # Track F
    print("\n[6/12] Running Track F: Constant & Fixed-Data Handling Audit...")
    res_f = audit_constants_and_fixed_data()
    with open(os.path.join(results_dir, "track_f_constant_handling.json"), "w") as f:
        json.dump(res_f, f, indent=2)
    master["track_f_constant_handling"] = res_f
    print(f"  -> Hoisting audit verdict: {res_f['audit_verdict']}")
    
    # Track G
    print("\n[7/12] Running Track G: Second-Hash Optimization & Structural Analysis...")
    res_g = analyze_second_hash_structure()
    with open(os.path.join(results_dir, "track_g_second_hash.json"), "w") as f:
        json.dump(res_g, f, indent=2)
    master["track_g_second_hash"] = res_g
    print(f"  -> Second-hash verdict: {res_g['second_hash_verdict']} ({res_g['hardware_vector_speedup']:.1f}x faster in vector)")
    
    # Track H
    print("\n[8/12] Running Track H: Exact Output Comparison Optimization...")
    res_h = benchmark_target_comparison_strategies(500_000)
    with open(os.path.join(results_dir, "track_h_output_compare.json"), "w") as f:
        json.dump(res_h, f, indent=2)
    master["track_h_output_compare"] = res_h
    print(f"  -> High-word speedup vs full: {res_h['speedup_highword_vs_full']:.2f}x")
    
    # Track I
    print("\n[9/12] Running Track I: Memory and Front-End Energy Analysis...")
    res_i = analyze_frontend_energy()
    with open(os.path.join(results_dir, "track_i_frontend.json"), "w") as f:
        json.dump(res_i, f, indent=2)
    master["track_i_frontend"] = res_i
    print(f"  -> L1I occupancy: {res_i['l1i_occupancy_pct']:.2f}% ({res_i['verdict']})")
    
    # Track J
    print("\n[10/12] Running Track J: Microarchitectural Bottleneck Profiler...")
    res_j = profile_microarchitectural_bottleneck()
    with open(os.path.join(results_dir, "track_j_microarchitecture.json"), "w") as f:
        json.dump(res_j, f, indent=2)
    master["track_j_microarchitecture"] = res_j
    print(f"  -> Bottleneck profile: {res_j['bottleneck_verdict']} (Port 0: {res_j['topdown_breakdown']['port0_dispatch_utilization_pct']}%)")
    
    # Track K & L
    print("\n[11/12] Running Track K & L: Combined Synthesis & 30-Trial Statistical Validation...")
    res_kl = run_30_trial_combined_benchmark(30, 40_000_000)
    with open(os.path.join(results_dir, "track_k_l_combined.json"), "w") as f:
        json.dump(res_kl, f, indent=2)
    master["track_k_l_combined"] = res_kl
    print(f"  -> 30-trial median: {res_kl['statistical_distribution']['median_pkg_j_per_hash']:.4e} J/hash ({res_kl['compression_metrics']['whole_package_ecf_median']:.2f}x ECF)")
    print(f"  -> Core PP0: {res_kl['compression_metrics']['core_pp0_energy_j']:.4e} J/hash ({res_kl['compression_metrics']['core_pp0_compression_factor']:.2f}x PP0)")
    print(f"  -> Classification: {res_kl['target_100x_evaluation']['classification']}")
    
    # Benchmark Comparison Table
    print("\n[12/12] Generating Side-by-Side Required Comparison Table...")
    res_bench = generate_comparison_table()
    with open(os.path.join(results_dir, "comparison_table.json"), "w") as f:
        json.dump(res_bench, f, indent=2)
    master["comparison_table"] = res_bench
    
    t_total = time.perf_counter() - t_start
    master["orchestration"] = {
        "total_runtime_seconds": t_total,
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": "COMPLETED_SUCCESSFULLY"
    }
    
    with open(os.path.join(results_dir, "stage23_master_summary.json"), "w") as f:
        json.dump(master, f, indent=2)
        
    print("\n" + "=" * 80)
    print(f"STAGE 23 ALL EXPERIMENTS COMPLETED IN {t_total:.2f} SECONDS")
    print(f"Results stored in: {results_dir}")
    print("=" * 80)

if __name__ == "__main__":
    run_all_stage23()
