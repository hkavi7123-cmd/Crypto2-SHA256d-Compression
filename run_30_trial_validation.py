import subprocess
import re
import json
import time
import math
import os

ROOT_DIR = "d:\\crypto2"
MINER_EXE = os.path.join(ROOT_DIR, "miner.exe")
FROZEN_BASELINE = 1.405988e-5
TARGET_100X = 1.405988e-7

BATCH_SIZE = 40000000
THREADS = 4
AFFINITY = "0F00"
NUM_PAIRS = 30 # 30 control, 30 candidate

def parse_miner_output(output):
    data = {}
    patterns = {
        "mhs": r"Actual Throughput:\s+([\d\.]+)\s+MH/s",
        "elapsed": r"Elapsed Time:\s+([\d\.]+)\s+seconds",
        "cycles_per_hash": r"Cycles per Hash:\s+([\d\.]+)",
        "joules_pkg": r"Package Energy:\s+([\d\.]+)\s+Joules",
        "watts_pkg": r"Mean Package Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pkg": r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_pkg": r"Compression Ratio:\s+([\d\.]+)x",
        "joules_pp0": r"PP0 Core Energy:\s+([\d\.]+)\s+Joules",
        "watts_pp0": r"PP0 Core Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pp0": r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_pp0": r"PP0 Compression:\s+([\d\.]+)x",
        "joules_pp1": r"PP1 iGPU Energy:\s+([\d\.]+)\s+Joules",
        "watts_pp1": r"PP1 iGPU Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pp1": r"PP1 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "watts_nonpp0": r"Non-PP0 Uncore Gap:\s+([\d\.]+)\s+Watts",
        "j_per_hash_nonpp0": r"Non-PP0 J/output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_nonpp0": r"Non-PP0 Compression:\s+([\d\.]+)x",
    }
    for k, pat in patterns.items():
        m = re.search(pat, output)
        if m:
            data[k] = float(m.group(1))
        else:
            data[k] = 0.0
    return data

def run_single(kernel_id):
    cmd = [
        MINER_EXE,
        "--energy-optimal",
        "--kernel", kernel_id,
        "--threads", str(THREADS),
        "--affinity", AFFINITY,
        "--count", str(BATCH_SIZE)
    ]
    time.sleep(1.0) # Settle system between runs
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT_DIR)
    if res.returncode != 0:
        return None
    return parse_miner_output(res.stdout)

