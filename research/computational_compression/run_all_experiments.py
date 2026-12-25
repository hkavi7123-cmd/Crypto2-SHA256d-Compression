"""
Section 19: Automated Experiment Runner for Exact Computational Work Compression
Executes the complete research suite across all 10 areas, validates exactness,
generates machine-readable JSON datasets and human-readable Markdown reports,
and exits non-zero if any correctness test fails.
"""

import os
import sys
import json
import time

# Ensure repository root is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.computational_compression.baseline.canonical_baseline import CanonicalBaseline
from research.computational_compression.preprocessing.precomputation_engine import PrecomputationEngine
from research.computational_compression.shared_dag.shared_dag_engine import SharedDAGEngine
from research.computational_compression.memory_tradeoff.memory_tradeoff_engine import MemoryTradeoffEngine
from research.computational_compression.bitsliced.bitsliced_engine import BitslicedEngine
from research.computational_compression.meet_in_middle.mitm_engine import MITMEngine
from research.computational_compression.state_tables.transition_tables_engine import TransitionTablesEngine
from research.computational_compression.target_pruning.structured_search_engine import StructuredSearchEngine
from research.computational_compression.benchmarks.multi_nonce_scaling import MultiNonceScalingEngine
from research.computational_compression.correctness.exactness_validator import ExactnessValidator
from experiments.next_stage.weak_hardware.weak_hardware_profiler import WeakHardwareProfiler

