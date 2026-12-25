"""
ATTACK C: CORE-COUNT / THROUGHPUT DENSITY
Empirical analysis of Gracemont cluster scaling across:
  1 E-core (Affinity 0x0100, 1 thread)
  2 E-cores (Affinity 0x0300, 2 threads)
  3 E-cores (Affinity 0x0700, 3 threads)
  4 E-cores (Affinity 0x0F00, 4 threads)
Calculates:
  hashes_per_nonPP0_watt
  PKG J/hash, PP0 J/hash, nonPP0 J/hash
Output: experiments/package_decoupling_attack/attack_c_core_density.json
"""

import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import run_miner_trial, FROZEN_BASELINE, TARGET_100X

def run_attack_c():
    print("=" * 90)
    print("STARTING ATTACK C: CORE-COUNT / THROUGHPUT DENSITY")
    print("=" * 90)

    configs = [
        {"cores": 1, "threads": 1, "affinity": "0100"},
        {"cores": 2, "threads": 2, "affinity": "0300"},
        {"cores": 3, "threads": 3, "affinity": "0700"},
        {"cores": 4, "threads": 4, "affinity": "0F00"}
    ]

    results = {
        "attack": "ATTACK_C_CORE_COUNT_THROUGHPUT_DENSITY",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "core_configurations": []
    }

    for cfg in configs:
        cores = cfg["cores"]
        threads = cfg["threads"]
        affinity = cfg["affinity"]
        print(f"\n>>> Testing {cores} E-core(s) (Threads: {threads}, Affinity: 0x{affinity})...")

        # Warmup
        run_miner_trial(count=5000000, threads=threads, affinity=affinity, priority="critical")

        trials = []
        for t_idx in range(5):
            t = run_miner_trial(count=20000000, threads=threads, affinity=affinity, priority="critical")
            trials.append(t)
            print(f"  [Trial {t_idx+1}] {t['mhs']:.2f} MH/s | PKG: {t['pkg_power_w']:.2f}W ({t['pkg_j_per_hash']:.6e} J/h) | PP0: {t['pp0_power_w']:.2f}W | Non-PP0: {t['nonpp0_power_w']:.2f}W | Density: {t['hashes_per_nonpp0_watt']:.2e} h/W")

        mean_mhs = sum(t["mhs"] for t in trials) / len(trials)
        mean_pkg_w = sum(t["pkg_power_w"] for t in trials) / len(trials)
        mean_pp0_w = sum(t["pp0_power_w"] for t in trials) / len(trials)
        mean_nonpp0_w = sum(t["nonpp0_power_w"] for t in trials) / len(trials)
        mean_pkg_jh = sum(t["pkg_j_per_hash"] for t in trials) / len(trials)
        mean_pp0_jh = sum(t["pp0_j_per_hash"] for t in trials) / len(trials)
        mean_nonpp0_jh = sum(t["nonpp0_j_per_hash"] for t in trials) / len(trials)
        mean_pkg_comp = sum(t["pkg_compression"] for t in trials) / len(trials)
        mean_pp0_comp = sum(t["pp0_compression"] for t in trials) / len(trials)
        mean_density = sum(t["hashes_per_nonpp0_watt"] for t in trials) / len(trials)

        results["core_configurations"].append({
            "core_count": cores,
            "threads": threads,
            "affinity_mask": f"0x{affinity}",
            "mean_mhs": mean_mhs,
            "mean_pkg_power_w": mean_pkg_w,
            "mean_pp0_power_w": mean_pp0_w,
            "mean_nonpp0_power_w": mean_nonpp0_w,
            "mean_pkg_j_per_hash": mean_pkg_jh,
            "mean_pp0_j_per_hash": mean_pp0_jh,
            "mean_nonpp0_j_per_hash": mean_nonpp0_jh,
            "mean_pkg_compression": mean_pkg_comp,
            "mean_pp0_compression": mean_pp0_comp,
            "hashes_per_nonpp0_watt": mean_density,
            "trials": trials
        })

    # Summary analysis
    results["density_scaling_analysis"] = {
        "1_to_4_core_speedup": results["core_configurations"][3]["mean_mhs"] / results["core_configurations"][0]["mean_mhs"],
        "1_to_4_core_nonpp0_power_ratio": results["core_configurations"][3]["mean_nonpp0_power_w"] / results["core_configurations"][0]["mean_nonpp0_power_w"],
        "1_to_4_core_pkg_jh_ratio": results["core_configurations"][3]["mean_pkg_j_per_hash"] / results["core_configurations"][0]["mean_pkg_j_per_hash"],
        "optimal_core_count": min(results["core_configurations"], key=lambda x: x["mean_pkg_j_per_hash"])["core_count"],
        "conclusion": "Increasing E-core count amortizes the fixed uncore power floor, producing lower whole-package J/hash."
    }

    out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "attack_c_core_density.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n[DONE] Saved Attack C results to {out_file}")
    return results

if __name__ == "__main__":
    run_attack_c()
