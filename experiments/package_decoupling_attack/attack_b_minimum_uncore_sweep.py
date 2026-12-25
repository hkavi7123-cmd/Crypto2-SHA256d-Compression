"""
ATTACK B: MINIMUM-UNCORE OPERATING POINT SWEEP
Sweeps CPU operating points systematically across:
  25%, 40%, 50%, 60%, 70%, 80%, 90%, 100% PROCTHROTTLEMAX
Measures whether non-core power (P_nonPP0) decreases faster than throughput drops,
or whether minimum PKG J/hash requires maximum throughput.
Output: experiments/package_decoupling_attack/attack_b_minimum_uncore_sweep.json
"""

import os
import sys
import json
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    run_miner_trial,
    set_cpu_throttle_max,
    restore_cpu_throttle_default,
    FROZEN_BASELINE,
    TARGET_100X
)

def run_attack_b():
    print("=" * 90)
    print("STARTING ATTACK B: MINIMUM-UNCORE OPERATING POINT SWEEP")
    print("=" * 90)

    throttle_levels = [25, 40, 50, 60, 70, 80, 90, 100]
    results = {
        "attack": "ATTACK_B_MINIMUM_UNCORE_OPERATING_POINT_SWEEP",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "throttle_levels_tested": throttle_levels,
        "operating_points": []
    }

    try:
        for pct in throttle_levels:
            print(f"\n>>> Setting Processor Throttle Max to {pct}%...")
            set_cpu_throttle_max(pct)

            # Warmup after frequency transition
            run_miner_trial(count=5000000, threads=4, affinity="0F00", priority="critical")

            trials = []
            for t_idx in range(3):
                trial = run_miner_trial(count=20000000, threads=4, affinity="0F00", priority="critical")
                trials.append(trial)
                print(f"  [{pct}% Trial {t_idx+1}] {trial['mhs']:.2f} MH/s | PKG: {trial['pkg_power_w']:.2f}W ({trial['pkg_j_per_hash']:.6e} J/h) | PP0: {trial['pp0_power_w']:.2f}W | Non-PP0: {trial['nonpp0_power_w']:.2f}W")

            mean_mhs = sum(t["mhs"] for t in trials) / len(trials)
            mean_pkg_w = sum(t["pkg_power_w"] for t in trials) / len(trials)
            mean_pp0_w = sum(t["pp0_power_w"] for t in trials) / len(trials)
            mean_nonpp0_w = sum(t["nonpp0_power_w"] for t in trials) / len(trials)
            mean_pkg_jh = sum(t["pkg_j_per_hash"] for t in trials) / len(trials)
            mean_pp0_jh = sum(t["pp0_j_per_hash"] for t in trials) / len(trials)
            mean_nonpp0_jh = sum(t["nonpp0_j_per_hash"] for t in trials) / len(trials)
            mean_pkg_comp = sum(t["pkg_compression"] for t in trials) / len(trials)
            mean_pp0_comp = sum(t["pp0_compression"] for t in trials) / len(trials)

            results["operating_points"].append({
                "throttle_pct": pct,
                "mean_mhs": mean_mhs,
                "mean_pkg_power_w": mean_pkg_w,
                "mean_pp0_power_w": mean_pp0_w,
                "mean_nonpp0_power_w": mean_nonpp0_w,
                "mean_pkg_j_per_hash": mean_pkg_jh,
                "mean_pp0_j_per_hash": mean_pp0_jh,
                "mean_nonpp0_j_per_hash": mean_nonpp0_jh,
                "mean_pkg_compression": mean_pkg_comp,
                "mean_pp0_compression": mean_pp0_comp,
                "hashes_per_nonpp0_watt": (mean_mhs * 1e6) / mean_nonpp0_w if mean_nonpp0_w > 0 else 0,
                "trials": trials
            })

        # Identify optimum
        best_point = min(results["operating_points"], key=lambda x: x["mean_pkg_j_per_hash"])
        results["optimal_operating_point"] = {
            "throttle_pct": best_point["throttle_pct"],
            "mhs": best_point["mean_mhs"],
            "pkg_j_per_hash": best_point["mean_pkg_j_per_hash"],
            "pkg_compression": best_point["mean_pkg_compression"],
            "nonpp0_power_w": best_point["mean_nonpp0_power_w"],
            "is_maximum_throughput": (best_point["throttle_pct"] == 100)
        }
        print("\n" + "=" * 90)
        print(f"OPTIMAL POINT: {best_point['throttle_pct']}% Throttle -> {best_point['mean_pkg_j_per_hash']:.6e} J/hash ({best_point['mean_pkg_compression']:.2f}x)")
        print("=" * 90)

    finally:
        print("\nRestoring processor throttle to 100% default...")
        restore_cpu_throttle_default()

    out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "attack_b_minimum_uncore_sweep.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"[DONE] Saved Attack B results to {out_file}")
    return results

if __name__ == "__main__":
    run_attack_b()
