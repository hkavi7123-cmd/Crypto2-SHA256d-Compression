"""
EXPERIMENT 2: PACKAGE OVERHEAD & UNCORE GAP ANALYSIS
Investigates the package-domain overhead vs core PP0 silicon:
  - Worker topology: 1, 2, 3, 4 workers
  - Core placement: E-core masks (0x0F00, 0x0300, 0x0C00, 0x0500, 0x0700, 0x0E00) vs P-core (0x000F)
  - Thread priority: normal, high, critical
  - Batch size: 16M, 32M, 64M, 128M, 256M
Measures:
  - Core compute (PP0) energy & power
  - Uncore/SoC floor (Package - PP0)
  - Uncore fraction of package power
  - Joules/hash and compression in both domains
Saves results to experiments/100x_final_attack/package_overhead_analysis.json
"""

import subprocess
import re
import os
import json
import time

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

def run_trial(count=30000000, threads=4, affinity="0F00", priority="critical"):
    cmd = [
        "miner.exe", "--energy-optimal",
        "--threads", str(threads),
        "--count", str(count),
        "--affinity", affinity,
        "--priority", priority
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    out = proc.stdout

    m_tp = re.search(r"Actual Throughput:\s+([\d\.]+)\s+MH/s", out)
    m_cy = re.search(r"Cycles per Hash:\s+([\d\.]+)", out)
    m_pkg_en = re.search(r"Package Energy:\s+([\d\.]+)\s+Joules", out)
    m_pkg_pw = re.search(r"Mean Package Power:\s+([\d\.]+)\s+Watts", out)
    m_pkg_jh = re.search(r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pkg_cp = re.search(r"Compression Ratio:\s+([\d\.]+)x", out)

    m_pp0_en = re.search(r"PP0 Core Energy:\s+([\d\.]+)\s+Joules", out)
    m_pp0_pw = re.search(r"PP0 Core Power:\s+([\d\.]+)\s+Watts", out)
    m_pp0_jh = re.search(r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pp0_cp = re.search(r"PP0 Compression:\s+([\d\.]+)x", out)
    m_uncore_w = re.search(r"Uncore Power Gap:\s+([\d\.]+)\s+Watts", out)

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
        "uncore_pct": (uncore_power / pkg_power * 100.0) if pkg_power > 0 else 0.0
    }

def run_averaged_point(name, count, threads, affinity, priority, n_trials=3):
    print(f"\n---> Evaluating: {name} (threads={threads}, mask=0x{affinity}, prio={priority}, count={count//1000000}M)")
    trials = []
    for i in range(1, n_trials + 1):
        res = run_trial(count, threads, affinity, priority)
        res["trial_idx"] = i
        trials.append(res)
        print(f"  Trial #{i}: {res['mhs']:6.2f} MH/s | Pkg: {res['pkg_power_w']:5.2f} W, {res['pkg_j_per_hash']:12.6e} J/h ({res['pkg_compression']:5.2f}x) | PP0: {res['pp0_power_w']:5.2f} W ({res['pp0_compression']:6.2f}x) | Uncore: {res['uncore_power_w']:4.2f} W ({res['uncore_pct']:4.1f}%)")
        time.sleep(0.05)

    n = len(trials)
    mean_mhs = sum(t["mhs"] for t in trials) / n
    mean_pkg_pw = sum(t["pkg_power_w"] for t in trials) / n
    mean_pkg_jh = sum(t["pkg_j_per_hash"] for t in trials) / n
    mean_pp0_pw = sum(t["pp0_power_w"] for t in trials) / n
    mean_pp0_jh = sum(t["pp0_j_per_hash"] for t in trials) / n
    mean_uncore_pw = sum(t["uncore_power_w"] for t in trials) / n
    mean_uncore_pct = sum(t["uncore_pct"] for t in trials) / n

    return {
        "name": name,
        "parameters": {
            "count": count,
            "threads": threads,
            "affinity": affinity,
            "priority": priority
        },
        "summary": {
            "mean_mhs": mean_mhs,
            "mean_pkg_power_w": mean_pkg_pw,
            "mean_pkg_j_per_hash": mean_pkg_jh,
            "mean_pkg_compression": FROZEN_BASELINE / mean_pkg_jh if mean_pkg_jh > 0 else 0,
            "mean_pp0_power_w": mean_pp0_pw,
            "mean_pp0_j_per_hash": mean_pp0_jh,
            "mean_pp0_compression": FROZEN_BASELINE / mean_pp0_jh if mean_pp0_jh > 0 else 0,
            "mean_uncore_power_w": mean_uncore_pw,
            "mean_uncore_pct": mean_uncore_pct
        },
        "trials": trials
    }

def main():
    print("=" * 100)
    print("STARTING PACKAGE OVERHEAD & UNCORE GAP ANALYSIS")
    print("=" * 100)

    results = {}

    # 1. Worker Topology Sweep (1, 2, 3, 4 workers on Gracemont 0x0F00)
    print("\n[SECTION 1] WORKER TOPOLOGY SWEEP")
    worker_results = []
    for w in [1, 2, 3, 4]:
        rec = run_averaged_point(f"Topology_{w}_Workers", count=30000000, threads=w, affinity="0F00", priority="critical", n_trials=3)
        worker_results.append(rec)
    results["worker_topology"] = worker_results

    # 2. Core Placement & Mask Sweep
    print("\n[SECTION 2] CORE PLACEMENT & AFFINITY MASK SWEEP")
    core_masks = [
        ("Mask_0x0F00_All4_Ecores", 4, "0F00"),
        ("Mask_0x0300_Ecores_8_9",  2, "0300"),
        ("Mask_0x0C00_Ecores_10_11", 2, "0C00"),
        ("Mask_0x0500_Ecores_8_10", 2, "0500"),
        ("Mask_0x0700_Ecores_8_9_10", 3, "0700"),
        ("Mask_0x0E00_Ecores_9_10_11", 3, "0E00"),
        ("Mask_0x000F_Pcores_0_1_2_3", 4, "000F")
    ]
    core_results = []
    for name, th, mask in core_masks:
        rec = run_averaged_point(name, count=30000000, threads=th, affinity=mask, priority="critical", n_trials=3)
        core_results.append(rec)
    results["core_placement"] = core_results

    # 3. Thread Priority Sweep
    print("\n[SECTION 3] THREAD SCHEDULING PRIORITY SWEEP")
    prio_results = []
    for prio in ["normal", "high", "critical"]:
        rec = run_averaged_point(f"Priority_{prio.upper()}", count=30000000, threads=4, affinity="0F00", priority=prio, n_trials=3)
        prio_results.append(rec)
    results["thread_priority"] = prio_results

    # 4. Batch Size Sweep (16M, 32M, 64M, 128M, 256M)
    print("\n[SECTION 4] BATCH SIZE FINE SWEEP")
    batch_results = []
    for cnt in [16000000, 32000000, 64000000, 128000000, 256000000]:
        rec = run_averaged_point(f"Batch_{cnt//1000000}M", count=cnt, threads=4, affinity="0F00", priority="critical", n_trials=3)
        batch_results.append(rec)
    results["batch_size"] = batch_results

    # Save to JSON
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "package_overhead_analysis.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n[DONE] Package overhead analysis saved to: {out_path}")

if __name__ == "__main__":
    main()
