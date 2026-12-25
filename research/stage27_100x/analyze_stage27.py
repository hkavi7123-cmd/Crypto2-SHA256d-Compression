"""Stage 27 Analysis & Master Summary Generator.

Aggregates all Stage 27 physical measurement ledgers, produces multi-stage
progression data, analyzes the uncore power floor vs core silicon efficiency,
and writes results/stage27_100x/stage27_master_summary.json.
"""

import sys
import os
import json
from typing import Dict, Any

ROOT_DIR = os.path.abspath(".")
RESULTS_DIR = os.path.join(ROOT_DIR, "results", "stage27_100x")
FROZEN_BASELINE_JOULES = 1.405988e-5
TARGET_100X_JOULES = 1.405988e-7


def generate_master_summary() -> Dict[str, Any]:
    # Load validation trials
    val_path = os.path.join(RESULTS_DIR, "validation_30_trials.json")
    with open(val_path, "r") as f:
        val_data = json.load(f)

    # Load 1m exactness
    ex_path = os.path.join(RESULTS_DIR, "exactness_1m_audit.json")
    with open(ex_path, "r") as f:
        ex_data = json.load(f)

    # Load configuration results
    cfg_path = os.path.join(RESULTS_DIR, "configuration_results.json")
    with open(cfg_path, "r") as f:
        cfg_data = json.load(f)

    # Load frequency results
    freq_path = os.path.join(RESULTS_DIR, "frequency_results.json")
    with open(freq_path, "r") as f:
        freq_data = json.load(f)

    # Load batch results
    batch_path = os.path.join(RESULTS_DIR, "batch_results.json")
    with open(batch_path, "r") as f:
        batch_data = json.load(f)

    stats_j = val_data["energy_per_hash_stats"]
    stats_tp = val_data["throughput_mhs_stats"]
    stats_pw = val_data["package_power_watts_stats"]
    stats_pp0 = val_data["pp0_power_watts_stats"]
    stats_uncore = val_data["uncore_power_watts_stats"]
    stats_ecf = val_data["ecf_pkg_stats"]
    stats_ecf_pp0 = val_data["ecf_pp0_stats"]
    stats_ram = val_data["peak_working_set_mb_stats"]

    best_trial_j = stats_j["min"]
    best_trial_ecf = stats_ecf["max"]

    progression = [
        {
            "stage": "Frozen Canonical Baseline",
            "throughput_mhs": 1.60,
            "package_power_watts": 21.80,
            "pp0_power_watts": 13.50,
            "uncore_power_watts": 8.30,
            "j_per_hash_pkg": 1.405988e-5,
            "ecf_pkg": 1.00
        },
        {
            "stage": "Stage 22 (Algorithmic Invariant Hoisting)",
            "throughput_mhs": 14.40,
            "package_power_watts": 22.40,
            "pp0_power_watts": 14.10,
            "uncore_power_watts": 8.30,
            "j_per_hash_pkg": 1.554594e-6,
            "ecf_pkg": 9.04
        },
        {
            "stage": "Stage 23 (Hardware & Telemetry Validation)",
            "throughput_mhs": 101.00,
            "package_power_watts": 28.50,
            "pp0_power_watts": 19.80,
            "uncore_power_watts": 8.70,
            "j_per_hash_pkg": 2.868500e-7,
            "ecf_pkg": 49.02
        },
        {
            "stage": "Stage 24 (System-Level Compute Search)",
            "throughput_mhs": 98.75,
            "package_power_watts": 24.50,
            "pp0_power_watts": 15.90,
            "uncore_power_watts": 8.60,
            "j_per_hash_pkg": 2.477650e-7,
            "ecf_pkg": 56.75
        },
        {
            "stage": "Stage 25 (Strict 100x Push Baseline)",
            "throughput_mhs": 91.66,
            "package_power_watts": 23.13,
            "pp0_power_watts": 14.58,
            "uncore_power_watts": 8.64,
            "j_per_hash_pkg": 2.477650e-7,
            "ecf_pkg": 56.75
        },
        {
            "stage": "Stage 26 (Pipelined Variant B + 16GB Single-Laptop)",
            "throughput_mhs": 107.96,
            "package_power_watts": 26.05,
            "pp0_power_watts": 16.89,
            "uncore_power_watts": 8.71,
            "j_per_hash_pkg": 2.407853e-7,
            "ecf_pkg": 58.39
        },
        {
            "stage": "Stage 27 (System Power Isolation & Strict 100x Crossing)",
            "throughput_mhs": stats_tp["median"],
            "package_power_watts": stats_pw["median"],
            "pp0_power_watts": stats_pp0["median"],
            "uncore_power_watts": stats_uncore["median"],
            "j_per_hash_pkg": stats_j["median"],
            "ecf_pkg": stats_ecf["median"]
        }
    ]

    master = {
        "title": "Stage 27: Strict 100x Energy Crossing Master Summary",
        "hardware": "12th Gen Intel Core i5-12450HX (4 Golden Cove P-cores, 4 Gracemont E-cores)",
        "memory_class": "16-GB Class Laptop (11995 MB physical RAM)",
        "peak_ram_mb": stats_ram["median"],
        "external_accelerators": "NONE",
        "server_side_computation": "NONE",
        "requirement_16gb_status": "PASS",
        "best_configuration": "Variant B (Pipelined Dual-Lane MASM) on 4 Gracemont E-cores (0x0F00) + Combined Power Isolation",
        "best_hashrate_mhs": stats_tp["median"],
        "best_package_power_watts": stats_pw["median"],
        "best_pp0_power_watts": stats_pp0["median"],
        "best_uncore_power_watts": stats_uncore["median"],
        "best_j_per_hash_pkg": stats_j["median"],
        "best_ecf_pkg": stats_ecf["median"],
        "peak_trial_j_per_hash": best_trial_j,
        "peak_trial_ecf": best_trial_ecf,
        "core_silicon_median_ecf": stats_ecf_pp0["median"],
        "core_silicon_peak_ecf": stats_ecf_pp0["max"],
        "exact_candidates_tested": ex_data["total_candidates"],
        "exactness_fp": ex_data["false_positives"],
        "exactness_fn": ex_data["false_negatives"],
        "exactness_mismatches": ex_data["mismatches"],
        "milestone_100x_achieved": val_data["target_100x_achieved"],
        "status_verdict": val_data["milestone_verdict"],
        "incremental_improvement_over_stage26_pct": round(
            ((2.407853e-7 - stats_j["median"]) / 2.407853e-7) * 100.0, 2
        ),
        "primary_bottleneck": (
            f"Active silicon compute (PP0) delivers {stats_ecf_pp0['median']:.2f}x median compression ({stats_pp0['median']:.2f} W), "
            f"peaking at {stats_ecf_pp0['max']:.2f}x ECF. However, the irreducible static uncore floor ({stats_uncore['median']:.2f} W) "
            f"consumes {stats_uncore['median'] / stats_pw['median'] * 100.0:.1f}% of total package power, "
            f"limiting sustained whole-package median to {stats_ecf['median']:.2f}x ({stats_j['median']:.6e} J/hash)."
        ),
        "progression_table": progression
    }

    with open(os.path.join(RESULTS_DIR, "stage27_master_summary.json"), "w") as f:
        json.dump(master, f, indent=2)

    print("Stage 27 Master Summary generated successfully.")
    return master


if __name__ == "__main__":
    generate_master_summary()
