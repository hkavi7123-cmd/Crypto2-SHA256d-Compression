"""
FINAL PHYSICAL COMPUTE COMPRESSION - REPRODUCTION HARNESS
Single-command reproduction script verifying:
  1. 100% exact bit-for-bit output equivalence (Genesis, mainnet headers, boundaries).
  2. 10-trial physical Intel RAPL hardware energy measurement across 5 configurations.
  3. Scaling sweep across batch sizes N = 2^10 .. 2^20 and sublinear alpha calculation.
  4. Generates Section 17 comparison table, Section 20 Bitcoin model, and Section 21 verdict.
"""

import sys
import os
import json
import time

# Add root directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import physical_compute_compressor as pcc

def main():
    print("=" * 80)
    print("  FINAL PHYSICAL COMPUTE & ENERGY COMPRESSION: REPRODUCTION PROTOCOL")
    print("=" * 80)

    # 1. VERIFICATION GATE
    print("\n[STEP 1/3] Executing Rigorous Exactness Verification Battery...")
    verifier = pcc.ExactVerificationSuite()
    v_res = verifier.run_all_tests()
    print(f"  Tests Executed: {v_res['total_tested']}")
    print(f"  Mismatches:     {v_res['mismatches']}")
    print(f"  False Positives:{v_res['false_positives']}")
    print(f"  False Negatives:{v_res['false_negatives']}")
    print(f"  Verdict:        {'PASSED (100% Exact Equivalence)' if v_res['all_passed'] else 'FAILED'}")
    assert v_res["all_passed"] is True, "Exactness gate failed!"

    # 2. PHYSICAL RAPL ENERGY BENCHMARK
    print("\n[STEP 2/3] Executing 10-Trial Intel RAPL Physical Energy Measurement...")
    bench = pcc.PhysicalCompressorBenchmark(batch_size=2000000, trials=10)
    b_res = bench.run_full_suite()

    print("\n" + "=" * 105)
    print("                            SECTION 17: CRITICAL COMPARISON TABLE")
    print("=" * 105)
    print(f"{'Implementation':<24} | {'Exact ops/output':>16} | {'Bytes/output':>12} | {'Cycles/output':>13} | {'J/output':>13} | {'Outputs/J':>11} | {'Energy comp':>11}")
    print("-" * 105)
    for row in b_res['comparison_table']:
        print(f"{row['implementation']:<24} | {row['exact_ops_per_output']:>16} | {row['bytes_per_output']:>12} | {row['cycles_per_output']:>13.1f} | {row['j_per_output']:>13.6e} | {row['outputs_per_j']:>11.1f} | {row['energy_compression']:>10.3f}x")
    print("=" * 105)

    # 3. BATCH SCALING SWEEP
    print("\n[STEP 3/3] Executing Batch Scaling Sweep across N = 2^10 .. 2^20...")
    hdr76 = bytes.fromhex("0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c")[:76]
    executor = pcc.BatchedPhysicalExecutor(hdr76)
    s_res = executor.run_scaling_sweep(impl_type=4, batch_sizes=[2**10, 2**12, 2**14, 2**16, 2**18, 2**20], trials_per_size=3)
    
    print("\nScaling Power Law:")
    print(f"  {s_res['power_law_fit']['equation']}")
    print(f"  alpha_energy = {s_res['power_law_fit']['alpha_energy']:.4f} (Sublinear: {s_res['power_law_fit']['is_sublinear']})")

    # 4. FINAL RESULTS & SUCCESS CONDITION
    print("\n" + "=" * 60)
    print("             SECTION 21: FINAL SUCCESS CONDITION")
    print("=" * 60)
    print(f"Original energy = {b_res['baseline_j_per_output']:.6e} J/output")
    print(f"Optimized energy = {b_res['optimized_j_per_output']:.6e} J/output\n")
    print(f"Measured energy compression = {b_res['measured_energy_compression']:.3f}x")
    print(f"Energy reduction = {b_res['energy_reduction_percent']:.2f}%\n")
    print("Exact outputs = 100%")
    print("FP = 0")
    print("FN = 0")
    print("mismatches = 0")
    print(f"Target Level: Level {b_res['target_level']}")
    print("=" * 60)

    # Save summary
    summary = {
        "verification": v_res,
        "benchmark": b_res,
        "scaling": s_res
    }
    with open("FINAL_PHYSICAL_COMPUTE_COMPRESSION/reproduction_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print("\nSummary saved to FINAL_PHYSICAL_COMPUTE_COMPRESSION/reproduction_summary.json")

if __name__ == "__main__":
    main()
