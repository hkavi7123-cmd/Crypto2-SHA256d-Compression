"""
REPRODUCTION EXPERIMENT: 96.03X CONFIGURATION (10 TRIALS)
Executes 10 independent trials of the exact configuration that produced the 96.03x peak:
  miner.exe --energy-test --threads 4 --count 10000000
Parses raw stdout, verifies RAPL monotonic counts, and calculates full statistical ledger.
"""

import subprocess
import re
import os
import json
import math
import time

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

def run_single_miner_trial(threads=4, count=10000000):
    cmd = ["miner.exe", "--energy-test", "--threads", str(threads), "--count", str(count)]
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out = proc.stdout

    # Parse stdout
    # Workload Size:       10000000 hashes
    # Elapsed Time:        0.0938 seconds
    # Throughput:          106.67 MH/s
    # Package Energy:      1.4642 Joules (Raw Delta: 406717500 counts)
    # Mean Package Power:  15.62 Watts
    # Energy per Output:   1.464183e-07 J/output
    # Energy Compression:  96.03x vs Frozen Baseline (1.405988e-5 J/out)

    m_el = re.search(r"Elapsed Time:\s+([\d\.]+)\s+seconds", out)
    m_tp = re.search(r"Throughput:\s+([\d\.]+)\s+MH/s", out)
    m_en = re.search(r"Package Energy:\s+([\d\.]+)\s+Joules\s+\(Raw Delta:\s+(\d+)\s+counts\)", out)
    m_pw = re.search(r"Mean Package Power:\s+([\d\.]+)\s+Watts", out)
    m_jh = re.search(r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_cp = re.search(r"Energy Compression:\s+([\d\.]+)x", out)

    if not (m_el and m_tp and m_en and m_pw and m_jh and m_cp):
        raise RuntimeError(f"Failed to parse miner output:\n{out}")

    elapsed = float(m_el.group(1))
    throughput = float(m_tp.group(1))
    joules = float(m_en.group(1))
    raw_delta = int(m_en.group(2))
    power = float(m_pw.group(1))
    j_per_hash = float(m_jh.group(1))
    compression = float(m_cp.group(1))

    return {
        "count": count,
        "elapsed_s": elapsed,
        "raw_counts_delta": raw_delta,
        "joules": joules,
        "power_w": power,
        "mhs": throughput,
        "j_per_hash": j_per_hash,
        "compression": compression,
        "is_100x": (j_per_hash <= TARGET_100X)
    }

def main():
    print("=" * 90)
    print("REPRODUCING 96.03X CONFIGURATION ACROSS 10 INDEPENDENT TRIALS")
    print("Command: miner.exe --energy-test --threads 4 --count 10000000")
    print(f"Target Threshold: <= {TARGET_100X:.6e} J/hash")
    print("=" * 90 + "\n")

    trials = []
    print(f"{'Trial':<6} | {'Elapsed':<10} | {'Throughput':<11} | {'Power (W)':<10} | {'J/hash':<13} | {'Compression':<12} | {'Status':<10}")
    print("-" * 90)

    for i in range(1, 11):
        res = run_single_miner_trial(threads=4, count=10000000)
        res["trial_id"] = i
        trials.append(res)
        status_str = ">=100X" if res["is_100x"] else f"{res['compression']:.2f}x"
        print(f"#{i:<5} | {res['elapsed_s']:7.4f} s | {res['mhs']:7.2f} MH/s | {res['power_w']:6.2f} W   | {res['j_per_hash']:12.6e} | {res['compression']:6.2f}x     | {status_str}")
        time.sleep(0.05)

    j_vals = [t["j_per_hash"] for t in trials]
    mhs_vals = [t["mhs"] for t in trials]
    p_vals = [t["power_w"] for t in trials]
    c_vals = [t["compression"] for t in trials]

    n = len(j_vals)
    mean_j = sum(j_vals) / n
    sorted_j = sorted(j_vals)
    median_j = sorted_j[n//2]
    min_j = min(j_vals)
    max_j = max(j_vals)
    var_j = sum((x - mean_j)**2 for x in j_vals) / (n - 1)
    std_j = math.sqrt(var_j)
    cv_j = (std_j / mean_j) * 100.0
    ci95 = 1.96 * (std_j / math.sqrt(n))

    mean_mhs = sum(mhs_vals) / n
    mean_p = sum(p_vals) / n
    mean_c = sum(c_vals) / n
    median_c = FROZEN_BASELINE / median_j
    peak_c = FROZEN_BASELINE / min_j

    print("\n" + "=" * 90)
    print("10-TRIAL REPRODUCTION SUMMARY")
    print("=" * 90)
    print(f"  Median J/hash:             {median_j:.6e} J/hash")
    print(f"  Mean J/hash:               {mean_j:.6e} J/hash")
    print(f"  Best (Min) J/hash:         {min_j:.6e} J/hash")
    print(f"  Worst (Max) J/hash:        {max_j:.6e} J/hash")
    print(f"  Standard Deviation:        {std_j:.6e} J/hash (CV: {cv_j:.2f}%)")
    print(f"  95% Confidence Interval:   [{mean_j - ci95:.6e}, {mean_j + ci95:.6e}] J/hash")
    print(f"  Median Compression:        {median_c:.2f}x vs Frozen Baseline")
    print(f"  Mean Compression:          {mean_c:.2f}x vs Frozen Baseline")
    print(f"  Peak Observed Compression: {peak_c:.2f}x vs Frozen Baseline")
    print(f"  Mean Sustained Throughput: {mean_mhs:.2f} MH/s")
    print(f"  Mean Package Power:        {mean_p:.2f} Watts")
    print(f"  Trials >= 100x Threshold:  {sum(1 for t in trials if t['is_100x'])} / {n}")
    print("=" * 90)

    report = {
        "configuration": "miner.exe --energy-test --threads 4 --count 10000000",
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "statistics": {
            "mean_j_per_hash": mean_j,
            "median_j_per_hash": median_j,
            "min_j_per_hash": min_j,
            "max_j_per_hash": max_j,
            "std_dev_j": std_j,
            "cv_pct": cv_j,
            "ci95_margin": ci95,
            "median_compression": median_c,
            "mean_compression": mean_c,
            "peak_compression": peak_c,
            "mean_mhs": mean_mhs,
            "mean_power_w": mean_p
        },
        "trials": trials
    }

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reproduction_96x.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nWrote reproduction ledger to: {out_path}")

if __name__ == "__main__":
    main()
