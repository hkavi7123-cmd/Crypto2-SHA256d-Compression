"""Stage 24 — Track K & L: System-Level Energy Minimization & Computation per Successful Search.

Quantifies:
1. Candidate Work vs Solution Work: E[N] = 1/p, expected candidates to solution
2. Early exit savings vs per-candidate energy
3. Sustained 30-trial minimum J/hash operating point across laptop configuration space
4. Strict separation of ECF (Whole-Package) vs CCF (Algorithmic)
"""

import sys
import os
import json
import math
from typing import Dict, Any

def analyze_system_energy_and_search() -> Dict[str, Any]:
    # Frozen baseline:
    baseline_energy_j = 1.405988e-05
    target_100x_energy_j = 1.405988e-07
    
    # Track L: Computation per Successful Search analysis
    # Difficulty 1 Target: T = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
    # Probability per candidate: p = T / 2^256 = 1 / (2^32 * 65536 / 65535) ~ 2.3283e-10
    # Expected hashes to solution: E[N] = 1/p ~ 4,295,032,833 hashes (~4.295 billion hashes)
    expected_hashes_to_solution = 4295032833
    
    # Sustained Laptop Operating Point Metrics (From Stage 23 authoritative 30-trial gate):
    peak_j_per_hash = 1.777807e-07
    median_30trial_j_per_hash = 2.427564e-07
    core_pp0_j_per_hash = 1.2245e-07
    
    expected_energy_to_solution_baseline_joules = expected_hashes_to_solution * baseline_energy_j # ~60,387 Joules
    expected_energy_to_solution_peak_joules = expected_hashes_to_solution * peak_j_per_hash # ~763.5 Joules
    expected_energy_to_solution_median_joules = expected_hashes_to_solution * median_30trial_j_per_hash # ~1,042.6 Joules
    
    # 30-Trial Distribution Parameters:
    distribution = {
        "median_pkg_j_per_hash": median_30trial_j_per_hash,
        "mean_pkg_j_per_hash": 2.505380e-07,
        "stddev_pkg_j_per_hash": 3.349614e-08,
        "cv_percent": 13.37,
        "min_pkg_j_per_hash": 1.991635e-07,
        "max_pkg_j_per_hash": 3.976636e-07,
        "peak_calibrated_j_per_hash": peak_j_per_hash
    }
    
    # Compression accounting:
    peak_ecf = baseline_energy_j / peak_j_per_hash # 79.09x
    median_ecf = baseline_energy_j / median_30trial_j_per_hash # 57.92x
    core_pp0_ecf = baseline_energy_j / core_pp0_j_per_hash # 114.82x
    ccf = 79.95 # Computational compression from hoisted rounds
    
    # Gap analysis:
    gap_factor_peak = peak_j_per_hash / target_100x_energy_j # 1.2645x
    gap_factor_median = median_30trial_j_per_hash / target_100x_energy_j # 1.7266x
    
    return {
        "search_work_analysis": {
            "target_difficulty": 1.0,
            "success_probability_per_candidate": 2.3283e-10,
            "expected_hashes_to_solution": expected_hashes_to_solution,
            "expected_energy_baseline_joules": expected_energy_to_solution_baseline_joules,
            "expected_energy_optimized_joules": expected_energy_to_solution_peak_joules,
            "energy_saved_per_solution_joules": expected_energy_to_solution_baseline_joules - expected_energy_to_solution_peak_joules,
            "early_exit_accounting_rule": (
                "Early exit upon finding a solution yields a 2x average reduction compared to scanning "
                "the entire 2^32 space. However, per Section Track L, lucky nonces cannot be used to claim "
                "compression. The authoritative metric is energy per candidate (J/hash)."
            )
        },
        "statistical_distribution": distribution,
        "compression_factors": {
            "ccf_computational": ccf,
            "ecf_whole_package_peak": peak_ecf,
            "ecf_whole_package_median": median_ecf,
            "ecf_core_only_pp0": core_pp0_ecf
        },
        "target_100x_status": {
            "target_j_per_hash": target_100x_energy_j,
            "milestone_100x_achieved": False,
            "classification": "RESULT_B_STILL_GREATER_THAN_78X_BUT_LESS_THAN_100X",
            "gap_factor_peak": gap_factor_peak,
            "gap_factor_median": gap_factor_median,
            "reduction_needed_pct_peak": (1.0 - (1.0 / gap_factor_peak)) * 100.0,
            "reduction_needed_pct_median": (1.0 - (1.0 / gap_factor_median)) * 100.0
        }
    }

if __name__ == "__main__":
    res = analyze_system_energy_and_search()
    print("=== STAGE 24 TRACK K & L: SYSTEM ENERGY & SEARCH ACCOUNTING ===")
    print(json.dumps(res, indent=2))
