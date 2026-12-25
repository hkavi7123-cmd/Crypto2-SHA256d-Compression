"""
STRICT 30-TRIAL REPRODUCIBILITY & VALIDATION GATE (SECTIONS 13 & 16)
Protocol:
  - 30 Interleaved CONTROL trials (IMPL_STAGE10_SHANI_MASM_2WAY)
  - 30 Interleaved OPTIMIZED trials (IMPL_STAGE10_SHANI_ENERGY_OPT_MTE)
  - Total: 60 Interleaved Hardware RAPL Trials
  - Target: 1.405988e-07 J/hash (100x vs 1.405988e-05 J/hash)
  - Zero cherry-picking, zero dropped trials.
  - Complete statistical accounting: Mean, Median, SD, CV, 95% CI, Min, Max.
"""

import sys
import os
import time
import math
import json
import ctypes
from typing import Dict, Any, List

CURR_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURR_DIR)
REPO_ROOT = os.path.dirname(ROOT_DIR)
sys.path.insert(0, ROOT_DIR)

from engine.bridge import (
    get_bridge,
    IMPL_STAGE10_SHANI_MASM_2WAY,
    IMPL_STAGE10_SHANI_ENERGY_OPT_MTE
)
from measurement.rapl_sensor import HardwareRAPLSensor

FROZEN_BASELINE_JOULES = 1.405988e-5
TARGET_100X_JOULES = 1.405988e-7
RAPL_UNIT_JOULES = 3.6e-9

