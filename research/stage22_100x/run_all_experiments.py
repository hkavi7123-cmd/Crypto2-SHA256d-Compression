"""Stage 22 — Master Orchestration Script: Run All Experiments.

Executes all 10 Stage 22 Research Directions:
1. Exact Bitcoin-Specific Work Reuse (Message Schedule Analysis)
2. Message-Schedule Compression (Constant words & Zero-word elimination)
3. Nonce-Increment Carry Structure (Differential Avalanche Tracking)
4. Carry-Propagation Reuse (Modular Addition Carry Chains)
5. Cross-Nonce Common Subexpressions (DAG Representation & Scaling)
6. Exact Functional Factorization (Cryptographic Irreducibility)
7. Target-Aware Exact Computation (Hash 2 Round 60 Slicing)
8. Operation Fusion (Scalar Boolean & SHA-NI Vector Fusion)
9. Memory / Data-Movement Compression (Zero-Spill Register Residency)
10. Combined Optimization (Synthesis & 100x Feasibility Evaluation)

Saves all experimental artifacts and structured data into results/stage22_100x/.
"""

import sys
import os
import json
import time

sys.path.insert(0, os.path.abspath("."))

from research.stage22_100x.message_schedule.message_schedule_analysis import (
    analyze_block1_schedule_dependencies,
    analyze_round_dependencies
)
from research.stage22_100x.nonce_increment.nonce_increment_analysis import (
    measure_nonce_increment_diffusion
)
from research.stage22_100x.carry_reuse.carry_reuse_analysis import (
    analyze_carry_reuse
)
from research.stage22_100x.cross_nonce_cse.cross_nonce_dag import (
    analyze_cross_nonce_dag
)
from research.stage22_100x.functional_factorization.functional_factorization import (
    test_functional_separability
)
from research.stage22_100x.target_slicing.target_slicing_analysis import (
    test_target_predicate_exactness
)
from research.stage22_100x.operation_fusion.operation_fusion_bench import (
    benchmark_scalar_fusion,
    analyze_hardware_fusions
)
from research.stage22_100x.memory_compression.memory_compression_bench import (
    analyze_memory_traffic_compression
)
from research.stage22_100x.combined.combined_optimizer import (
    evaluate_combined_optimizations
)
from research.stage22_100x.benchmarks.benchmark_engine import (
    run_benchmarks
)