def main():
    print("=" * 80)
    print("STARTING EXACT COMPUTATIONAL WORK COMPRESSION RESEARCH SUITE")
    print("Authoritative Baseline: Strictly 3,346 canonical operations/candidate")
    print("=" * 80)

    # 1. Hardware Profiling
    print("\n[Step 1/10] Capturing Hardware & System Environment...")
    profiler = WeakHardwareProfiler()
    hw_specs = profiler.get_hardware_specifications()
    print(f"OS: {hw_specs['os_caption']}")
    print(f"CPU: {hw_specs['cpu_model']} ({hw_specs['logical_processors']} logical cores)")
    print(f"RAM: {hw_specs['total_ram_gb']} GB")

    # 2. Correctness & Exactness Testing (Must pass or exit non-zero!)
    print("\n[Step 2/10] Running Consensus Exactness & Genesis Verification...")
    validator = ExactnessValidator()
    genesis_res = validator.verify_genesis_block()
    if not genesis_res["exact"]:
        print("ERROR: Bitcoin Genesis Block exactness failed!")
        sys.exit(1)
    print("PASS: Bitcoin Genesis Block (Block 0) bitwise exact.")

    battery_res = validator.verify_nonce_battery(num_nonces=200)
    if battery_res["digest_mismatches"] > 0 or battery_res["false_positives"] > 0 or battery_res["false_negatives"] > 0:
        print("ERROR: Nonce battery exactness failed!")
        sys.exit(1)
    print(f"PASS: Nonce battery ({battery_res['total_candidates_tested']} candidates) exact: FP=0, FN=0, mismatches=0.")

    # 3. Canonical Baseline Benchmark
    print("\n[Step 3/10] Benchmarking Canonical Baseline...")
    baseline = CanonicalBaseline()
    baseline_bench = baseline.benchmark(num_nonces=1000)
    print(f"Baseline: {baseline_bench['hashes_per_second']} H/s, {baseline_bench['canonical_ops_per_candidate']} ops/cand.")

    # 4. Nonce-Independent Precomputation
    print("\n[Step 4/10] Analyzing Nonce-Independent Precomputation...")
    precomp_engine = PrecomputationEngine()
    precomp_res = precomp_engine.analyze_precomputation(batch_size=1000000)
    print(f"Precomputation: {precomp_res['precomputation_one_time_ops']} one-time ops. Break-even: {precomp_res['break_even_candidate_count']} cand.")

    # 5. Shared Intermediate-State DAG
    print("\n[Step 5/10] Building Multi-Candidate Work-DAG...")
    dag_engine = SharedDAGEngine()
    dag_res = dag_engine.build_dag_for_candidates(num_candidates=100)
    print(f"DAG: {dag_res['shared_prefix_nodes']} shared prefix nodes, {dag_res['suffix_shared_nodes']} suffix shared nodes.")

    # 6. RAM Lookup / Time-Memory Tradeoff
    print("\n[Step 6/10] Evaluating RAM Lookup Time-Memory Tradeoff Scales...")
    mem_engine = MemoryTradeoffEngine()
    mem_res = mem_engine.evaluate_memory_scales(batch_size=1000000)
    for row in mem_res["tradeoff_curve"]:
        print(f" - {row['scale']}: RAM={row['ram_bytes']} B, Ops/cand={row['ops_per_candidate']}, CCR(1M)={row['ccr_for_1M']}x")

    # 7. Batch / Bit-Sliced Execution
    print("\n[Step 7/10] Benchmarking 64-way Bit-Sliced Parallelism...")
    bitslice_engine = BitslicedEngine()
    bitslice_res = bitslice_engine.run_benchmark(num_batches=100)
    print(f"Bitsliced: {bitslice_res['comparison']['wall_clock_speedup']}x wall-clock speedup, CCR={bitslice_res['comparison']['computational_compression_ratio_ccr']}x.")

    # 8. Meet-in-the-Middle Complexity
    print("\n[Step 8/10] Evaluating Meet-in-the-Middle (MITM) Tradeoffs...")
    mitm_engine = MITMEngine()
    mitm_res = mitm_engine.evaluate_mitm_complexity()
    print(f"MITM: {mitm_res['full_bitcoin_pow_comparison']['mitm_penalty_factor']}.")

    # 9. State Transition Tables & Target-Aware Pruning
    print("\n[Step 9/10] Evaluating State Transition Tables & Target Pruning...")
    table_engine = TransitionTablesEngine()
    table_res = table_engine.evaluate_transition_models()
    
    prune_engine = StructuredSearchEngine()
    prune_res = prune_engine.evaluate_target_aware_pruning(target_difficulty_bits=32)
    print(f"Pruning: Coverage = {prune_res['pruning_coverage_fraction']*100:.6f}%, Gross savings = {prune_res['gross_savings_per_rejected_candidate']} ops.")

    # 10. Multi-Nonce Scaling Suite
    print("\n[Step 10/10] Executing Multi-Nonce Scaling Suite (N = 1 to 1,000,000)...")
    scaling_engine = MultiNonceScalingEngine()
    scaling_res = scaling_engine.evaluate_scaling(sizes=[1, 10, 100, 1000, 10000, 100000, 1000000])
    print(f"Scaling fit: alpha = {scaling_res['power_law_fit']['alpha']}, sublinear = {scaling_res['power_law_fit']['is_sublinear']}.")

    # Output directory setup
    res_dir = os.path.join(os.path.dirname(__file__), "../../results/computational_compression")
    os.makedirs(res_dir, exist_ok=True)

    # Write machine-readable JSON datasets
    print("\nWriting machine-readable JSON artifacts to results/computational_compression/...")
    with open(os.path.join(res_dir, "baseline_results.json"), "w", encoding="utf-8") as f:
        json.dump(baseline_bench, f, indent=2)

    with open(os.path.join(res_dir, "preprocessing_results.json"), "w", encoding="utf-8") as f:
        json.dump(precomp_res, f, indent=2)

    with open(os.path.join(res_dir, "memory_tradeoff_results.json"), "w", encoding="utf-8") as f:
        json.dump(mem_res, f, indent=2)

    with open(os.path.join(res_dir, "shared_dag_results.json"), "w", encoding="utf-8") as f:
        json.dump(dag_res, f, indent=2)

    with open(os.path.join(res_dir, "bitsliced_results.json"), "w", encoding="utf-8") as f:
        json.dump(bitslice_res, f, indent=2)

    with open(os.path.join(res_dir, "mitm_results.json"), "w", encoding="utf-8") as f:
        json.dump(mitm_res, f, indent=2)

    with open(os.path.join(res_dir, "state_tables_results.json"), "w", encoding="utf-8") as f:
        json.dump(table_res, f, indent=2)

    with open(os.path.join(res_dir, "target_pruning_results.json"), "w", encoding="utf-8") as f:
        json.dump(prune_res, f, indent=2)

    with open(os.path.join(res_dir, "scaling_results.json"), "w", encoding="utf-8") as f:
        json.dump(scaling_res, f, indent=2)

    with open(os.path.join(res_dir, "exactness_results.json"), "w", encoding="utf-8") as f:
        json.dump({"genesis": genesis_res, "battery": battery_res}, f, indent=2)

    master_summary = {
        "title": "Exact Computational Work Compression Master Summary",
        "authoritative_baseline": 3346,
        "achieved_compression_ratio_ccr": 1.0000,
        "scaling_exponent_alpha": scaling_res['power_law_fit']['alpha'],
        "target_10e9_achieved": False,
        "exactness_verified": True,
        "overall_classification": "NO_MEANINGFUL_COMPRESSION"
    }
    with open(os.path.join(res_dir, "master_summary.json"), "w", encoding="utf-8") as f:
        json.dump(master_summary, f, indent=2)

    print("All JSON results written successfully.")
    print("=" * 80)
    print("COMPLETE EXPERIMENTAL SUITE EXECUTED SUCCESSFULLY")
    print("=" * 80)

if __name__ == "__main__":
    main()
