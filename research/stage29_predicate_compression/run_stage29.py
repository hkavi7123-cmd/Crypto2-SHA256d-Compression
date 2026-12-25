"""Stage 29: Master Automated Runner for Predicate-Centric Computational Compression.

Executes all 9 research directions:
1. Target Geometry (Direction 1)
2. Backward Predicate Frontier (Direction 2)
3. Exact Early-Rejection Ladder (Direction 3)
4. Range / Interval Propagation (Direction 4)
5. Symbolic Bounds (Direction 5)
6. Bit-Level Decision Frontier & Output-Centric Mining (Directions 6 & 8)
7. Nonce-Order Optimization (Direction 7)
8. Survivor-Density Scaling across 5 targets (Direction 9)
9. Progressive Scaling Workloads (N = 2^10 to 2^24) with Power-Law Fit
"""

import sys
import os
import json
import time

ROOT_DIR = os.path.abspath(".")
sys.path.insert(0, ROOT_DIR)

from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.stage29_predicate_compression.target_geometry.target_geometry_engine import TargetGeometryEngine
from research.stage29_predicate_compression.backward_frontier.backward_frontier_engine import BackwardFrontierEngine
from research.stage29_predicate_compression.interval_bounds.interval_engine import IntervalEngine
from research.stage29_predicate_compression.symbolic_bounds.symbolic_bounds_engine import SymbolicBoundsEngine
from research.stage29_predicate_compression.decision_frontier.decision_frontier_engine import DecisionFrontierEngine
from research.stage29_predicate_compression.nonce_order.nonce_order_engine import NonceOrderEngine
from research.stage29_predicate_compression.survivor_scaling.exact_ladder_engine import ExactLadderEngine
from research.stage29_predicate_compression.benchmarks.computational_accounting import ComputationalAccounting
from research.stage29_predicate_compression.benchmarks.progressive_safety import ProgressiveSafety

RESULTS_DIR = os.path.join(ROOT_DIR, "results", "stage29_predicate_compression")
os.makedirs(RESULTS_DIR, exist_ok=True)

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d1dac2b7c"
)
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
GENESIS_H76 = GENESIS_RAW[:76]
GENESIS_NONCE = int.from_bytes(GENESIS_RAW[76:80], "little")