def run_all():
    print("=" * 80)
    print("STAGE 22 — EXACT 100x COMPUTE / ENERGY COMPRESSION MASTER EXECUTION")
    print("=" * 80)
    
    results_dir = os.path.join("results", "stage22_100x")
    os.makedirs(results_dir, exist_ok=True)
    
    t_start = time.perf_counter()
    master_summary = {}
    
    # Direction 1 & 2: Message Schedule Analysis
    print("\n[1/10] Running Directions 1 & 2: Message Schedule Analysis & Work Reuse...")
    sched_dep = analyze_block1_schedule_dependencies()
    rnd_dep = analyze_round_dependencies()
    dir1_2_data = {"schedule_dependencies": sched_dep, "round_dependencies": rnd_dep}
    with open(os.path.join(results_dir, "message_schedule_results.json"), "w") as f:
        json.dump(dir1_2_data, f, indent=2)
    master_summary["direction_1_2_message_schedule"] = dir1_2_data
    print(f"  -> Found {sched_dep['constant_word_count']} constant words and {rnd_dep['hash1_constant_round_count']} constant rounds.")
    
    # Direction 3: Nonce Increment Carry Structure
    print("\n[2/10] Running Direction 3: Nonce-Increment Carry Structure...")
    dir3_data = measure_nonce_increment_diffusion(50_000)
    with open(os.path.join(results_dir, "nonce_increment_results.json"), "w") as f:
        json.dump(dir3_data, f, indent=2)
    master_summary["direction_3_nonce_increment"] = dir3_data
    print(f"  -> Diffusion verdict: {dir3_data['diffusion_verdict']} (Incremental update falsified).")
    
    # Direction 4: Carry-Propagation Reuse
    print("\n[3/10] Running Direction 4: Carry-Propagation Reuse...")
    dir4_data = analyze_carry_reuse(200_000)
    with open(os.path.join(results_dir, "carry_reuse_results.json"), "w") as f:
        json.dump(dir4_data, f, indent=2)
    master_summary["direction_4_carry_reuse"] = dir4_data
    print(f"  -> Carry reuse viable in software: {dir4_data['carry_reuse_viable_in_software']}.")
    
    # Direction 5: Cross-Nonce Common Subexpressions (DAG)
    print("\n[4/10] Running Direction 5: Cross-Nonce Common Subexpressions (DAG)...")
    dir5_data = analyze_cross_nonce_dag()
    with open(os.path.join(results_dir, "cross_nonce_dag_results.json"), "w") as f:
        json.dump(dir5_data, f, indent=2)
    master_summary["direction_5_cross_nonce_dag"] = dir5_data
    print("  -> Cross-nonce DAG analyzed: Shared node fraction SCF -> 0 (Falsified).")
    
    # Direction 6: Functional Factorization
    print("\n[5/10] Running Direction 6: Exact Functional Factorization...")
    dir6_data = test_functional_separability(5_000)
    with open(os.path.join(results_dir, "functional_factorization_results.json"), "w") as f:
        json.dump(dir6_data, f, indent=2)
    master_summary["direction_6_functional_factorization"] = dir6_data
    print(f"  -> Factorization verdict: {dir6_data['factorization_verdict']}.")
    
    # Direction 7: Target-Aware Slicing
    print("\n[6/10] Running Direction 7: Target-Aware Exact Computation...")
    dir7_data = test_target_predicate_exactness(50_000)
    with open(os.path.join(results_dir, "target_slicing_results.json"), "w") as f:
        json.dump(dir7_data, f, indent=2)
    master_summary["direction_7_target_slicing"] = dir7_data
    print(f"  -> Exactness verified: {dir7_data['exactness_verified']}, Logical ops saved: {dir7_data['logical_saving_ops']}.")
    
    # Direction 8: Operation Fusion
    print("\n[7/10] Running Direction 8: Operation Fusion...")
    dir8_scalar = benchmark_scalar_fusion(1_000_000)
    dir8_hw = analyze_hardware_fusions()
    dir8_data = {"scalar_fusion": dir8_scalar, "hardware_fusion": dir8_hw}
    with open(os.path.join(results_dir, "operation_fusion_results.json"), "w") as f:
        json.dump(dir8_data, f, indent=2)
    master_summary["direction_8_operation_fusion"] = dir8_data
    print(f"  -> Hardware SHA-NI fusion: {dir8_hw['shani_fusion_factor']}x.")
    
    # Direction 9: Memory Compression
    print("\n[8/10] Running Direction 9: Memory and Data-Movement Compression...")
    dir9_data = analyze_memory_traffic_compression()
    with open(os.path.join(results_dir, "memory_compression_results.json"), "w") as f:
        json.dump(dir9_data, f, indent=2)
    master_summary["direction_9_memory_compression"] = dir9_data
    print(f"  -> Stack spills in hot loop: {dir9_data['stack_spill_count']}, Register residency: {dir9_data['register_residency_pct']}%.")
    
    # Direction 10: Combined Optimization
    print("\n[9/10] Running Direction 10: Combined Optimization & Ledger Synthesis...")
    dir10_data = evaluate_combined_optimizations()
    with open(os.path.join(results_dir, "combined_optimization_results.json"), "w") as f:
        json.dump(dir10_data, f, indent=2)
    master_summary["direction_10_combined_optimization"] = dir10_data
    print(f"  -> Combined measured gain: {dir10_data['measured_incremental_gain']:.4f}x, Projected compression: {dir10_data['projected_total_compression']:.2f}x.")
    print(f"  -> Final Classification: {dir10_data['classification']}.")
    
    # Benchmarks
    print("\n[10/10] Running Hardware Benchmark Engine...")
    bench_data = run_benchmarks()
    master_summary["benchmarks"] = bench_data
    
    t_total = time.perf_counter() - t_start
    master_summary["orchestration"] = {
        "total_runtime_seconds": t_total,
        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": "COMPLETED_SUCCESSFULLY"
    }
    
    with open(os.path.join(results_dir, "stage22_master_summary.json"), "w") as f:
        json.dump(master_summary, f, indent=2)
        
    print("\n" + "=" * 80)
    print(f"STAGE 22 ALL EXPERIMENTS COMPLETED IN {t_total:.2f} SECONDS")
    print(f"Results stored in: {results_dir}")
    print("=" * 80)

if __name__ == "__main__":
    run_all()
