"""
ATTACK E: ZERO-COPY & ZERO-STATE-TRAFFIC KERNEL EVALUATION
Evaluates kernel candidates under identical hardware, core affinity, and batch conditions:
  E1: kernel_energy_opt (Constant-fused tables, zero-copy Hash1->Hash2, 0 stack spills)
  E2: kernel_candidate_D (Shared round key, 0 stack spills)
  E3: kernel_shani_2way (Baseline SHA-NI 2-way)
  E4: scalar (Reference fallback)
Output: experiments/package_decoupling_attack/attack_e_kernel_traffic.json
"""

import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import run_miner_trial, FROZEN_BASELINE, TARGET_100X

def run_attack_e():
    print("=" * 90)
    print("STARTING ATTACK E: ZERO-COPY & ZERO-STATE-TRAFFIC KERNEL EVALUATION")
    print("=" * 90)

    kernels = [
        {"name": "energy_opt", "desc": "Phase 5 Energy-Optimal (Constant-fused tables, 0 stack spills)", "count": 20000000},
        {"name": "candidate_d", "desc": "Candidate D (Shared round key, 0 stack spills)", "count": 20000000},
        {"name": "shani_2way", "desc": "Baseline 2-Way SHA-NI", "count": 20000000},
        {"name": "scalar", "desc": "Scalar Reference Pipeline", "count": 2000000}
    ]

    results = {
        "attack": "ATTACK_E_KERNEL_TRAFFIC_EVALUATION",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "kernel_evaluations": []
    }

    for k in kernels:
        name = k["name"]
        desc = k["desc"]
        cnt = k["count"]
        print(f"\n>>> Evaluating Kernel: {name} ({desc})...")

        # Warmup
        run_miner_trial(count=min(cnt, 2000000), threads=4, affinity="0F00", priority="critical", kernel_name=name)

        trials = []
        for t_idx in range(4):
            t = run_miner_trial(count=cnt, threads=4, affinity="0F00", priority="critical", kernel_name=name)
            trials.append(t)
            print(f"  [Trial {t_idx+1}] {t['mhs']:.2f} MH/s | PKG: {t['pkg_power_w']:.2f}W ({t['pkg_j_per_hash']:.6e} J/h) | PP0: {t['pp0_power_w']:.2f}W | Non-PP0: {t['nonpp0_power_w']:.2f}W")

        mean_mhs = sum(t["mhs"] for t in trials) / len(trials)
        mean_pkg_w = sum(t["pkg_power_w"] for t in trials) / len(trials)
        mean_pp0_w = sum(t["pp0_power_w"] for t in trials) / len(trials)
        mean_nonpp0_w = sum(t["nonpp0_power_w"] for t in trials) / len(trials)
        mean_pkg_jh = sum(t["pkg_j_per_hash"] for t in trials) / len(trials)
        mean_pp0_jh = sum(t["pp0_j_per_hash"] for t in trials) / len(trials)
        mean_nonpp0_jh = sum(t["nonpp0_j_per_hash"] for t in trials) / len(trials)
        mean_pkg_comp = sum(t["pkg_compression"] for t in trials) / len(trials)
        mean_pp0_comp = sum(t["pp0_compression"] for t in trials) / len(trials)

        results["kernel_evaluations"].append({
            "kernel_name": name,
            "description": desc,
            "workload_count": cnt,
            "mean_mhs": mean_mhs,
            "mean_pkg_power_w": mean_pkg_w,
            "mean_pp0_power_w": mean_pp0_w,
            "mean_nonpp0_power_w": mean_nonpp0_w,
            "mean_pkg_j_per_hash": mean_pkg_jh,
            "mean_pp0_j_per_hash": mean_pp0_jh,
            "mean_nonpp0_j_per_hash": mean_nonpp0_jh,
            "mean_pkg_compression": mean_pkg_comp,
            "mean_pp0_compression": mean_pp0_comp,
            "trials": trials
        })

    # Find winning kernel
    best_k = min(results["kernel_evaluations"], key=lambda x: x["mean_pkg_j_per_hash"])
    results["winning_kernel"] = {
        "kernel_name": best_k["kernel_name"],
        "mean_pkg_j_per_hash": best_k["mean_pkg_j_per_hash"],
        "mean_pkg_compression": best_k["mean_pkg_compression"],
        "advantage_over_baseline_shani": (results["kernel_evaluations"][2]["mean_pkg_j_per_hash"] - best_k["mean_pkg_j_per_hash"]) / results["kernel_evaluations"][2]["mean_pkg_j_per_hash"] * 100.0
    }
    print("\n" + "=" * 90)
    print(f"WINNING KERNEL: {best_k['kernel_name']} -> {best_k['mean_pkg_j_per_hash']:.6e} J/hash ({best_k['mean_pkg_compression']:.2f}x)")
    print("=" * 90)

    out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "attack_e_kernel_traffic.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"[DONE] Saved Attack E results to {out_file}")
    return results

if __name__ == "__main__":
    run_attack_e()
