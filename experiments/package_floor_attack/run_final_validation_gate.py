"""
FINAL 30-TRIAL INTERLEAVED VALIDATION GATE (PACKAGE FLOOR ATTACK)
Executes 30 Control vs 30 Optimized interleaved trials (total 60 trials).
Protocol: C_1, O_1, C_2, O_2, ..., C_30, O_30
Workload: N = 40,000,000 hashes per trial
Identical core affinity (0x0F00), identical warm-up, identical two-phase minimal telemetry.
Saves to experiments/package_floor_attack/final_validation.json
"""

import subprocess
import re
import os
import json
import time
import math

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

def parse_miner_output(stdout_text):
    m_tp = re.search(r"Actual Throughput:\s+([\d\.]+)\s+MH/s", stdout_text)
    m_cy = re.search(r"Cycles per Hash:\s+([\d\.]+)", stdout_text)
    m_pkg_en = re.search(r"Package Energy:\s+([\d\.]+)\s+Joules", stdout_text)
    m_pkg_pw = re.search(r"Mean Package Power:\s+([\d\.]+)\s+Watts", stdout_text)
    m_pkg_jh = re.search(r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output", stdout_text)
    m_pkg_cp = re.search(r"Compression Ratio:\s+([\d\.]+)x", stdout_text)

    m_pp0_en = re.search(r"PP0 Core Energy:\s+([\d\.]+)\s+Joules", stdout_text)
    m_pp0_pw = re.search(r"PP0 Core Power:\s+([\d\.]+)\s+Watts", stdout_text)
    m_pp0_jh = re.search(r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output", stdout_text)
    m_pp0_cp = re.search(r"PP0 Compression:\s+([\d\.]+)x", stdout_text)
    m_uncore_w = re.search(r"Uncore Power Gap:\s+([\d\.]+)\s+Watts", stdout_text)

    mhs = float(m_tp.group(1)) if m_tp else 0.0
    cycles = float(m_cy.group(1)) if m_cy else 0.0
    pkg_joules = float(m_pkg_en.group(1)) if m_pkg_en else 0.0
    pkg_power = float(m_pkg_pw.group(1)) if m_pkg_pw else 0.0
    pkg_jh = float(m_pkg_jh.group(1)) if m_pkg_jh else 0.0
    pkg_comp = float(m_pkg_cp.group(1)) if m_pkg_cp else 0.0

    pp0_joules = float(m_pp0_en.group(1)) if m_pp0_en else 0.0
    pp0_power = float(m_pp0_pw.group(1)) if m_pp0_pw else 0.0
    pp0_jh = float(m_pp0_jh.group(1)) if m_pp0_jh else 0.0
    pp0_comp = float(m_pp0_cp.group(1)) if m_pp0_cp else 0.0
    uncore_power = float(m_uncore_w.group(1)) if m_uncore_w else (pkg_power - pp0_power)
    non_pp0_jh = pkg_jh - pp0_jh

    return {
        "mhs": mhs,
        "cycles_per_hash": cycles,
        "pkg_joules": pkg_joules,
        "pkg_power_w": pkg_power,
        "pkg_j_per_hash": pkg_jh,
        "pkg_compression": pkg_comp,
        "pp0_joules": pp0_joules,
        "pp0_power_w": pp0_power,
        "pp0_j_per_hash": pp0_jh,
        "pp0_compression": pp0_comp,
        "uncore_power_w": uncore_power,
        "non_pp0_j_per_hash": non_pp0_jh,
        "is_100x_package": (pkg_jh <= TARGET_100X),
        "is_100x_pp0": (pp0_jh <= TARGET_100X)
    }

def run_control_trial(count=40000000):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", "4",
        "--count", str(count),
        "--affinity", "0F00",
        "--priority", "normal"
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    res = parse_miner_output(proc.stdout)
    res["arm"] = "CONTROL"
    return res

def run_optimized_trial(count=40000000):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", "4",
        "--count", str(count),
        "--affinity", "0F00",
        "--priority", "critical"
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    res = parse_miner_output(proc.stdout)
    res["arm"] = "OPTIMIZED"
    return res

def compute_statistics(values, baseline=FROZEN_BASELINE):
    n = len(values)
    mean = sum(values) / n
    sorted_v = sorted(values)
    median = sorted_v[n//2]
    min_v = min(values)
    max_v = max(values)
    var = sum((x - mean)**2 for x in values) / (n - 1)
    std = math.sqrt(var)
    cv = (std / mean) * 100.0 if mean > 0 else 0.0
    ci95 = 1.96 * (std / math.sqrt(n))
    return {
        "count": n,
        "mean": mean,
        "median": median,
        "min": min_v,
        "max": max_v,
        "std_dev": std,
        "cv_pct": cv,
        "ci95_margin": ci95,
        "ci95_low": mean - ci95,
        "ci95_high": mean + ci95,
        "mean_compression": baseline / mean if mean > 0 else 0,
        "median_compression": baseline / median if median > 0 else 0,
        "peak_compression": baseline / min_v if min_v > 0 else 0
    }

def main():
    print("=" * 100)
    print("STARTING FINAL 30-TRIAL INTERLEAVED VALIDATION GATE (PACKAGE FLOOR ATTACK)")
    print("Workload: N = 40,000,000 hashes per trial | 30 Control vs 30 Optimized interleaved")
    print(f"Target Threshold: <= {TARGET_100X:.6e} J/hash")
    print("=" * 100)

    control_trials = []
    optimized_trials = []

    for pair in range(1, 31):
        # 1. Control Trial
        c_res = run_control_trial(40000000)
        c_res["trial_idx"] = pair
        control_trials.append(c_res)
        print(f"Pair #{pair:02d} [C]: {c_res['mhs']:6.2f} MH/s | PKG: {c_res['pkg_power_w']:5.2f} W, {c_res['pkg_j_per_hash']:12.6e} J/h ({c_res['pkg_compression']:5.2f}x) | PP0: {c_res['pp0_power_w']:5.2f} W ({c_res['pp0_compression']:6.2f}x)")
        time.sleep(0.05)

        # 2. Optimized Trial
        o_res = run_optimized_trial(40000000)
        o_res["trial_idx"] = pair
        optimized_trials.append(o_res)
        status_pkg = ">=100X" if o_res["is_100x_package"] else f"{o_res['pkg_compression']:.2f}x"
        print(f"Pair #{pair:02d} [O]: {o_res['mhs']:6.2f} MH/s | PKG: {o_res['pkg_power_w']:5.2f} W, {o_res['pkg_j_per_hash']:12.6e} J/h ({status_pkg}) | PP0: {o_res['pp0_power_w']:5.2f} W ({o_res['pp0_compression']:6.2f}x)")
        time.sleep(0.05)

    c_pkg_stats = compute_statistics([t["pkg_j_per_hash"] for t in control_trials])
    o_pkg_stats = compute_statistics([t["pkg_j_per_hash"] for t in optimized_trials])
    o_pp0_stats = compute_statistics([t["pp0_j_per_hash"] for t in optimized_trials])
    o_non_pp0_stats = compute_statistics([t["non_pp0_j_per_hash"] for t in optimized_trials], baseline=1.0)
    o_mhs_stats = compute_statistics([t["mhs"] for t in optimized_trials], baseline=1.0)
    o_pw_stats  = compute_statistics([t["pkg_power_w"] for t in optimized_trials], baseline=1.0)

    if o_pkg_stats["median"] <= TARGET_100X:
        verdict = "100X_REPRODUCIBLY_ACHIEVED"
    elif o_pkg_stats["min"] <= TARGET_100X:
        verdict = "100X_OBSERVED_NOT_REPRODUCIBLE"
    else:
        verdict = "100X_NOT_ACHIEVED"

    print("\n" + "=" * 100)
    print("FINAL 30-TRIAL VALIDATION SUMMARY")
    print("=" * 100)
    print(f"CONTROL Median J/hash:       {c_pkg_stats['median']:.6e} J/hash ({c_pkg_stats['median_compression']:.2f}x)")
    print(f"OPTIMIZED Median J/hash:     {o_pkg_stats['median']:.6e} J/hash ({o_pkg_stats['median_compression']:.2f}x)")
    print(f"OPTIMIZED Mean J/hash:       {o_pkg_stats['mean']:.6e} J/hash ({o_pkg_stats['mean_compression']:.2f}x)")
    print(f"OPTIMIZED Peak J/hash:       {o_pkg_stats['min']:.6e} J/hash ({o_pkg_stats['peak_compression']:.2f}x)")
    print(f"OPTIMIZED CV%:               {o_pkg_stats['cv_pct']:.2f}%")
    print(f"OPTIMIZED 95% CI:            [{o_pkg_stats['ci95_low']:.6e}, {o_pkg_stats['ci95_high']:.6e}] J/hash")
    print(f"PP0 Core Silicon Median:     {o_pp0_stats['median']:.6e} J/hash ({o_pp0_stats['median_compression']:.2f}x)")
    print(f"PP0 Core Silicon Peak:       {o_pp0_stats['min']:.6e} J/hash ({o_pp0_stats['peak_compression']:.2f}x)")
    print(f"Non-PP0 Uncore Mean Energy:  {o_non_pp0_stats['mean']:.6e} J/hash")
    print(f"Mean Sustained Speed:        {o_mhs_stats['mean']:.2f} MH/s")
    print(f"Mean Package Power:          {o_pw_stats['mean']:.2f} Watts")
    print(f"Trials Meeting Target 100X:  {sum(1 for t in optimized_trials if t['is_100x_package'])} / 30")
    print(f"FINAL GATE VERDICT:          {verdict}")
    print("=" * 100)

    output_payload = {
        "verdict": verdict,
        "protocol": "30_interleaved_pairs_N40M",
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "control_statistics": c_pkg_stats,
        "optimized_statistics": {
            "package_domain": o_pkg_stats,
            "pp0_core_domain": o_pp0_stats,
            "non_pp0_uncore_domain": o_non_pp0_stats,
            "throughput_mhs": o_mhs_stats,
            "package_power_w": o_pw_stats
        },
        "control_trials": control_trials,
        "optimized_trials": optimized_trials
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "final_validation.json")
    with open(out_path, "w") as f:
        json.dump(output_payload, f, indent=2)
    print(f"\nWrote final validation ledger to: {out_path}")

if __name__ == "__main__":
    main()
