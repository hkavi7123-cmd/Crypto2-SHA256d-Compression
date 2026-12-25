"""
FINAL ENERGY BENCHMARK SUITE (30-TRIAL REPRODUCIBILITY & MULTI-PATH SWEEP)
Authoritative RAPL Energy Measurement for Bitcoin SHA-256d Kernels.

Measurement Protocol:
  - Hardware interface: Intel MSR_PKG_ENERGY_STATUS via PDH Energy Meter
  - Target 100x threshold: <= 1.405988e-7 J/output
  - Frozen Baseline: 1.405988e-5 J/output
  - Evaluates: Control, Candidate A, Candidate B, Candidate C, Candidate D
  - Sweeps: Core counts (1-4 E-cores, P-cores, Mixed), Batch sizes (2^20 to 40M)
  - 30-Trial Reproducibility Gate on leading candidate
"""

import os
import sys
import json
import math
import time
import ctypes
import hashlib
from typing import Dict, Any, List

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X"))

from engine import (
    get_bridge,
    IMPL_ORIGINAL_BASELINE,
    IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
    IMPL_STAGE10_SHANI_CANDIDATE_A_MTE,
    IMPL_STAGE10_SHANI_CANDIDATE_B_MTE,
    IMPL_STAGE10_SHANI_CANDIDATE_C_MTE,
    IMPL_STAGE10_SHANI_CANDIDATE_D_MTE
)
from measurement import HardwareRAPLSensor

FROZEN_BASELINE_J = 1.405988e-5
TARGET_100X_J = 1.405988e-7

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
HDR76 = GENESIS_RAW[:76]

def set_process_priority(high: bool = False):
    try:
        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        kernel32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        priority = 0x00000080 if high else 0x00000020
        kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), priority)
    except Exception as e:
        print(f"Warning: Failed to set priority class: {e}")

