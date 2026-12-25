"""
REPRODUCTION SCRIPT - FINAL PHYSICAL COMPUTE COMPRESSION
Executes:
  1. Exact validation suite (canonical SHA-256d parity, boundaries, random nonces)
  2. 10-trial hardware RAPL measurement protocol across all configurations
  3. Batch scaling sublinear parameter estimation
  4. Core architecture sweep (P vs E vs Mixed)
  5. Prints Section 13 comparison table
"""

import sys
import os
import time

CURR_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CURR_DIR)

from tests.test_suite import ExactValidationSuite
from benchmark.run_protocol_benchmark import run_benchmark
from benchmark.run_batch_scaling import run_batch_scaling
from benchmark.run_core_sweep import run_core_sweep
from benchmark.run_component_breakdown import run_component_breakdown

def main():
    print("=" * 100)
    print("FINAL PHYSICAL COMPUTE COMPRESSION — FULL REPRODUCTION PIPELINE")
    print("Hardware: Intel Core i5-12450HX (4 Golden Cove P-cores + 4 Gracemont E-cores)")
    print("=" * 100 + "\n")

    # Step 1: Exactness Verification
    print(">>> STEP 1: Running Exact Verification Suite...")
    suite = ExactValidationSuite()
    v_report = suite.run_all()
    print(f"    Total Nonce Candidates Verified: {v_report['total_tested']}")
    print(f"    Mismatches:                      {v_report['mismatches']}")
    print(f"    False Positives:                 {v_report['false_positives']}")
    print(f"    False Negatives:                 {v_report['false_negatives']}")
    print(f"    Validation Status:               {'PASS (100% Exact Parity)' if v_report['all_passed'] else 'FAIL'}\n")

    if not v_report["all_passed"]:
        print("CRITICAL ERROR: Exactness verification failed! Aborting benchmark.")
        sys.exit(1)

    # Step 2: Component Breakdown
    print(">>> STEP 2: Profiling Component Cost Breakdown...")
    run_component_breakdown()
    print()

    # Step 3: Core Architecture Sweep
    print(">>> STEP 3: Executing Microarchitectural Core Mode Benchmarks...")
    run_core_sweep()
    print()

    # Step 4: Batch Scaling Sweep
    print(">>> STEP 4: Executing Batch Scaling Sweep...")
    run_batch_scaling()
    print()

    # Step 5: 10-Trial Energy Benchmark Protocol
    print(">>> STEP 5: Running Formal 10-Trial RAPL Measurement Protocol...")
    run_benchmark()
    print()

    print("=" * 100)
    print("REPRODUCTION COMPLETE: All telemetry and test results logged in results/ directory.")
    print("=" * 100)

if __name__ == "__main__":
    main()
