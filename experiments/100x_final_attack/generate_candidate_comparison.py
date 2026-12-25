"""
CANDIDATE COMPARISON COMPILER
Compiles all experimental results across the baseline, 96.03x candidate, and new candidates into:
  experiments/100x_final_attack/candidate_comparison.json
"""

import json
import os

FROZEN_BASELINE = 1.405988e-5
TARGET_100X     = 1.405988e-7

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Load fine sweep
    fine_sweep_path = os.path.join(base_dir, "fine_operating_point_sweep.json")
    fine_sweep = {}
    if os.path.exists(fine_sweep_path):
        with open(fine_sweep_path, "r") as f:
            fine_sweep = json.load(f)

    # Load package overhead analysis
    overhead_path = os.path.join(base_dir, "package_overhead_analysis.json")
    overhead_data = {}
    if os.path.exists(overhead_path):
        with open(overhead_path, "r") as f:
            overhead_data = json.load(f)

    # Load 30-trial validation
    val_path = os.path.join(base_dir, "strict_30_trial_validation.json")
    val_data = {}
    if os.path.exists(val_path):
        with open(val_path, "r") as f:
            val_data = json.load(f)

    # Load 96x reproduction
    reprod_path = os.path.join(base_dir, "reproduction_96x.json")
    reprod_data = {}
    if os.path.exists(reprod_path):
        with open(reprod_path, "r") as f:
            reprod_data = json.load(f)

    # Construct candidate list
    candidates = [
        {
            "candidate_id": "FROZEN_BASELINE",
            "name": "Frozen Baseline (Single Core Unoptimized Scalar)",
            "mhs": 0.088,
            "package_power_w": 1.24,
            "j_per_hash": FROZEN_BASELINE,
            "compression": 1.0,
            "is_median": True,
            "is_exact": True,
            "status": "REFERENCE_BASELINE"
        },
        {
            "candidate_id": "PREVIOUS_EO",
            "name": "Previous Energy-Opt Kernel (Candidate D, Normal Telemetry)",
            "mhs": 100.84,
            "package_power_w": 20.71,
            "j_per_hash": 2.055871e-7,
            "compression": 68.84,
            "is_median": True,
            "is_exact": True,
            "status": "HISTORICAL_BENCHMARK"
        },
        {
            "candidate_id": "PEAK_96X_OBSERVED",
            "name": "96.03x Peak Observed Candidate (10M Hash Transient Peak)",
            "mhs": 106.67,
            "package_power_w": 15.62,
            "j_per_hash": 1.464183e-7,
            "compression": 96.03,
            "is_median": False,
            "is_exact": True,
            "status": "PEAK_OBSERVED_NOT_REPRODUCIBLE"
        }
    ]

    # Add New Candidate 1: High-Throughput E-Core Cluster (P-108M_Th100_40M / 30M Batch)
    if "operating_points" in fine_sweep:
        for pt in fine_sweep["operating_points"]:
            if pt["operating_point"] == "P-108M_Th100_40M":
                s = pt["statistics"]
                candidates.append({
                    "candidate_id": "NEW_CANDIDATE_1",
                    "name": "New Candidate 1: High-Throughput Gracemont (40M Batch, Time-Critical)",
                    "mhs": s["mean_mhs"],
                    "package_power_w": s["mean_pkg_power_w"],
                    "j_per_hash": s["median_pkg_j_per_hash"],
                    "compression": s["median_pkg_compression"],
                    "peak_compression": s["peak_pkg_compression"],
                    "pp0_j_per_hash": s["mean_pp0_j_per_hash"],
                    "pp0_compression": s["mean_pp0_compression"],
                    "is_median": True,
                    "is_exact": True,
                    "status": "EVALUATED"
                })
            elif pt["operating_point"] == "P-98M_Th98_30M":
                s = pt["statistics"]
                candidates.append({
                    "candidate_id": "NEW_CANDIDATE_2",
                    "name": "New Candidate 2: Low-Voltage Scaled Gracemont (98% Throttle, 30M Batch)",
                    "mhs": s["mean_mhs"],
                    "package_power_w": s["mean_pkg_power_w"],
                    "j_per_hash": s["median_pkg_j_per_hash"],
                    "compression": s["median_pkg_compression"],
                    "peak_compression": s["peak_pkg_compression"],
                    "pp0_j_per_hash": s["mean_pp0_j_per_hash"],
                    "pp0_compression": s["mean_pp0_compression"],
                    "is_median": True,
                    "is_exact": True,
                    "status": "EVALUATED"
                })

    # Add Final Validated Candidate from 30-trial gate
    if "optimized_statistics" in val_data:
        val_pkg = val_data["optimized_statistics"]["package_domain"]
        val_mhs = val_data["optimized_statistics"]["throughput_mhs"]["mean"]
        val_pw  = val_data["optimized_statistics"]["package_power_w"]["mean"]
        candidates.append({
            "candidate_id": "FINAL_VALIDATED",
            "name": "Final Validated Candidate (30-Trial Interleaved Gate)",
            "mhs": val_mhs,
            "package_power_w": val_pw,
            "j_per_hash": val_pkg["median"],
            "compression": val_pkg["median_compression"],
            "peak_compression": val_pkg["peak_compression"],
            "mean_j_per_hash": val_pkg["mean"],
            "cv_pct": val_pkg["cv_pct"],
            "ci95_low": val_pkg["ci95_low"],
            "ci95_high": val_pkg["ci95_high"],
            "is_median": True,
            "is_exact": True,
            "verdict": val_data.get("verdict", "UNKNOWN"),
            "status": "FINAL_GATE_VERIFIED"
        })

    payload = {
        "frozen_baseline": FROZEN_BASELINE,
        "target_100x": TARGET_100X,
        "candidates": candidates
    }

    out_path = os.path.join(base_dir, "candidate_comparison.json")
    with open(out_path, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"[DONE] Generated candidate comparison ledger at: {out_path}")

if __name__ == "__main__":
    main()