def calculate_stats(values: List[float]) -> Dict[str, float]:
    if not values:
        return {}
    s_vals = sorted(values)
    n = len(s_vals)
    median_val = s_vals[n // 2] if n % 2 != 0 else (s_vals[n // 2 - 1] + s_vals[n // 2]) / 2.0
    mean_val = sum(s_vals) / n
    variance = sum((x - mean_val) ** 2 for x in s_vals) / (n - 1) if n > 1 else 0.0
    sd_val = math.sqrt(variance)
    cv_val = (sd_val / mean_val * 100.0) if mean_val > 0 else 0.0
    ci_margin = 1.96 * (sd_val / math.sqrt(n)) if n > 1 else 0.0
    return {
        "median": median_val,
        "mean": mean_val,
        "sd": sd_val,
        "cv_percent": cv_val,
        "ci95_low": mean_val - ci_margin,
        "ci95_high": mean_val + ci_margin,
        "min": s_vals[0],
        "max": s_vals[-1]
    }

def run_single_rapl_trial(
    sensor: HardwareRAPLSensor,
    bridge,
    impl_type: int,
    batch_size: int,
    repeats: int = 1,
    num_threads: int = 4,
    core_mode: int = 1
) -> Dict[str, Any]:
    total_hashes = batch_size * repeats
    r_before = sensor.read_raw_counter()
    c_before = bridge.get_cycles()
    t_start = time.perf_counter()

    for _ in range(repeats):
        bridge.execute_batch_mt(
            impl_type,
            HDR76,
            0,
            batch_size,
            num_threads=num_threads,
            core_mode=core_mode
        )

    t_end = time.perf_counter()
    c_after = bridge.get_cycles()
    r_after = sensor.read_raw_counter()

    elapsed = t_end - t_start
    delta_counts = r_after - r_before
    if delta_counts < 0:
        delta_counts += (1 << 64)

    joules = delta_counts * sensor.ENERGY_UNIT_JOULES
    j_per_output = joules / total_hashes if total_hashes > 0 else 0.0
    watts = joules / elapsed if elapsed > 0 else 0.0
    throughput_mhs = (total_hashes / elapsed) / 1e6 if elapsed > 0 else 0.0
    cycles_per_hash = (c_after - c_before) / total_hashes if total_hashes > 0 else 0.0
    compression_ratio = FROZEN_BASELINE_J / j_per_output if j_per_output > 0 else 0.0
    status_label = ">=100X" if compression_ratio >= 100.0 else "<100X"

    return {
        "raw_counter_start": r_before,
        "raw_counter_end": r_after,
        "delta_counts": delta_counts,
        "elapsed_seconds": elapsed,
        "total_hashes": total_hashes,
        "joules": joules,
        "watts": watts,
        "throughput_mhs": throughput_mhs,
        "cycles_per_hash": cycles_per_hash,
        "joules_per_output": j_per_output,
        "compression_ratio": compression_ratio,
        "status_label": status_label
    }

def main():
    print("=" * 80)
    print("FINAL 100X DEEP KERNEL BENCHMARK & REPRODUCIBILITY PROTOCOL")
    print(f"Frozen Baseline:       {FROZEN_BASELINE_J:.6e} J/output")
    print(f"100x Target Threshold: <= {TARGET_100X_J:.6e} J/output")
    print("=" * 80)

    bridge = get_bridge()
    sensor = HardwareRAPLSensor()
    if not sensor.available:
        print("ERROR: Hardware RAPL sensor not available via PDH.")
        sys.exit(1)

    set_process_priority(True)

    # 1. Candidate Comparison
    print("\n--- [Phase 1] Candidate A/B Benchmarking (N = 10,000,000, 4 E-cores) ---")
    candidates = [
        ("Control 2-Way", IMPL_STAGE10_SHANI_MASM_2WAY_MTE, "kernel_shani_2way.asm"),
        ("Candidate A (Micro-Scheduled)", IMPL_STAGE10_SHANI_CANDIDATE_A_MTE, "kernel_candidate_A.asm"),
        ("Candidate B (Fused H1->H2)", IMPL_STAGE10_SHANI_CANDIDATE_B_MTE, "kernel_candidate_B.asm"),
        ("Candidate C (Constant-Fused)", IMPL_STAGE10_SHANI_CANDIDATE_C_MTE, "kernel_candidate_C.asm"),
        ("Candidate D (Combined Optimal)", IMPL_STAGE10_SHANI_CANDIDATE_D_MTE, "kernel_candidate_D.asm"),
    ]

    candidate_data = []
    print(f"{'Candidate':<32s} | {'Throughput':>11s} | {'Power':>7s} | {'Joules/out':>13s} | {'Ratio':>8s} | {'Status':>8s}")
    print("-" * 90)

    for name, impl, kfile in candidates:
        bridge.execute_batch_mt(impl, HDR76, 0, 1_000_000, num_threads=4, core_mode=1)
        time.sleep(0.15)
        trials = []
        for _ in range(5):
            t = run_single_rapl_trial(sensor, bridge, impl, 10_000_000, repeats=1, num_threads=4, core_mode=1)
            trials.append(t)
            time.sleep(0.08)

        j_med = calculate_stats([t["joules_per_output"] for t in trials])["median"]
        p_med = calculate_stats([t["watts"] for t in trials])["median"]
        t_med = calculate_stats([t["throughput_mhs"] for t in trials])["median"]
        c_med = calculate_stats([t["compression_ratio"] for t in trials])["median"]
        lbl = ">=100X" if c_med >= 100.0 else "<100X"

        candidate_data.append({
            "name": name,
            "kernel_file": kfile,
            "impl_id": impl,
            "median_throughput_mhs": t_med,
            "median_package_watts": p_med,
            "median_joules_per_output": j_med,
            "median_compression_ratio": c_med,
            "status": lbl,
            "trials": trials
        })
        print(f"{name:<32s} | {t_med:8.2f} MH/s | {p_med:5.2f}W | {j_med:12.6e} | {c_med:7.2f}x | {lbl:>8s}")

    best_candidate = max(candidate_data, key=lambda c: c["median_compression_ratio"])
    print(f"\nWinning Candidate: {best_candidate['name']} ({best_candidate['median_compression_ratio']:.2f}x median)")

    # 2. Hardware Scaling Sweep (P-cores vs E-cores)
    print("\n--- [Phase 2] Hardware Architecture Sweep (E-cores vs P-cores vs Mixed) ---")
    hw_configs = [
        ("1 E-core", best_candidate["impl_id"], 1, 1),
        ("2 E-cores", best_candidate["impl_id"], 2, 1),
        ("3 E-cores", best_candidate["impl_id"], 3, 1),
        ("4 E-cores", best_candidate["impl_id"], 4, 1),
        ("1 P-core", best_candidate["impl_id"], 1, 0),
        ("2 P-cores", best_candidate["impl_id"], 2, 0),
        ("4 P-cores", best_candidate["impl_id"], 4, 0),
        ("4P + 4E (8 Cores)", best_candidate["impl_id"], 8, 2),
    ]

    hw_data = []
    print(f"{'Configuration':<22s} | {'Throughput':>11s} | {'Power':>7s} | {'Joules/out':>13s} | {'Ratio':>8s} | {'Status':>8s}")
    print("-" * 80)

    for hw_name, impl, th, cm in hw_configs:
        bridge.execute_batch_mt(impl, HDR76, 0, 500_000, num_threads=th, core_mode=cm)
        time.sleep(0.12)
        trials = []
        for _ in range(3):
            t = run_single_rapl_trial(sensor, bridge, impl, 4_000_000, repeats=1, num_threads=th, core_mode=cm)
            trials.append(t)
            time.sleep(0.08)

        j_med = calculate_stats([t["joules_per_output"] for t in trials])["median"]
        p_med = calculate_stats([t["watts"] for t in trials])["median"]
        t_med = calculate_stats([t["throughput_mhs"] for t in trials])["median"]
        c_med = calculate_stats([t["compression_ratio"] for t in trials])["median"]
        lbl = ">=100X" if c_med >= 100.0 else "<100X"

        hw_data.append({
            "config_name": hw_name,
            "threads": th,
            "core_mode": cm,
            "median_throughput_mhs": t_med,
            "median_package_watts": p_med,
            "median_joules_per_output": j_med,
            "median_compression_ratio": c_med,
            "status": lbl,
            "trials": trials
        })
        print(f"{hw_name:<22s} | {t_med:8.2f} MH/s | {p_med:5.2f}W | {j_med:12.6e} | {c_med:7.2f}x | {lbl:>8s}")

    # 3. Batch Size Sweep
    print("\n--- [Phase 3] Workload Window Batch-Size Sweep (4 E-cores) ---")
    batch_sizes = [1048576, 2097152, 4194304, 8388608, 10000000, 20000000, 40000000]
    batch_data = []
    print(f"{'Batch Size (N)':>14s} | {'Throughput':>11s} | {'Power':>7s} | {'Joules/out':>13s} | {'CV (%)':>7s} | {'Ratio':>8s} | {'Status':>8s}")
    print("-" * 85)

    for n_val in batch_sizes:
        reps = 4 if n_val <= 1048576 else (2 if n_val <= 2097152 else 1)
        bridge.execute_batch_mt(best_candidate["impl_id"], HDR76, 0, 500_000, num_threads=4, core_mode=1)
        time.sleep(0.1)
        trials = []
        for _ in range(5):
            t = run_single_rapl_trial(sensor, bridge, best_candidate["impl_id"], n_val, repeats=reps, num_threads=4, core_mode=1)
            trials.append(t)
            time.sleep(0.08)

        j_stats = calculate_stats([t["joules_per_output"] for t in trials])
        p_stats = calculate_stats([t["watts"] for t in trials])
        t_stats = calculate_stats([t["throughput_mhs"] for t in trials])
        c_stats = calculate_stats([t["compression_ratio"] for t in trials])
        lbl = ">=100X" if c_stats["median"] >= 100.0 else "<100X"

        batch_data.append({
            "batch_size": n_val,
            "repeats": reps,
            "median_throughput_mhs": t_stats["median"],
            "mean_package_watts": p_stats["mean"],
            "median_joules_per_output": j_stats["median"],
            "cv_percent": j_stats["cv_percent"],
            "median_compression_ratio": c_stats["median"],
            "status": lbl,
            "trials": trials
        })
        print(f"{n_val:14d} | {t_stats['median']:8.2f} MH/s | {p_stats['mean']:5.2f}W | {j_stats['median']:12.6e} | {j_stats['cv_percent']:6.2f}% | {c_stats['median']:7.2f}x | {lbl:>8s}")

    best_batch = max(batch_data, key=lambda b: b["median_compression_ratio"])
    opt_n = best_batch["batch_size"]
    opt_reps = best_batch["repeats"]

    # 4. Authoritative 30-Trial Final Validation
    print("\n" + "=" * 80)
    print(f"--- [Phase 4] 30-Trial Final Reproducibility Gate ---")
    print(f"Kernel:     {best_candidate['name']} ({best_candidate['kernel_file']})")
    print(f"Batch Size: N = {opt_n:,} (repeats = {opt_reps}, total = {opt_n*opt_reps:,} hashes/trial)")
    print(f"Affinity:   4 Gracemont E-cores (0xF00), Priority: High")
    print("=" * 80)

    val_trials = []
    print(f"\n{'Trial':>5s} | {'Elapsed':>8s} | {'Throughput':>11s} | {'Power':>7s} | {'Joules/out':>13s} | {'Ratio':>8s} | {'Status':>8s}")
    print("-" * 75)

    for trial_idx in range(1, 31):
        time.sleep(0.1)
        t = run_single_rapl_trial(sensor, bridge, best_candidate["impl_id"], opt_n, repeats=opt_reps, num_threads=4, core_mode=1)
        t["trial_id"] = trial_idx
        val_trials.append(t)
        print(f"{trial_idx:5d} | {t['elapsed_seconds']:7.4f}s | {t['throughput_mhs']:8.2f} MH/s | {t['watts']:5.2f}W | {t['joules_per_output']:12.6e} | {t['compression_ratio']:7.2f}x | {t['status_label']:>8s}")

    set_process_priority(False)

    j_list = [t["joules_per_output"] for t in val_trials]
    c_list = [t["compression_ratio"] for t in val_trials]
    p_list = [t["watts"] for t in val_trials]
    t_list = [t["throughput_mhs"] for t in val_trials]

    j_res = calculate_stats(j_list)
    c_res = calculate_stats(c_list)
    p_res = calculate_stats(p_list)
    t_res = calculate_stats(t_list)

    n_100x = sum(1 for c in c_list if c >= 100.0)
    pct_100x = (n_100x / 30.0) * 100.0

    if j_res["median"] <= TARGET_100X_J:
        verdict = "VERIFIED_100X_REPRODUCIBLE"
    elif c_res["median"] > 78.590:
        verdict = "MEASURED_IMPROVEMENT_BELOW_100X"
    else:
        verdict = "100X_NOT_YET_REPRODUCIBLE"

    print("\n" + "=" * 80)
    print("FINAL 30-TRIAL REPRODUCIBILITY SUMMARY")
    print("=" * 80)
    print(f"Median J/output:       {j_res['median']:.6e} J/output")
    print(f"Mean J/output:         {j_res['mean']:.6e} J/output")
    print(f"Standard Deviation:    {j_res['sd']:.6e}")
    print(f"CV:                    {j_res['cv_percent']:.2f}%")
    print(f"95% Confidence Int:    [{j_res['ci95_low']:.6e}, {j_res['ci95_high']:.6e}]")
    print(f"Minimum J/output:      {j_res['min']:.6e} ({FROZEN_BASELINE_J / j_res['min']:.2f}x)")
    print(f"Maximum J/output:      {j_res['max']:.6e} ({FROZEN_BASELINE_J / j_res['max']:.2f}x)")
    print(f"Median Compression:    {c_res['median']:.3f}x")
    print(f"Mean Compression:      {c_res['mean']:.3f}x")
    print(f"Peak Compression:      {c_res['max']:.3f}x")
    print(f"Trials >= 100X:        {n_100x} / 30 ({pct_100x:.1f}%)")
    print(f"Median Throughput:     {t_res['median']:.2f} MH/s")
    print(f"Mean Package Power:    {p_res['mean']:.2f} W")
    print(f"Final Classification:  {verdict}")
    print("=" * 80)

    # Save artifacts
    results_dir = os.path.join(ROOT_DIR, "results")
    os.makedirs(results_dir, exist_ok=True)

    with open(os.path.join(results_dir, "final_kernel_candidates.json"), "w") as f:
        json.dump({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "frozen_baseline_j": FROZEN_BASELINE_J,
            "target_100x_j": TARGET_100X_J,
            "candidates": candidate_data,
            "best_candidate": best_candidate["name"]
        }, f, indent=2)

    with open(os.path.join(results_dir, "final_kernel_raw_telemetry.json"), "w") as f:
        json.dump({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "hardware_sweep": hw_data,
            "batch_sweep": batch_data
        }, f, indent=2)

    with open(os.path.join(results_dir, "final_kernel_30trial.json"), "w") as f:
        json.dump({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "kernel_name": best_candidate["name"],
            "kernel_file": best_candidate["kernel_file"],
            "classification": verdict,
            "frozen_baseline_j": FROZEN_BASELINE_J,
            "target_100x_j": TARGET_100X_J,
            "batch_size": opt_n,
            "repeats": opt_reps,
            "total_hashes_per_trial": opt_n * opt_reps,
            "num_trials": 30,
            "statistics": {
                "joules_per_output": j_res,
                "compression_ratio": c_res,
                "package_watts": p_res,
                "throughput_mhs": t_res,
                "trials_above_100x": n_100x,
                "percentage_above_100x": pct_100x
            },
            "trials": val_trials
        }, f, indent=2)

    print("Saved all JSON artifacts to results/ directory.")
    sensor.close()

if __name__ == "__main__":
    main()
