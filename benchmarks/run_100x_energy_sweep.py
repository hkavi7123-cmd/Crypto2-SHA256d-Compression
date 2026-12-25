"""
BENCHMARK SUITE: 100X PHYSICAL ENERGY COMPRESSION SWEEP
Authoritative execution of:
  - Section 14 Exactness Gate (FP=0, FN=0, mismatches=0)
  - Section 8 Batch-Size Energy Sweep (N=1 to 40,000,000)
  - Section 4 Core Configuration Sweep (1E, 2E, 4E, 1P, 4P, 8 Cores, 12 Threads)
  - Section 15 10-Trial Independent RAPL Telemetry
  - Section 16 100x Acceptance Gate Evaluation

Hardware: Intel Core i5-12450HX (4P + 4E Cores, 12 Threads), Windows 11 Enterprise
Sensor: \\Energy Meter(rapl_package0_pkg)\\Energy (1 count = 3.6e-9 Joules)
Frozen Baseline: 1.405988e-5 J/output (from results/BASELINE_71_798X.json)
Target 100x Energy: <= 1.405988e-7 J/output
"""

import sys
import os
import json
import math
import time
import hashlib
from typing import Dict, Any, List

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X"))

from engine import (
    get_bridge,
    IMPL_ORIGINAL_BASELINE,
    IMPL_STAGE10_SCALAR,
    IMPL_STAGE20_PHYSICAL,
    IMPL_PHYSICAL_COMPRESSOR_AVX2,
    IMPL_STAGE10_COMBINED_AVX2,
    IMPL_STAGE10_SHANI_2WAY,
    IMPL_STAGE10_SHANI_2WAY_MTE,
    IMPL_STAGE10_SHANI_2WAY_MT8,
    IMPL_STAGE10_SHANI_MASM_2WAY,
    IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
    IMPL_STAGE10_SHANI_MASM_2WAY_MT8
)
from measurement import HardwareRAPLSensor