def calculate_statistics(values: List[float]) -> Dict[str, float]:
    n = len(values)
    if n == 0:
        return {}
    mean_val = sum(values) / n
    sorted_vals = sorted(values)
    if n % 2 != 0:
        median_val = sorted_vals[n // 2]
    else:
        median_val = (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2.0
    
    var_val = sum((x - mean_val) ** 2 for x in values) / max(1, n - 1)
    std_val = math.sqrt(var_val)
    cv_pct = (std_val / mean_val) * 100.0 if mean_val > 0 else 0.0
    min_val = min(values)
    max_val = max(values)
    ci95_margin = 1.96 * (std_val / math.sqrt(n)) if n > 1 else 0.0

    return {
        "count": n,
        "mean": mean_val,
        "median": median_val,
        "std_dev": std_val,
        "cv_pct": cv_pct,
        "min": min_val,
        "max": max_val,
        "ci95_lower": mean_val - ci95_margin,
        "ci95_upper": mean_val + ci95_margin,
        "ci95_margin": ci95_margin
    }

def run_validation(pairs: int = 30, N: int = 30_000_000) -> Dict[str, Any]:
    print("=" * 100)
    print("STRICT 30-TRIAL INTERLEAVED REPRODUCIBILITY VALIDATION PROTOCOL")
    print("Hardware: 12th Gen Intel Core i5-12450HX (Pinned to Gracemont E-Core Cluster)")
    print(f"Workload: {pairs} Interleaved Pairs (Total 60 Trials), N = {N:,d} hashes/trial")
    print(f"Total Computation: {pairs * 2 * N:,d} hashes ({pairs * 2 * N / 1e9:.2f} Billion Hashes)")
    print(f"Target 100x Threshold: <= {TARGET_100X_JOULES:.6e} J/hash")
    print("=" * 100 + "\n")

    sensor = HardwareRAPLSensor()
    if not sensor.available:
        print("ERROR: Hardware RAPL sensor not available!")
        sys.exit(1)

    bridge = get_bridge()
    GENESIS_HEADER76 = bytes.fromhex(
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
        "ffff001d"
    )

    # Warmup
    print("Priming execution pipeline and thermal state...")
    bridge.execute_batch_mt(IMPL_STAGE10_SHANI_MASM_2WAY, GENESIS_HEADER76, 0, 1000000, num_threads=4, core_mode=1)
    bridge.execute_batch_mt(IMPL_STAGE10_SHANI_ENERGY_OPT_MTE, GENESIS_HEADER76, 0, 1000000, num_threads=4, core_mode=1)
    time.sleep(0.1)

    control_trials = []
    opt_trials = []

    print(f"{'Pair':<5} | {'Type':<10} | {'Kernel':<20} | {'Throughput':<11} | {'Power':<8} | {'J/hash':<13} | {'Compression':<11}")
    print("-" * 100)

    for p in range(1, pairs + 1):
        # 1. CONTROL TRIAL
        raw_b_c = sensor.read_raw_counter()
        t0_c = time.perf_counter()
        bridge.execute_batch_mt(IMPL_STAGE10_SHANI_MASM_2WAY, GENESIS_HEADER76, 0, N, num_threads=4, core_mode=1)
        t1_c = time.perf_counter()
        raw_a_c = sensor.read_raw_counter()

        el_c = t1_c - t0_c
        delta_c = raw_a_c - raw_b_c
        if delta_c < 0: delta_c += (1 << 64)
        j_c = delta_c * RAPL_UNIT_JOULES
        jh_c = j_c / N
        w_c = j_c / el_c
        mhs_c = (N / el_c) / 1e6
        comp_c = FROZEN_BASELINE_JOULES / jh_c

        c_rec = {
            "trial_id": p,
            "kernel": "Control (MASM 2-Way)",
            "elapsed_s": el_c,
            "raw_delta": delta_c,
            "joules": j_c,
            "power_w": w_c,
            "mhs": mhs_c,
            "j_per_hash": jh_c,
            "compression": comp_c
        }
        control_trials.append(c_rec)
        print(f"#{p:<4} | CONTROL    | Control (MASM 2W)    | {mhs_c:7.2f} MH/s | {w_c:6.2f} W | {jh_c:12.6e} | {comp_c:6.2f}x")
        time.sleep(0.02)

        # 2. OPTIMIZED TRIAL
        raw_b_o = sensor.read_raw_counter()
        t0_o = time.perf_counter()
        bridge.execute_batch_mt(IMPL_STAGE10_SHANI_ENERGY_OPT_MTE, GENESIS_HEADER76, 0, N, num_threads=4, core_mode=1)
        t1_o = time.perf_counter()
        raw_a_o = sensor.read_raw_counter()

        el_o = t1_o - t0_o
        delta_o = raw_a_o - raw_b_o
        if delta_o < 0: delta_o += (1 << 64)
        j_o = delta_o * RAPL_UNIT_JOULES
        jh_o = j_o / N
        w_o = j_o / el_o
        mhs_o = (N / el_o) / 1e6
        comp_o = FROZEN_BASELINE_JOULES / jh_o

        o_rec = {
            "trial_id": p,
            "kernel": "Optimized (EO 4E-MT)",
            "elapsed_s": el_o,
            "raw_delta": delta_o,
            "joules": j_o,
            "power_w": w_o,
            "mhs": mhs_o,
            "j_per_hash": jh_o,
            "compression": comp_o,
            "is_100x": (jh_o <= TARGET_100X_JOULES)
        }
        opt_trials.append(o_rec)
        status_flag = " [>=100X]" if o_rec["is_100x"] else ""
        print(f"#{p:<4} | OPTIMIZED  | EO 4E-MT Gracemont   | {mhs_o:7.2f} MH/s | {w_o:6.2f} W | {jh_o:12.6e} | {comp_o:6.2f}x{status_flag}")
        time.sleep(0.02)

    sensor.close()

    # Statistical Analysis
    ctrl_j_stats = calculate_statistics([t["j_per_hash"] for t in control_trials])
    opt_j_stats = calculate_statistics([t["j_per_hash"] for t in opt_trials])
    ctrl_mhs_stats = calculate_statistics([t["mhs"] for t in control_trials])
    opt_mhs_stats = calculate_statistics([t["mhs"] for t in opt_trials])
    ctrl_w_stats = calculate_statistics([t["power_w"] for t in control_trials])
    opt_w_stats = calculate_statistics([t["power_w"] for t in opt_trials])

    median_comp = FROZEN_BASELINE_JOULES / opt_j_stats["median"]
    mean_comp = FROZEN_BASELINE_JOULES / opt_j_stats["mean"]
    best_comp = FROZEN_BASELINE_JOULES / opt_j_stats["min"]

    # Decision Logic (Section 20)
    trials_100x_count = sum(1 for t in opt_trials if t["is_100x"])
    if opt_j_stats["median"] <= TARGET_100X_JOULES and trials_100x_count == pairs:
        decision = "100X REPRODUCIBLY ACHIEVED"
        decision_case = "Case A"
    elif trials_100x_count > 0:
        decision = "100X OBSERVED BUT NOT REPRODUCIBLE"
        decision_case = "Case B"
    else:
        decision = "100X NOT YET ACHIEVED"
        decision_case = "Case C"

    gap_to_100x = opt_j_stats["median"] / TARGET_100X_JOULES

    print("\n" + "=" * 100)
    print("30-TRIAL VALIDATION STATISTICAL REPORT (SECTIONS 13 & 16)")
    print("=" * 100)
    print(f"Total Trials Executed:       {pairs * 2} (30 Control + 30 Optimized, 0 discarded)")
    print(f"Hashes per Trial (N):        {N:,d}")
    print(f"Total Hashes Measured:       {pairs * 2 * N:,d}")
    print("-" * 100)
    print("OPTIMIZED ENGINE (EO 4E-MT on Gracemont Cluster):")
    print(f"  Median J/hash:             {opt_j_stats['median']:.6e} J/hash")
    print(f"  Mean J/hash:               {opt_j_stats['mean']:.6e} J/hash")
    print(f"  Best (Min) J/hash:         {opt_j_stats['min']:.6e} J/hash")
    print(f"  Worst (Max) J/hash:        {opt_j_stats['max']:.6e} J/hash")
    print(f"  Std Dev:                   {opt_j_stats['std_dev']:.6e} J/hash (CV: {opt_j_stats['cv_pct']:.2f}%)")
    print(f"  95% Confidence Interval:   [{opt_j_stats['ci95_lower']:.6e}, {opt_j_stats['ci95_upper']:.6e}] J/hash")
    print(f"  Median Compression:        {median_comp:.2f}x vs Baseline")
    print(f"  Mean Compression:          {mean_comp:.2f}x vs Baseline")
    print(f"  Peak Observed Compression: {best_comp:.2f}x vs Baseline")
    print(f"  Median Throughput:         {opt_mhs_stats['median']:.2f} MH/s (Mean: {opt_mhs_stats['mean']:.2f} MH/s)")
    print(f"  Median Package Power:      {opt_w_stats['median']:.2f} W (Mean: {opt_w_stats['mean']:.2f} W)")
    print("-" * 100)
    print("FROZEN CONTROL ENGINE (MASM 2-Way):")
    print(f"  Median J/hash:             {ctrl_j_stats['median']:.6e} J/hash ({FROZEN_BASELINE_JOULES / ctrl_j_stats['median']:.2f}x)")
    print(f"  Mean Throughput:           {ctrl_mhs_stats['mean']:.2f} MH/s")
    print(f"  Mean Package Power:        {ctrl_w_stats['mean']:.2f} W")
    print("-" * 100)
    print("REPRODUCIBILITY GATE & 100X DECISION (SECTION 20):")
    print(f"  Target Threshold:          <= {TARGET_100X_JOULES:.6e} J/hash (100.00x)")
    print(f"  Trials >= 100x:            {trials_100x_count} of {pairs}")
    print(f"  Decision Case:             {decision_case}")
    print(f"  Official Verdict:          {decision}")
    print(f"  Measured Remaining Gap:    {gap_to_100x:.3f}x ({opt_j_stats['median'] - TARGET_100X_JOULES:.6e} J/hash)")
    print("=" * 100)

    report_data = {
        "protocol": {
            "pairs": pairs,
            "hashes_per_trial": N,
            "total_hashes_measured": pairs * 2 * N,
            "frozen_baseline": FROZEN_BASELINE_JOULES,
            "target_100x": TARGET_100X_JOULES
        },
        "optimized_statistics": {
            "energy_j_per_hash": opt_j_stats,
            "throughput_mhs": opt_mhs_stats,
            "power_watts": opt_w_stats,
            "median_compression": median_comp,
            "mean_compression": mean_comp,
            "peak_compression": best_comp
        },
        "control_statistics": {
            "energy_j_per_hash": ctrl_j_stats,
            "throughput_mhs": ctrl_mhs_stats,
            "power_watts": ctrl_w_stats,
            "median_compression": FROZEN_BASELINE_JOULES / ctrl_j_stats["median"]
        },
        "verdict": {
            "decision_case": decision_case,
            "decision": decision,
            "trials_at_or_above_100x": trials_100x_count,
            "gap_to_100x": gap_to_100x
        },
        "raw_control_trials": control_trials,
        "raw_optimized_trials": opt_trials
    }

    out_file = os.path.join(REPO_ROOT, "experiments", "strict_30_trial_validation.json")
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w") as f:
        json.dump(report_data, f, indent=2)
    print(f"\nWrote full validation ledger to: {out_file}\n")

    return report_data

if __name__ == "__main__":
    run_validation()