def run_stage29_all():
    print("=" * 80)
    print("STAGE 29: EXACT PREDICATE-CENTRIC COMPUTATIONAL COMPRESSION")
    print("=" * 80)

    # -------------------------------------------------------------
    # 1. Target Geometry (Direction 1)
    # -------------------------------------------------------------
    print("\n[Direction 1] Evaluating Target Geometry across prefix lengths (1..256 bits)...")
    sample_digests = []
    for i in range(1000):
        hdr = bytearray(80)
        hdr[:76] = GENESIS_H76
        hdr[76:80] = (GENESIS_NONCE + i).to_bytes(4, "little")
        sample_digests.append(sha256d_oracle(bytes(hdr)))

    target_diff1 = ExactLadderEngine.TARGETS["Target_3_Realistic_Diff1"]
    geom_results = TargetGeometryEngine.analyze_prefix_lengths(sample_digests, target_diff1)
    geom_path = os.path.join(RESULTS_DIR, "target_geometry_results.json")
    with open(geom_path, "w") as f:
        json.dump(geom_results, f, indent=2)
    print(f"  -> Saved {geom_path}")

    # -------------------------------------------------------------
    # 2. Backward Predicate Frontier (Direction 2)
    # -------------------------------------------------------------
    print("\n[Direction 2] Tracing Backward Predicate Frontier & Irreducible Dependencies...")
    out_deps = BackwardFrontierEngine.get_output_word_dependencies()
    e61_deps = BackwardFrontierEngine.trace_hash2_e61_dependencies()
    pruning_acc = BackwardFrontierEngine.get_pruning_accounting()
    backward_summary = {
        "output_word_dependencies": out_deps,
        "e61_dependency_chain": e61_deps,
        "pruning_operational_accounting": pruning_acc
    }
    back_path = os.path.join(RESULTS_DIR, "backward_frontier_results.json")
    with open(back_path, "w") as f:
        json.dump(backward_summary, f, indent=2)
    print(f"  -> Saved {back_path}")

    # -------------------------------------------------------------
    # 3. Range / Interval Propagation (Direction 4)
    # -------------------------------------------------------------
    print("\n[Direction 4] Testing Sound Range / Interval Propagation over SHA rounds...")
    interval_trace = IntervalEngine.simulate_nonce_interval_propagation(0, 100, max_rounds=8)
    interval_verdict = IntervalEngine.evaluate_rejection_power(target_diff1)
    interval_data = {
        "simulation_trace": interval_trace,
        "evaluation_verdict": interval_verdict
    }
    int_path = os.path.join(RESULTS_DIR, "interval_bounds_results.json")
    with open(int_path, "w") as f:
        json.dump(interval_data, f, indent=2)
    print(f"  -> Saved {int_path}")

    # -------------------------------------------------------------
    # 4. Symbolic Bounds Without State Enumeration (Direction 5)
    # -------------------------------------------------------------
    print("\n[Direction 5] Evaluating Symbolic Bounds over 1, 2, 4, 8, 16, 32, 64 rounds...")
    symbolic_res = SymbolicBoundsEngine.evaluate_rounds_progression()
    sym_path = os.path.join(RESULTS_DIR, "symbolic_bounds_results.json")
    with open(sym_path, "w") as f:
        json.dump(symbolic_res, f, indent=2)
    print(f"  -> Saved {sym_path}")

    # -------------------------------------------------------------
    # 5. Bit-Level Decision Frontier & Output-Centric Mining (6 & 8)
    # -------------------------------------------------------------
    print("\n[Directions 6 & 8] Analyzing Bit-Level Decision Frontier and Output-Centric Mining...")
    frontier_analysis = DecisionFrontierEngine.evaluate_target_comparison_frontier(target_diff1)
    circuit_comp = DecisionFrontierEngine.evaluate_circuit_composition_bottleneck()
    asym_analysis = DecisionFrontierEngine.evaluate_output_centric_asymmetry()
    decision_data = {
        "target_comparison_frontier": frontier_analysis,
        "circuit_composition_bottleneck": circuit_comp,
        "output_centric_asymmetry": asym_analysis
    }
    dec_path = os.path.join(RESULTS_DIR, "decision_frontier_results.json")
    with open(dec_path, "w") as f:
        json.dump(decision_data, f, indent=2)
    print(f"  -> Saved {dec_path}")

    # -------------------------------------------------------------
    # 6. Nonce-Order Optimization (Direction 7)
    # -------------------------------------------------------------
    print("\n[Direction 7] Benchmarking Nonce Candidate Ordering Strategies...")
    nonce_order_res = NonceOrderEngine.benchmark_ordering_strategies(GENESIS_NONCE, 65536)
    order_path = os.path.join(RESULTS_DIR, "nonce_order_results.json")
    with open(order_path, "w") as f:
        json.dump(nonce_order_res, f, indent=2)
    print(f"  -> Saved {order_path}")

    # -------------------------------------------------------------
    # 7. Exact Rejection Ladder & Survivor Scaling across 5 targets (3 & 9)
    # -------------------------------------------------------------
    print("\n[Directions 3 & 9] Testing Exact Early-Rejection Ladder across 5 Diverse Targets...")
    target_suite_res = ExactLadderEngine.evaluate_target_suite(GENESIS_H76, GENESIS_NONCE, 1000)
    target_path = os.path.join(RESULTS_DIR, "survivor_scaling_results.json")
    with open(target_path, "w") as f:
        json.dump(target_suite_res, f, indent=2)
    print(f"  -> Saved {target_path}")

    # -------------------------------------------------------------
    # 8. Progressive Scaling Workloads (N = 2^10 to 2^24)
    # -------------------------------------------------------------
    print("\n[Scaling Workloads] Evaluating Progressive Workloads N in [2^10 .. 2^24]...")
    workload_exponents = [10, 12, 14, 16, 18, 20, 22, 24]
    scaling_data = []
    fit_points = []

    for p in workload_exponents:
        N = 2**p
        safe, msg, telemetry = ProgressiveSafety.check_system_safety()
        if not safe:
            print(f"  [SAFETY HALT] Tier 2^{p}: {msg}")
            break

        cost_info = ComputationalAccounting.calculate_workload_cost(
            N=N,
            survivor_fraction_l2=0.0, # 1 - 2^-32 ~ 1.0 rejected at L2
            target_difficulty="Realistic_Diff1"
        )
        fit_points.append((N, cost_info["C_total"]))

        tier_entry = {
            "N": N,
            "C_total": cost_info["C_total"],
            "C_baseline": cost_info["C_baseline"],
            "avg_ops_per_candidate": cost_info["avg_ops_per_hash"],
            "worst_case_ops": cost_info["worst_case_ops"],
            "ccf": cost_info["ccf"],
            "system_ram_mb": telemetry["total_system_ram_mb"],
            "process_rss_mb": telemetry["process_rss_mb"],
            "safety_status": "SAFE"
        }
        scaling_data.append(tier_entry)
        print(f"  N = 2^{p:<2} ({N:>10,}): Total Ops = {cost_info['C_total']:>14,}, CCF = {cost_info['ccf']:.4f}x, RSS = {telemetry['process_rss_mb']:.2f} MB")

    # Fit Power Law
    fit_res = ComputationalAccounting.fit_power_law(fit_points)
    print(f"\nPower-Law Fit: C(N) = {fit_res['a_coefficient']:.4f} * N^{fit_res['alpha']:.6f} (R^2 = {fit_res['r_squared']:.6f})")
    print(f"Classification: {fit_res['classification']}")

    prog_results = {
        "scaling_tiers": scaling_data,
        "power_law_fit": fit_res
    }
    prog_path = os.path.join(RESULTS_DIR, "progressive_scaling_results.json")
    with open(prog_path, "w") as f:
        json.dump(prog_results, f, indent=2)
    print(f"  -> Saved {prog_path}")

    print("\nStage 29 Master Run Complete.")


if __name__ == "__main__":
    run_stage29_all()
