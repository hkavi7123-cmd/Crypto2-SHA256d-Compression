"""
ATTACK H: OPERATING POINT CANDIDATE MATRIX & TOP CANDIDATE IDENTIFICATION
Aggregates and normalizes all physical operating points explored across Attacks A through G:
  - Ranks candidates by Whole-Package J/hash
  - Computes compression_pkg, compression_pp0, compression_nonPP0
  - Computes hashes/sec, hashes/joule, watts, energy/hash
  - Executes 10 pre-validation exploratory trials on the top candidate
Output: experiments/package_decoupling_attack/attack_h_candidate_matrix.json
"""

import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import run_miner_trial, FROZEN_BASELINE, TARGET_100X

def run_attack_h():
    print("=" * 90)
    print("STARTING ATTACK H: CANDIDATE MATRIX & PRE-VALIDATION EXPLORATION")
    print("=" * 90)

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Load results from Attacks A through G
    files = {
        "A": os.path.join(base_dir, "attack_a_noncore_elimination.json"),
        "B": os.path.join(base_dir, "attack_b_minimum_uncore_sweep.json"),
        "C": os.path.join(base_dir, "attack_c_core_density.json"),
        "D": os.path.join(base_dir, "attack_d_memory_decoupling.json"),
        "E": os.path.join(base_dir, "attack_e_kernel_traffic.json"),
        "F": os.path.join(base_dir, "attack_f_power_management.json"),
        "G": os.path.join(base_dir, "attack_g_long_duration.json")
    }

    loaded_data = {}
    for k, p in files.items():
        if os.path.exists(p):
            with open(p, "r") as f:
                loaded_data[k] = json.load(f)

    # Compile candidate list
    candidates = []

    # From C: Core scaling
    if "C" in loaded_data:
        for c in loaded_data["C"].get("core_configurations", []):
            candidates.append({
                "id": f"CORE_COUNT_{c['core_count']}",
                "name": f"{c['core_count']} E-Cores (Affinity {c['affinity_mask']}, 20M)",
                "source": "Attack C",
                "threads": c["threads"],
                "count": 20000000,
                "affinity": c["affinity_mask"].replace("0x", ""),
                "priority": "critical",
                "kernel": "energy_opt",
                "mhs": c["mean_mhs"],
                "pkg_w": c["mean_pkg_power_w"],
                "pp0_w": c["mean_pp0_power_w"],
                "nonpp0_w": c["mean_nonpp0_power_w"],
                "pkg_jh": c["mean_pkg_j_per_hash"],
                "pp0_jh": c["mean_pp0_j_per_hash"],
                "nonpp0_jh": c["mean_nonpp0_j_per_hash"]
            })

    # From E: Kernels
    if "E" in loaded_data:
        for k in loaded_data["E"].get("kernel_evaluations", []):
            candidates.append({
                "id": f"KERNEL_{k['kernel_name'].upper()}",
                "name": f"Kernel: {k['kernel_name']} (4 Cores, 20M)",
                "source": "Attack E",
                "threads": 4,
                "count": k["workload_count"],
                "affinity": "0F00",
                "priority": "critical",
                "kernel": k["kernel_name"],
                "mhs": k["mean_mhs"],
                "pkg_w": k["mean_pkg_power_w"],
                "pp0_w": k["mean_pp0_power_w"],
                "nonpp0_w": k["mean_nonpp0_power_w"],
                "pkg_jh": k["mean_pkg_j_per_hash"],
                "pp0_jh": k["mean_pp0_j_per_hash"],
                "nonpp0_jh": k["mean_nonpp0_j_per_hash"]
            })

    # From G: Batch scaling
    if "G" in loaded_data:
        for b in loaded_data["G"].get("batch_evaluations", []):
            candidates.append({
                "id": f"BATCH_{b['batch_name']}",
                "name": f"Extended Batch: {b['batch_name']} ({b['hash_count']:,} hashes)",
                "source": "Attack G",
                "threads": 4,
                "count": b["hash_count"],
                "affinity": "0F00",
                "priority": "critical",
                "kernel": "energy_opt",
                "mhs": b["mean_mhs"],
                "pkg_w": b["mean_pkg_power_w"],
                "pp0_w": b["mean_pp0_power_w"],
                "nonpp0_w": b["mean_nonpp0_power_w"],
                "pkg_jh": b["mean_pkg_j_per_hash"],
                "pp0_jh": b["mean_pp0_j_per_hash"],
                "nonpp0_jh": b["mean_nonpp0_j_per_hash"]
            })

    # Calculate full metrics
    for c in candidates:
        c["compression_pkg"] = FROZEN_BASELINE / c["pkg_jh"] if c["pkg_jh"] > 0 else 0
        c["compression_pp0"] = FROZEN_BASELINE / c["pp0_jh"] if c["pp0_jh"] > 0 else 0
        c["compression_nonpp0"] = FROZEN_BASELINE / c["nonpp0_jh"] if c["nonpp0_jh"] > 0 else 0
        c["hashes_per_joule"] = 1.0 / c["pkg_jh"] if c["pkg_jh"] > 0 else 0
        c["hashes_per_second"] = c["mhs"] * 1e6
        c["target_100x_satisfied"] = (c["pkg_jh"] <= TARGET_100X)

    # Sort strictly by lowest PKG J/hash
    candidates.sort(key=lambda x: x["pkg_jh"])

    print("\nRANKED OPERATING POINT MATRIX:")
    print("-" * 105)
    print(f"{'Rank':<5} | {'Candidate Name':<38} | {'MH/s':<7} | {'PKG W':<6} | {'PP0 W':<6} | {'PKG J/hash':<13} | {'PKG Comp':<9}")
    print("-" * 105)
    for idx, c in enumerate(candidates):
        print(f"{idx+1:<5} | {c['name']:<38} | {c['mhs']:<7.2f} | {c['pkg_w']:<6.2f} | {c['pp0_w']:<6.2f} | {c['pkg_jh']:<13.6e} | {c['compression_pkg']:<9.2f}x")
    print("-" * 105)

    top_cand = candidates[0] if candidates else None

    # Pre-validation requirement (Section 20): At least 10 exploratory trials on top candidate
    print(f"\n>>> Running 10 Pre-Validation Exploratory Trials on Top Candidate: {top_cand['name']} (with Process Isolation)...")
    from process_isolator import IsolatedExecution
    preval_trials = []
    with IsolatedExecution():
        for t_idx in range(10):
            time.sleep(1.0)
            t = run_miner_trial(
                count=top_cand["count"],
                threads=top_cand["threads"],
                affinity=top_cand["affinity"],
                priority=top_cand["priority"],
                kernel_name=top_cand["kernel"]
            )
            preval_trials.append(t)
            print(f"  [Preval {t_idx+1}] {t['mhs']:.2f} MH/s | PKG: {t['pkg_power_w']:.2f}W ({t['pkg_j_per_hash']:.6e} J/h, {t['pkg_compression']:.2f}x) | PP0: {t['pp0_power_w']:.2f}W ({t['pp0_compression']:.2f}x) | Non-PP0: {t['nonpp0_power_w']:.2f}W")

    preval_pkg_jhs = [t["pkg_j_per_hash"] for t in preval_trials]
    preval_pkg_jhs.sort()
    preval_median_pkg_jh = preval_pkg_jhs[len(preval_pkg_jhs) // 2]
    preval_median_comp = FROZEN_BASELINE / preval_median_pkg_jh
    preval_best_pkg_jh = min(preval_pkg_jhs)
    preval_best_comp = FROZEN_BASELINE / preval_best_pkg_jh

    results = {
        "attack": "ATTACK_H_CANDIDATE_MATRIX",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "candidate_matrix": candidates,
        "top_candidate": top_cand,
        "prevalidation_10_trials": {
            "candidate_id": top_cand["id"],
            "median_pkg_j_per_hash": preval_median_pkg_jh,
            "median_pkg_compression": preval_median_comp,
            "best_pkg_j_per_hash": preval_best_pkg_jh,
            "best_pkg_compression": preval_best_comp,
            "trials_crossing_100x": sum(1 for t in preval_trials if t["pkg_j_per_hash"] <= TARGET_100X),
            "trials": preval_trials
        }
    }

    print("\n" + "=" * 90)
    print(f"PRE-VALIDATION 10-TRIAL SUMMARY:")
    print(f"  Top Candidate:        {top_cand['name']}")
    print(f"  Median PKG J/hash:    {preval_median_pkg_jh:.6e} ({preval_median_comp:.2f}x)")
    print(f"  Best PKG J/hash:      {preval_best_pkg_jh:.6e} ({preval_best_comp:.2f}x)")
    print(f"  Trials Crossing 100x: {results['prevalidation_10_trials']['trials_crossing_100x']} / 10")
    print("=" * 90)

    out_file = os.path.join(base_dir, "attack_h_candidate_matrix.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"[DONE] Saved Attack H results to {out_file}")
    return results

if __name__ == "__main__":
    run_attack_h()
