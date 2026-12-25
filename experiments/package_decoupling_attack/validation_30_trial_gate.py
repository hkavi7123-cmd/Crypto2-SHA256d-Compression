"""
VALIDATION 30-TRIAL GATE (SECTIONS 13, 21, 23)
Executes a rigorous 30-trial interleaved physical validation gate:
  30 CONTROL vs 30 OPTIMIZED (60 interleaved runs total)
  Batch Size: N = 40,000,000 hashes per trial
  Control: Default OS Scheduler (Affinity 0x0FFF, Priority Normal, Kernel shani_2way)
  Optimized: Gracemont E-Cluster Pinned (Affinity 0x0F00, Priority Time-Critical, Kernel energy_opt)
Calculates:
  Mean, Median, Standard Deviation, Coefficient of Variation (CV%), 95% Confidence Interval, Min, Max
  Counts exact number of trials crossing strict 100x threshold (<= 1.405988e-7 J/hash).
Output: experiments/package_decoupling_attack/validation_30_trial_gate.json
"""

import os
import sys
import json
import time
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import run_miner_trial, FROZEN_BASELINE, TARGET_100X
from process_isolator import IsolatedExecution

def compute_statistics(values):
    n = len(values)
    if n == 0:
        return {}
    mean = sum(values) / n
    sorted_v = sorted(values)
    median = (sorted_v[n // 2] if n % 2 == 1 else 0.5 * (sorted_v[n // 2 - 1] + sorted_v[n // 2]))
    variance = sum((x - mean) ** 2 for x in values) / (n - 1) if n > 1 else 0.0
    sd = math.sqrt(variance)
    cv = (sd / mean * 100.0) if mean > 0 else 0.0
    # 95% confidence interval using Student's t for df=29 (t = 2.045)
    t_crit = 2.045 if n >= 30 else 2.228
    margin = t_crit * (sd / math.sqrt(n))
    return {
        "count": n,
        "mean": mean,
        "median": median,
        "sd": sd,
        "cv_pct": cv,
        "ci95_lower": mean - margin,
        "ci95_upper": mean + margin,
        "min": sorted_v[0],
        "max": sorted_v[-1]
    }

def run_30_trial_validation():
    print("=" * 95)
    print("STARTING STRICT 30-TRIAL INTERLEAVED VALIDATION GATE (60 PHYSICAL TRIALS)")
    print("=" * 95)

    num_trials = 30
    batch_count = 40000000  # 40M hashes per trial

    control_trials = []
    optimized_trials = []

    with IsolatedExecution():
        for i in range(num_trials):
            print(f"\n--- PAIR {i+1} / {num_trials} ---")

            # 1. Control Trial
            print(f"  [Pair {i+1} A: Control] Running...")
            time.sleep(0.5)
            c = run_miner_trial(
                count=batch_count,
                threads=4,
                affinity="0FFF",
                priority="normal",
                kernel_name="shani_2way"
            )
            control_trials.append(c)
            print(f"    Control:   {c['mhs']:.2f} MH/s | PKG: {c['pkg_power_w']:.2f}W | J/h: {c['pkg_j_per_hash']:.6e} ({c['pkg_compression']:.2f}x) | PP0 J/h: {c['pp0_j_per_hash']:.6e}")

            # 2. Optimized Trial
            print(f"  [Pair {i+1} B: Optimized] Running...")
            time.sleep(0.5)
            opt = run_miner_trial(
                count=batch_count,
                threads=4,
                affinity="0F00",
                priority="critical",
                kernel_name="energy_opt"
            )
            optimized_trials.append(opt)
            print(f"    Optimized: {opt['mhs']:.2f} MH/s | PKG: {opt['pkg_power_w']:.2f}W | J/h: {opt['pkg_j_per_hash']:.6e} ({opt['pkg_compression']:.2f}x) | PP0 J/h: {opt['pp0_j_per_hash']:.6e} ({opt['pp0_compression']:.2f}x) | Non-PP0: {opt['nonpp0_power_w']:.2f}W")

    # Statistical Aggregation
    ctrl_pkg_jh = [t["pkg_j_per_hash"] for t in control_trials]
    ctrl_pp0_jh = [t["pp0_j_per_hash"] for t in control_trials]
    ctrl_mhs    = [t["mhs"] for t in control_trials]

    opt_pkg_jh  = [t["pkg_j_per_hash"] for t in optimized_trials]
    opt_pp0_jh  = [t["pp0_j_per_hash"] for t in optimized_trials]
    opt_non_jh  = [t["nonpp0_j_per_hash"] for t in optimized_trials]
    opt_pkg_w   = [t["pkg_power_w"] for t in optimized_trials]
    opt_pp0_w   = [t["pp0_power_w"] for t in optimized_trials]
    opt_non_w   = [t["nonpp0_power_w"] for t in optimized_trials]
    opt_mhs     = [t["mhs"] for t in optimized_trials]

    stats_control = {
        "pkg_j_per_hash": compute_statistics(ctrl_pkg_jh),
        "pp0_j_per_hash": compute_statistics(ctrl_pp0_jh),
        "throughput_mhs": compute_statistics(ctrl_mhs)
    }

    stats_optimized = {
        "pkg_j_per_hash": compute_statistics(opt_pkg_jh),
        "pp0_j_per_hash": compute_statistics(opt_pp0_jh),
        "nonpp0_j_per_hash": compute_statistics(opt_non_jh),
        "pkg_power_w": compute_statistics(opt_pkg_w),
        "pp0_power_w": compute_statistics(opt_pp0_w),
        "nonpp0_power_w": compute_statistics(opt_non_w),
        "throughput_mhs": compute_statistics(opt_mhs),
        "trials_meeting_100x_target": sum(1 for x in opt_pkg_jh if x <= TARGET_100X)
    }

    # Compression stats
    stats_optimized["pkg_compression"] = {
        "median": FROZEN_BASELINE / stats_optimized["pkg_j_per_hash"]["median"],
        "mean": FROZEN_BASELINE / stats_optimized["pkg_j_per_hash"]["mean"],
        "best": FROZEN_BASELINE / stats_optimized["pkg_j_per_hash"]["min"],
        "worst": FROZEN_BASELINE / stats_optimized["pkg_j_per_hash"]["max"]
    }
    stats_optimized["pp0_compression"] = {
        "median": FROZEN_BASELINE / stats_optimized["pp0_j_per_hash"]["median"],
        "best": FROZEN_BASELINE / stats_optimized["pp0_j_per_hash"]["min"]
    }

    # Final Claim Rule (Section 23)
    if stats_optimized["pkg_j_per_hash"]["median"] <= TARGET_100X and stats_optimized["trials_meeting_100x_target"] >= 30:
        claim_outcome = "OUTCOME_A_100X_REPRODUCIBLY_ACHIEVED"
    elif stats_optimized["pkg_j_per_hash"]["min"] <= TARGET_100X:
        claim_outcome = "OUTCOME_B_100X_OBSERVED_BUT_NOT_REPRODUCIBLE"
    else:
        claim_outcome = "OUTCOME_C_100X_NOT_ACHIEVED"

    results = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "validation_protocol": "30 CONTROL vs 30 OPTIMIZED INTERLEAVED",
        "batch_count_per_trial": batch_count,
        "frozen_baseline_j_per_hash": FROZEN_BASELINE,
        "strict_100x_threshold_j_per_hash": TARGET_100X,
        "claim_outcome": claim_outcome,
        "control_statistics": stats_control,
        "optimized_statistics": stats_optimized,
        "raw_control_trials": control_trials,
        "raw_optimized_trials": optimized_trials
    }

    print("\n" + "=" * 95)
    print("FINAL 30-TRIAL INTERLEAVED VALIDATION SUMMARY")
    print("=" * 95)
    print(f"Outcome Verdict:               {claim_outcome}")
    print(f"Trials Crossing 100x:          {stats_optimized['trials_meeting_100x_target']} / 30")
    print(f"Optimized Median PKG J/hash:   {stats_optimized['pkg_j_per_hash']['median']:.6e} ({stats_optimized['pkg_compression']['median']:.2f}x)")
    print(f"Optimized Mean PKG J/hash:     {stats_optimized['pkg_j_per_hash']['mean']:.6e} +/- {stats_optimized['pkg_j_per_hash']['sd']:.6e} (CV: {stats_optimized['pkg_j_per_hash']['cv_pct']:.2f}%)")
    print(f"Optimized 95% CI:              [{stats_optimized['pkg_j_per_hash']['ci95_lower']:.6e}, {stats_optimized['pkg_j_per_hash']['ci95_upper']:.6e}]")
    print(f"Optimized Best PKG J/hash:     {stats_optimized['pkg_j_per_hash']['min']:.6e} ({stats_optimized['pkg_compression']['best']:.2f}x)")
    print(f"Optimized Worst PKG J/hash:    {stats_optimized['pkg_j_per_hash']['max']:.6e} ({stats_optimized['pkg_compression']['worst']:.2f}x)")
    print(f"Optimized Median PP0 J/hash:   {stats_optimized['pp0_j_per_hash']['median']:.6e} ({stats_optimized['pp0_compression']['median']:.2f}x)")
    print(f"Optimized Median Non-PP0 Power: {stats_optimized['nonpp0_power_w']['median']:.2f} W")
    print(f"Control Median PKG J/hash:     {stats_control['pkg_j_per_hash']['median']:.6e}")
    print("=" * 95)

    out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "validation_30_trial_gate.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"[DONE] Saved Validation Gate results to {out_file}")
    return results

if __name__ == "__main__":
    run_30_trial_validation()