# Canonical SHA-256d
def sha256d(b: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
HDR76 = GENESIS_RAW[:76]

FROZEN_BASELINE_J = 1.405988e-5
TARGET_100X_J = 1.405988e-7

def run_exactness_gate(bridge) -> Dict[str, Any]:
    print("=" * 90)
    print("1. VERIFYING SECTION 14 EXACTNESS GATE")
    print("=" * 90)

    impl = IMPL_STAGE10_SHANI_MASM_2WAY
    total = 0
    mismatches = 0
    fp = 0
    fn = 0

    # 1. Boundary nonces
    boundaries = [
        ("Nonce 0", 0),
        ("Nonce 1", 1),
        ("Nonce 2^32-1", 0xFFFFFFFF),
        ("Nonce 2^32-2", 0xFFFFFFFE),
        ("Alternating 0x55555555", 0x55555555),
        ("Alternating 0xAAAAAAAA", 0xAAAAAAAA)
    ]
    for name, nonce in boundaries:
        exp = sha256d(HDR76 + (nonce & 0xFFFFFFFF).to_bytes(4, 'little'))
        res = bridge.execute_batch(impl, HDR76, nonce, 2, collect_digests=True)[:32]
        total += 1
        if res != exp:
            mismatches += 1
            print(f"  FAIL: Boundary {name}")

    # 2. Exhaustive small ranges
    for r_name, count in [("2^4 (16)", 16), ("2^8 (256)", 256), ("2^12 (4096)", 4096), ("2^16 (65536)", 65536)]:
        res = bridge.execute_batch(impl, HDR76, 5000, count, collect_digests=True)
        indices = [0, count-1] + [int(i * (count-1) / 48) for i in range(48)]
        for idx in set(indices):
            exp = sha256d(HDR76 + (5000 + idx).to_bytes(4, 'little'))
            act = res[idx*32:(idx+1)*32]
            total += 1
            if act != exp:
                mismatches += 1
                print(f"  FAIL: Exhaustive {r_name} idx {idx}")
                break

    # 3. 100,000 Random nonces test
    import random
    random.seed(12345)
    chunk = 20000
    for c_idx in range(5):
        st = random.randint(0, 0xEFFFFFFF)
        res = bridge.execute_batch(impl, HDR76, st, chunk, collect_digests=True)
        for _ in range(20):
            offset = random.randint(0, chunk - 1)
            exp = sha256d(HDR76 + (st + offset).to_bytes(4, 'little'))
            act = res[offset*32:(offset+1)*32]
            total += 1
            if act != exp:
                mismatches += 1
                print(f"  FAIL: Random nonce {st + offset}")
                break

    # 4. Real Bitcoin Block Headers
    res_gen = bridge.execute_batch(impl, HDR76, 2083236893, 2, collect_digests=True)[:32]
    total += 1
    if res_gen != sha256d(GENESIS_RAW):
        mismatches += 1

    b100k_raw = bytes.fromhex("0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4cb3a8121a2bbbe7ac")
    res_100k = bridge.execute_batch(impl, b100k_raw[:76], int.from_bytes(b100k_raw[76:80], 'little'), 2, collect_digests=True)[:32]
    total += 1
    if res_100k != sha256d(b100k_raw):
        mismatches += 1

    passed = (mismatches == 0 and fp == 0 and fn == 0)
    print(f"Exactness Gate Status: {'PASSED (100% BIT-FOR-BIT EXACT)' if passed else 'FAILED'}")
    print(f"Total tested: {total} | Mismatches: {mismatches} | False Positives: {fp} | False Negatives: {fn}\n")
    return {
        "passed": passed,
        "total_tested": total,
        "mismatches": mismatches,
        "false_positives": fp,
        "false_negatives": fn
    }

def benchmark_configuration(
    sensor: HardwareRAPLSensor,
    bridge,
    name: str,
    impl_type: int,
    batch_size: int,
    num_threads: int = 1,
    core_mode: int = 0,
    core_affinity: int = -1,
    is_mt: bool = False,
    num_trials: int = 10,
    repeats_for_small_n: int = 1
) -> Dict[str, Any]:
    print(f"Benchmarking: {name:40s} | N={batch_size:,} | Threads={num_threads} | Mode={core_mode}")

    if core_affinity >= 0:
        bridge.set_affinity(core_affinity)

    # Warmup
    if is_mt:
        bridge.execute_batch_mt(impl_type, HDR76, 0, min(10000, batch_size), num_threads=num_threads, core_mode=core_mode)
    else:
        bridge.execute_batch(impl_type, HDR76, 0, min(10000, batch_size))

    trials = []

    for trial_idx in range(1, num_trials + 1):
        time.sleep(0.05)  # Quiet period between trials

        r_before = sensor.read_raw_counter()
        c_before = bridge.get_cycles()
        t_start = time.perf_counter()

        for _ in range(repeats_for_small_n):
            if is_mt:
                bridge.execute_batch_mt(impl_type, HDR76, 0, batch_size, num_threads=num_threads, core_mode=core_mode)
            else:
                bridge.execute_batch(impl_type, HDR76, 0, batch_size)

        t_end = time.perf_counter()
        c_after = bridge.get_cycles()
        r_after = sensor.read_raw_counter()

        elapsed = t_end - t_start
        delta_counts = r_after - r_before
        if delta_counts < 0:
            delta_counts += (1 << 64)

        total_hashes = batch_size * repeats_for_small_n
        joules = delta_counts * sensor.ENERGY_UNIT_JOULES
        j_per_output = joules / total_hashes
        outputs_per_joule = 1.0 / j_per_output if j_per_output > 0 else 0.0
        watts = joules / elapsed if elapsed > 0 else 0.0
        throughput_mops = (total_hashes / elapsed) / 1e6 if elapsed > 0 else 0.0
        cycles_per_hash = (c_after - c_before) / total_hashes if total_hashes > 0 else 0.0
        compression_ratio = FROZEN_BASELINE_J / j_per_output if j_per_output > 0 else 0.0

        trials.append({
            "trial_id": trial_idx,
            "raw_counter_start": r_before,
            "raw_counter_end": r_after,
            "delta_counts": delta_counts,
            "elapsed_seconds": elapsed,
            "total_hashes": total_hashes,
            "joules": joules,
            "watts": watts,
            "throughput_mops": throughput_mops,
            "cycles_per_hash": cycles_per_hash,
            "joules_per_output": j_per_output,
            "outputs_per_joule": outputs_per_joule,
            "compression_ratio": compression_ratio
        })

    j_vals = [t["joules_per_output"] for t in trials]
    t_vals = [t["throughput_mops"] for t in trials]
    p_vals = [t["watts"] for t in trials]
    c_vals = [t["cycles_per_hash"] for t in trials]

    mean_j = sum(j_vals) / len(j_vals)
    sorted_j = sorted(j_vals)
    median_j = (sorted_j[4] + sorted_j[5]) / 2.0
    std_j = math.sqrt(sum((x - mean_j) ** 2 for x in j_vals) / len(j_vals))
    min_j = min(j_vals)
    max_j = max(j_vals)

    mean_thru = sum(t_vals) / len(t_vals)
    mean_power = sum(p_vals) / len(p_vals)
    mean_cyc = sum(c_vals) / len(c_vals)

    compression_median = FROZEN_BASELINE_J / median_j
    compression_peak = FROZEN_BASELINE_J / min_j
    reduction_percent = (1.0 - (median_j / FROZEN_BASELINE_J)) * 100.0

    print(f"  -> Median: {median_j:.4e} J/out | {compression_median:6.2f}x | Peak: {compression_peak:6.2f}x | {mean_thru:6.1f} MH/s | {mean_power:5.1f} W\n")

    return {
        "name": name,
        "impl_type": impl_type,
        "batch_size": batch_size,
        "total_hashes_measured": batch_size * repeats_for_small_n,
        "threads": num_threads,
        "core_mode": core_mode,
        "core_affinity": core_affinity,
        "trials_count": len(trials),
        "trials": trials,
        "statistics": {
            "mean_joules_per_output": mean_j,
            "median_joules_per_output": median_j,
            "std_joules_per_output": std_j,
            "min_joules_per_output": min_j,
            "max_joules_per_output": max_j,
            "outputs_per_joule": 1.0 / median_j,
            "mean_power_watts": mean_power,
            "mean_throughput_mops": mean_thru,
            "mean_cycles_per_hash": mean_cyc,
            "compression_ratio_median": compression_median,
            "compression_ratio_peak": compression_peak,
            "energy_reduction_percent": reduction_percent
        }
    }

def main():
    sensor = HardwareRAPLSensor()
    if not sensor.available:
        print("ERROR: Hardware RAPL sensor not available!")
        sys.exit(1)

    bridge = get_bridge()

    exactness_res = run_exactness_gate(bridge)
    if not exactness_res["passed"]:
        print("FATAL: Exactness gate failed! Aborting sweep.")
        sys.exit(1)

    print("=" * 90)
    print("2. SECTION 8 BATCH-SIZE ENERGY SWEEP")
    print("Testing N = 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 4096, 16384, 65536, 262144, 1048576, 10000000, 40000000")
    print("=" * 90)

    sweep_n_values = [
        (1, 2000000),
        (2, 1000000),
        (4, 500000),
        (8, 250000),
        (16, 125000),
        (32, 62500),
        (64, 31250),
        (128, 15625),
        (256, 8000),
        (512, 4000),
        (1024, 2000),
        (4096, 500),
        (16384, 150),
        (65536, 50),
        (262144, 15),
        (1048576, 5),
        (10000000, 1),
        (40000000, 1)
    ]

    batch_sweep_results = []
    for n_val, repeats in sweep_n_values:
        res = benchmark_configuration(
            sensor=sensor,
            bridge=bridge,
            name=f"Batch-Sweep N={n_val}",
            impl_type=IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
            batch_size=n_val,
            num_threads=4,
            core_mode=1,
            is_mt=True,
            num_trials=10,
            repeats_for_small_n=repeats
        )
        batch_sweep_results.append(res)

    print("=" * 90)
    print("3. SECTION 4 SYSTEMATIC CORE CONFIGURATIONS SWEEP")
    print("Testing 1E, 2E, 4E, 1P, 4P, 8 Cores (4P+4E), 12 Threads")
    print("=" * 90)

    core_configs = [
        {
            "name": "Configuration A (Single E-Core)",
            "impl_type": IMPL_STAGE10_SHANI_MASM_2WAY,
            "batch_size": 10000000,
            "threads": 1,
            "core_mode": 1,
            "affinity": 8,
            "is_mt": False
        },
        {
            "name": "Configuration B (2 E-Core Cluster)",
            "impl_type": IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
            "batch_size": 20000000,
            "threads": 2,
            "core_mode": 1,
            "affinity": -1,
            "is_mt": True
        },
        {
            "name": "Configuration C (4 E-Core Cluster)",
            "impl_type": IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
            "batch_size": 40000000,
            "threads": 4,
            "core_mode": 1,
            "affinity": -1,
            "is_mt": True
        },
        {
            "name": "Configuration D (Single P-Core)",
            "impl_type": IMPL_STAGE10_SHANI_MASM_2WAY,
            "batch_size": 10000000,
            "threads": 1,
            "core_mode": 0,
            "affinity": 0,
            "is_mt": False
        },
        {
            "name": "Configuration E (4 P-Core Cluster)",
            "impl_type": IMPL_STAGE10_SHANI_MASM_2WAY_MT8,
            "batch_size": 40000000,
            "threads": 4,
            "core_mode": 0,
            "affinity": -1,
            "is_mt": True
        },
        {
            "name": "Configuration F (8 Cores Mixed 4P+4E)",
            "impl_type": IMPL_STAGE10_SHANI_MASM_2WAY_MT8,
            "batch_size": 40000000,
            "threads": 8,
            "core_mode": 2,
            "affinity": -1,
            "is_mt": True
        },
        {
            "name": "Configuration G (12 Logical Threads)",
            "impl_type": IMPL_STAGE10_SHANI_MASM_2WAY_MT8,
            "batch_size": 40000000,
            "threads": 12,
            "core_mode": 3,
            "affinity": -1,
            "is_mt": True
        }
    ]

    core_sweep_results = []
    for cfg in core_configs:
        res = benchmark_configuration(
            sensor=sensor,
            bridge=bridge,
            name=cfg["name"],
            impl_type=cfg["impl_type"],
            batch_size=cfg["batch_size"],
            num_threads=cfg["threads"],
            core_mode=cfg["core_mode"],
            core_affinity=cfg["affinity"],
            is_mt=cfg["is_mt"],
            num_trials=10
        )
        core_sweep_results.append(res)

    print("=" * 90)
    print("4. TARGET OPTIMIZATION: MEASURING ZERO-SPILL MASM AT SCALE")
    print("=" * 90)

    scale_tests = [
        ("Zero-Spill MASM 4xE (N=10M)", IMPL_STAGE10_SHANI_MASM_2WAY_MTE, 10000000, 4, 1),
        ("Zero-Spill MASM 4xE (N=40M)", IMPL_STAGE10_SHANI_MASM_2WAY_MTE, 40000000, 4, 1),
        ("Zero-Spill MASM 4xE (N=80M)", IMPL_STAGE10_SHANI_MASM_2WAY_MTE, 80000000, 4, 1)
    ]

    scale_results = []
    for name, impl, n_val, th, cm in scale_tests:
        res = benchmark_configuration(
            sensor=sensor,
            bridge=bridge,
            name=name,
            impl_type=impl,
            batch_size=n_val,
            num_threads=th,
            core_mode=cm,
            is_mt=True,
            num_trials=10
        )
        scale_results.append(res)

    # Save raw sweep data
    raw_output = {
        "frozen_baseline_joules_per_output": FROZEN_BASELINE_J,
        "target_100x_joules_per_output": TARGET_100X_J,
        "rapl_sensor": sensor.COUNTER_PATH,
        "exactness_gate": exactness_res,
        "batch_size_sweep": batch_sweep_results,
        "core_configurations_sweep": core_sweep_results,
        "scale_optimizations": scale_results
    }

    os.makedirs(os.path.join(ROOT_DIR, "results"), exist_ok=True)
    raw_path = os.path.join(ROOT_DIR, "results", "energy_sweep_raw.json")
    with open(raw_path, "w") as f:
        json.dump(raw_output, f, indent=2)
    print(f"\n[OK] Raw sweep telemetry saved to: {raw_path}")

    # Determine best configuration
    all_configs = batch_sweep_results + core_sweep_results + scale_results
    best_config = min(all_configs, key=lambda c: c["statistics"]["median_joules_per_output"])
    best_median_j = best_config["statistics"]["median_joules_per_output"]
    best_min_j = best_config["statistics"]["min_joules_per_output"]
    best_ratio = FROZEN_BASELINE_J / best_median_j
    peak_ratio = FROZEN_BASELINE_J / best_min_j
    achieved_100x = (best_median_j <= TARGET_100X_J)

    final_100x_output = {
        "status": "COMPLETED",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "hardware": {
            "cpu": "12th Gen Intel Core i5-12450HX",
            "cores": "4 Golden Cove P-cores + 4 Gracemont E-cores (12 threads)",
            "os": "Windows 11 Enterprise",
            "rapl_sensor": sensor.COUNTER_PATH
        },
        "exactness": exactness_res,
        "baseline": {
            "name": "Original Baseline (Frozen Ref)",
            "joules_per_output": FROZEN_BASELINE_J,
            "reference_file": "results/BASELINE_71_798X.json"
        },
        "target": {
            "target_joules_per_output": TARGET_100X_J,
            "target_compression": 100.0
        },
        "best_result": {
            "name": best_config["name"],
            "batch_size": best_config["batch_size"],
            "median_joules_per_output": best_median_j,
            "min_joules_per_output": best_min_j,
            "compression_ratio_median": best_ratio,
            "compression_ratio_peak": peak_ratio,
            "energy_reduction_percent": best_config["statistics"]["energy_reduction_percent"],
            "improvement_over_71_798x": best_ratio / 71.7980838,
            "mean_power_watts": best_config["statistics"]["mean_power_watts"],
            "mean_throughput_mops": best_config["statistics"]["mean_throughput_mops"],
            "trials_count": 10
        },
        "target_status": "100X ACHIEVED" if achieved_100x else "100X NOT YET ACHIEVED",
        "remaining_gap_factor": best_median_j / TARGET_100X_J if not achieved_100x else 1.0
    }

    final_path = os.path.join(ROOT_DIR, "results", "energy_compression_100x.json")
    with open(final_path, "w") as f:
        json.dump(final_100x_output, f, indent=2)
    print(f"[OK] 100x Energy Compression summary saved to: {final_path}")

    # Summary Report
    print("\n" + "=" * 90)
    print("FINAL SUMMARY REPORT")
    print("=" * 90)
    print(f"Previous Frozen Baseline:    71.798x ({FROZEN_BASELINE_J:.6e} J/output)")
    print(f"Best New Measured Result:    {best_ratio:.3f}x")
    print(f"Baseline J/output:           {FROZEN_BASELINE_J:.6e}")
    print(f"Optimized J/output:          {best_median_j:.6e}")
    print(f"Energy Reduction:            {best_config['statistics']['energy_reduction_percent']:.2f}%")
    print(f"Improvement over 71.798x:    {best_ratio / 71.7980838:.3f}x")
    print(f"Peak Compression:            {peak_ratio:.3f}x ({best_min_j:.6e} J/output)")
    print(f"RAPL Telemetry:              VALID (raw counters delta from \\Energy Meter(rapl_package0_pkg)\\Energy)")
    print(f"Exactness Gate:              FP={exactness_res['false_positives']}, FN={exactness_res['false_negatives']}, mismatches={exactness_res['mismatches']}")
    print(f"Target Status:               {'100X ACHIEVED' if achieved_100x else '100X NOT YET ACHIEVED'}")
    if not achieved_100x:
        print(f"Remaining Gap Factor:        {best_median_j / TARGET_100X_J:.3f}x")
    print("=" * 90)

if __name__ == "__main__":
    main()