def calc_stats(values):
    if not values:
        return {}
    n = len(values)
    s_vals = sorted(values)
    median = (s_vals[n//2 - 1] + s_vals[n//2]) / 2.0 if n % 2 == 0 else s_vals[n//2]
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / (n - 1) if n > 1 else 0.0
    std = math.sqrt(variance)
    cv = (std / mean) * 100.0 if mean > 0 else 0.0
    ci95_margin = 1.96 * (std / math.sqrt(n)) if n > 1 else 0.0
    return {
        "count": n,
        "median": median,
        "mean": mean,
        "std": std,
        "cv_pct": cv,
        "min": min(values),
        "max": max(values),
        "ci95_low": mean - ci95_margin,
        "ci95_high": mean + ci95_margin
    }

def main():
    print("=" * 80)
    print("30-TRIAL INTERLEAVED VALIDATION (CONTROL 2-WAY VS CANDIDATE B 4-WAY)")
    print("=" * 80)

    control_trials = []
    candidate_trials = []

    for trial_idx in range(1, NUM_PAIRS + 1):
        print(f"\n--- Interleaved Trial Pair {trial_idx}/{NUM_PAIRS} ---")
        
        # 1. Control Run
        c_data = run_single("energy_opt")
        if c_data:
            c_data["trial"] = trial_idx
            control_trials.append(c_data)
            print(f"  [Pair {trial_idx:02d} - Control 2-Way]   {c_data['mhs']:.2f} MH/s | PKG {c_data['watts_pkg']:.2f} W | PP0 {c_data['watts_pp0']:.2f} W | PKG J/hash: {c_data['j_per_hash_pkg']:.4e} ({c_data['compression_pkg']:.2f}x)")
        
        # 2. Candidate B Run
        b_data = run_single("4way_b")
        if b_data:
            b_data["trial"] = trial_idx
            candidate_trials.append(b_data)
            print(f"  [Pair {trial_idx:02d} - Candidate B 4-Way] {b_data['mhs']:.2f} MH/s | PKG {b_data['watts_pkg']:.2f} W | PP0 {b_data['watts_pp0']:.2f} W | PKG J/hash: {b_data['j_per_hash_pkg']:.4e} ({b_data['compression_pkg']:.2f}x)")

    # Extract metrics for statistics
    ctrl_pkg_j = [d["j_per_hash_pkg"] for d in control_trials]
    ctrl_pkg_comp = [d["compression_pkg"] for d in control_trials]
    ctrl_pp0_j = [d["j_per_hash_pp0"] for d in control_trials]
    ctrl_pp0_comp = [d["compression_pp0"] for d in control_trials]
    ctrl_mhs = [d["mhs"] for d in control_trials]
    ctrl_pkg_w = [d["watts_pkg"] for d in control_trials]
    ctrl_pp0_w = [d["watts_pp0"] for d in control_trials]
    ctrl_nonpp0_w = [d["watts_nonpp0"] for d in control_trials]

    cand_pkg_j = [d["j_per_hash_pkg"] for d in candidate_trials]
    cand_pkg_comp = [d["compression_pkg"] for d in candidate_trials]
    cand_pp0_j = [d["j_per_hash_pp0"] for d in candidate_trials]
    cand_pp0_comp = [d["compression_pp0"] for d in candidate_trials]
    cand_mhs = [d["mhs"] for d in candidate_trials]
    cand_pkg_w = [d["watts_pkg"] for d in candidate_trials]
    cand_pp0_w = [d["watts_pp0"] for d in candidate_trials]
    cand_nonpp0_w = [d["watts_nonpp0"] for d in candidate_trials]

    summary = {
        "experiment": "30-Trial Interleaved Validation Gate",
        "workload_hashes_per_trial": BATCH_SIZE,
        "active_cluster": "Gracemont E-cores (Affinity 0x0F00, 4 cores)",
        "control_kernel": "energy_opt (Validated 2-Way Baseline)",
        "candidate_kernel": "4way_b (Unrolled 4-Way Dual-Pair)",
        "control_stats": {
            "pkg_j_per_hash": calc_stats(ctrl_pkg_j),
            "pkg_compression": calc_stats(ctrl_pkg_comp),
            "pp0_j_per_hash": calc_stats(ctrl_pp0_j),
            "pp0_compression": calc_stats(ctrl_pp0_comp),
            "throughput_mhs": calc_stats(ctrl_mhs),
            "pkg_power_watts": calc_stats(ctrl_pkg_w),
            "pp0_power_watts": calc_stats(ctrl_pp0_w),
            "nonpp0_power_watts": calc_stats(ctrl_nonpp0_w),
            "trials_ge_100x": sum(1 for x in ctrl_pkg_j if x <= TARGET_100X)
        },
        "candidate_b_stats": {
            "pkg_j_per_hash": calc_stats(cand_pkg_j),
            "pkg_compression": calc_stats(cand_pkg_comp),
            "pp0_j_per_hash": calc_stats(cand_pp0_j),
            "pp0_compression": calc_stats(cand_pp0_comp),
            "throughput_mhs": calc_stats(cand_mhs),
            "pkg_power_watts": calc_stats(cand_pkg_w),
            "pp0_power_watts": calc_stats(cand_pp0_w),
            "nonpp0_power_watts": calc_stats(cand_nonpp0_w),
            "trials_ge_100x": sum(1 for x in cand_pkg_j if x <= TARGET_100X)
        },
        "raw_control_trials": control_trials,
        "raw_candidate_b_trials": candidate_trials
    }

    out_file = os.path.join(ROOT_DIR, "experiments", "four_way_sha_attack", "validation_30_trial_gate.json")
    with open(out_file, "w") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 80)
    print("30-TRIAL INTERLEAVED VALIDATION SUMMARY:")
    print("=" * 80)
    print(f"Control 2-Way PKG J/hash Median:       {summary['control_stats']['pkg_j_per_hash']['median']:.6e} ({summary['control_stats']['pkg_compression']['median']:.2f}x)")
    print(f"Candidate B 4-Way PKG J/hash Median:     {summary['candidate_b_stats']['pkg_j_per_hash']['median']:.6e} ({summary['candidate_b_stats']['pkg_compression']['median']:.2f}x)")
    print(f"Control 2-Way PP0 J/hash Median:       {summary['control_stats']['pp0_j_per_hash']['median']:.6e} ({summary['control_stats']['pp0_compression']['median']:.2f}x)")
    print(f"Candidate B 4-Way PP0 J/hash Median:     {summary['candidate_b_stats']['pp0_j_per_hash']['median']:.6e} ({summary['candidate_b_stats']['pp0_compression']['median']:.2f}x)")
    print(f"Control 2-Way Throughput Median:       {summary['control_stats']['throughput_mhs']['median']:.2f} MH/s")
    print(f"Candidate B 4-Way Throughput Median:     {summary['candidate_b_stats']['throughput_mhs']['median']:.2f} MH/s")
    print(f"Control Trials >= 100x:                {summary['control_stats']['trials_ge_100x']}/30")
    print(f"Candidate B Trials >= 100x:            {summary['candidate_b_stats']['trials_ge_100x']}/30")
    print(f"Saved complete gate data to: {out_file}")

if __name__ == "__main__":
    main()
