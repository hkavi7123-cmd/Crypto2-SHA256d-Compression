"""
Stage 20: Master Experiment Execution Runner
Executes:
1. Environment detection & hardware telemetry probing
2. Exactness validation across all 10 workloads (A through J)
3. Data-Movement 4-version test (Versions A, B, C, D)
4. Multi-scale physical scaling benchmark across N in [2^10 .. 2^20]
5. 4-way ablation study (Baseline, Stage 10, Stage 20, Combined)
6. 16 GB PC workload capacity and Antminer S21 ASIC comparison
7. 10^9 target evaluation
8. Answers to Section 24 questions 1-13
9. Outputs complete results.json
"""

import sys
import os
import json
import time

# Ensure repository root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from typing import Dict, Any

from stage20_physical.counters import (
    get_rdtsc,
    get_processor_info,
    get_os_memory_info,
    ExecutionTimer,
    CounterStatus
)
from stage20_physical.energy import EnergyInterfaceProbe, PhysicalEnergyTracker
from stage20_physical.validation import ExactnessValidator
from stage20_physical.dataflow import DataMovementExperiment
from stage20_physical.benchmark import PhysicalScalingBenchmark
from stage20_physical.report import Stage20ReportGenerator

def run_stage20_experiments() -> Dict[str, Any]:
    print("=" * 70)
    print("STAGE 20: PHYSICAL COMPUTE & ENERGY COMPRESSION EXPERIMENT")
    print("=" * 70)

    # 1. Environment & Hardware Detection
    print("\n[1/7] Probing Hardware Environment & Energy Interfaces...")
    rdtsc = get_rdtsc()
    proc_info = get_processor_info()
    os_mem = get_os_memory_info()
    energy_probe = EnergyInterfaceProbe.probe_all()

    print(f"  CPU: {proc_info['processor']}")
    print(f"  Logical Cores: {proc_info['logical_cores']}")
    print(f"  Base Clock: {proc_info['current_mhz']} MHz")
    print(f"  Hardware RDTSC: {'Available' if rdtsc.is_available() else 'Fallback'}")
    print(f"  Hardware Energy: {energy_probe['message']}")

    # 2. Exactness Validation Across All 10 Workloads
    print("\n[2/7] Running Exactness Validation (Workloads A through J)...")
    validator = ExactnessValidator()
    exactness_results = validator.validate_all_workloads()
    print(f"  Total Vectors Evaluated: {exactness_results['total_tests']}")
    print(f"  Mismatches: {exactness_results['mismatches']}")
    print(f"  False Positives: {exactness_results['false_positives']}")
    print(f"  False Negatives: {exactness_results['false_negatives']}")
    print(f"  All Passed: {exactness_results['all_passed']}")
    assert exactness_results["all_passed"], "Exactness validation failed!"

    # 3. Data-Movement 4-Version Test
    print("\n[3/7] Running Section 13 Data-Movement Test (Versions A, B, C, D)...")
    dm_exp = DataMovementExperiment()
    dm_results = dm_exp.compare_all_versions(n=16384)
    comp = dm_results["comparisons"]
    print(f"  Version A (High Traffic) Memory: {dm_results['version_a_high_traffic']['total_memory_traffic_bytes']} bytes")
    print(f"  Version B (Register Locality) Memory: {dm_results['version_b_reordered_locality']['total_memory_traffic_bytes']} bytes")
    print(f"  Memory Traffic Reduction: {comp['memory_traffic_reduction_ratio_b']:.2f}x")
    print(f"  Speedup Version B: {comp['speedup_version_b']:.3f}x")
    print(f"  Speedup Version D (Vectorized): {comp['speedup_version_d']:.3f}x")
    print(f"  Primary Driver: {comp['primary_reduction_driver']}")

    # 4. Multi-Scale Physical Scaling Benchmark (N in [2^10 .. 2^20])
    print("\n[4/7] Running Workload J Multi-Scale Scaling Benchmark...")
    benchmark = PhysicalScalingBenchmark()
    scaling_results = benchmark.benchmark_workload_j()
    print(f"  Power-law Alpha (Instructions): {scaling_results['alpha_instructions']:.6f}")
    print(f"  Power-law Alpha (Energy): {scaling_results['alpha_energy']:.6f}")
    print(f"  Sublinear Scaling: {scaling_results['sublinear_scaling']}")
    print(f"  Asymptotic Marginal Cost: {scaling_results['asymptotic_marginal_cost']} ops/candidate")

    # 5. 16 GB PC Model & Server Farm Comparison
    print("\n[5/7] Evaluating 16 GB PC vs Server Farm Model...")
    device_model = benchmark.evaluate_16gb_device_model()
    srv = device_model["server_comparison"]
    print(f"  PC Hashrate: {device_model['performance']['hashrate']}")
    print(f"  Antminer S21 ASIC Hashrate: {srv['antminer_s21_hashrate']}")
    print(f"  ASIC Speedup: {srv['asic_speedup_over_pc']:,.0f}x")
    print(f"  ASIC Efficiency Advantage: {srv['asic_efficiency_advantage']:,.0f}x")
    print(f"  Verdict: {srv['verdict']}")

    # 6. 10^9 Target Test
    print("\n[6/7] Evaluating 10^9 Reduction Target...")
    target_10e9 = benchmark.evaluate_10e9_target(scaling_results)
    print(f"  Target: {target_10e9['target_ratio']:,.0f}x")
    print(f"  Measured Instructions Ratio: {target_10e9['k_instructions']:.4f}x")
    print(f"  Estimated Energy Ratio: {target_10e9['k_energy_estimated']:.4f}x")
    print(f"  Shortfall Factor: {target_10e9['shortfall_factor']:,.2f}x")
    print(f"  Verdict: {target_10e9['verdict']}")

    # 7. Ablation Table & Section 24 Report Synthesis
    print("\n[7/7] Compiling Ablation Table and Section 24 Answers...")
    ablation_table = Stage20ReportGenerator.generate_ablation_table(scaling_results)
    section24_answers = Stage20ReportGenerator.answer_section24_questions(
        exactness=exactness_results,
        scaling=scaling_results,
        dataflow=dm_results,
        target_10e9=target_10e9,
        device_model=device_model,
        ablation=ablation_table
    )

    final_classification = Stage20ReportGenerator.determine_final_classification(
        exactness=exactness_results,
        has_hw_energy=energy_probe["hardware_energy_available"],
        alpha=scaling_results["alpha_instructions"]
    )
    print(f"\nFINAL CLASSIFICATION: {final_classification}\n")

    results = {
        "stage": 20,
        "title": "Stage 20: Physical Compute & Energy Compression",
        "final_classification": final_classification,
        "environment": {
            "processor": proc_info["processor"],
            "logical_cores": proc_info["logical_cores"],
            "current_clock_mhz": proc_info["current_mhz"],
            "os_working_set_bytes": os_mem["working_set_bytes"],
            "hardware_rdtsc_available": rdtsc.is_available()
        },
        "energy_probe": energy_probe,
        "exactness_validation": exactness_results,
        "data_movement_experiment": dm_results,
        "workload_j_scaling": scaling_results,
        "device_16gb_model": device_model,
        "target_10e9_audit": target_10e9,
        "ablation_table": ablation_table,
        "section24_answers": section24_answers
    }

    output_dir = "experiments/stage20_physical"
    os.makedirs(output_dir, exist_ok=True)
    out_file = os.path.join(output_dir, "results.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"Results successfully saved to: {out_file}")
    return results

if __name__ == "__main__":
    run_stage20_experiments()
