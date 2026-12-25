"""Stage 17 HCC: Master Execution Runner.

Integrates and executes the full HCC laboratory suite:
- Experiment A: Linear f(x) = Ax + b over GF(2)
- Experiment B: Moderately nonlinear f(x) = Ax + b + Q(x)
- Experiment C: ARX ((x + a) <<< r) XOR b
- Experiment D: Reduced SHA-256 rounds 1 through 16
- Critical Nonce-Family Transition test across N in [2^10, 2^12, 2^14, 2^16, 2^18, 2^20]
- Boundary & Adversarial Exactness verification against Stage 10 SHA-256d oracle
- Complete device telemetry & Decision Gate classification
"""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from stage17_hcc.hcc import (
    gf2_affine_family, quadratic_family, arx_family, reduced_sha_family,
    exact_scaling, sha256d
)
from stage17_hcc.experiments import (
    FROZEN_STAGE10_BASELINE_OPS,
    run_experiment_a_linear,
    run_experiment_b_nonlinear,
    run_experiment_c_arx,
    run_experiment_d_reduced_sha,
    run_critical_nonce_family_test,
    run_boundary_and_adversarial_exactness
)

OUT = Path(__file__).resolve().parents[1] / 'results' / 'stage17_hcc'
OUT.mkdir(parents=True, exist_ok=True)


def classify_decision_gates(alpha: float, max_rc: float) -> str:
    """Classifies implementation strictly from measured data according to Decision Gates."""
    if alpha < 0.999:
        scaling_class = "SUBLINEAR_COMPUTATIONAL_COMPRESSION"
    else:
        scaling_class = "CONSTANT_FACTOR_OPTIMIZATION_ONLY"

    if max_rc >= 1_000_000_000:
        ratio_class = "PROJECT_MOONSHOT_TARGET_REACHED"
    elif max_rc >= 1_000_000:
        ratio_class = "EXTREME_COMPRESSION"
    elif max_rc >= 100:
        ratio_class = "MAJOR_COMPRESSION"
    elif max_rc >= 10:
        ratio_class = "STRONG_COMPRESSION"
    elif max_rc > 2:
        ratio_class = "MEASURABLE_COMPRESSION"
    else:
        ratio_class = "NO_MEASURABLE_COMPRESSION"

    return f"{scaling_class} | {ratio_class}"


def main():
    print("=" * 70)
    print("STAGE 17 HCC: LABORATORY EXPERIMENTS & NONCE-FAMILY EXECUTION")
    print("=" * 70)

    # 1. Laboratory Experiments A, B, C
    print("\n[1/5] Running Experiment A (Linear GF(2))...")
    exp_a = run_experiment_a_linear()

    print("[2/5] Running Experiment B (Moderately Nonlinear)...")
    exp_b = run_experiment_b_nonlinear()

    print("[3/5] Running Experiment C (ARX)...")
    exp_c = run_experiment_c_arx()

    # 2. Experiment D: Reduced SHA-256 rounds 1..16
    print("[4/5] Running Experiment D (Reduced SHA-256 Rounds 1..16)...")
    exp_d = run_experiment_d_reduced_sha()

    # 3. Critical Nonce-Family Transition Test (N = 2^10 .. 2^20)
    print("[5/5] Running Critical Nonce-Family Transition Test (N = 2^10 .. 2^20)...")
    crit_test = run_critical_nonce_family_test()

    # 4. Boundary and Adversarial Exactness
    print("Running Boundary & Adversarial Exactness Verification...")
    exactness = run_boundary_and_adversarial_exactness()

    # Decision Gates
    measured_alpha = crit_test["alpha_fit"]
    max_rc = max(p["ratio_rc"] for p in crit_test["points"])
    decision_gate_verdict = classify_decision_gates(measured_alpha, max_rc)

    master_results = {
        "stage": 17,
        "title": "Hierarchical / Exact Computational Compression (HCC)",
        "frozen_stage10_baseline_ops_per_candidate": FROZEN_STAGE10_BASELINE_OPS,
        "status": "MEASURED_IMPLEMENTATION",
        "decision_gate_classification": decision_gate_verdict,
        "measured_alpha": measured_alpha,
        "max_measured_rc_at_sha_endpoint": max_rc,
        "energy_measurement": "ENERGY MEASUREMENT = UNAVAILABLE",
        "cpu_instructions_measurement": "CPU INSTRUCTIONS = UNAVAILABLE (REQUIRES PRIVILEGED HARDWARE COUNTERS)",
        "cache_misses_measurement": "CACHE MISSES = UNAVAILABLE (REQUIRES PRIVILEGED HARDWARE COUNTERS)",
        "exactness": exactness,
        "experiment_a_linear": exp_a,
        "experiment_b_nonlinear": exp_b,
        "experiment_c_arx": exp_c,
        "experiment_d_reduced_sha": exp_d,
        "critical_nonce_family_transition": crit_test,
        "stage10_combination": {
            "stage10_single_candidate_ops": FROZEN_STAGE10_BASELINE_OPS,
            "stage10_reported_gain": 1.1106,
            "combined_formula": "must be measured; factors are not multiplied",
            "general_compression_measured_factor": f"{max_rc:.4f}x at SHA endpoint in this implementation"
        }
    }

    out_file = OUT / 'stage17_hcc_results.json'
    out_file.write_text(json.dumps(master_results, indent=2))
    print(f"\nWrote full measured results to: {out_file}")

    print("\n--- CRITICAL NONCE-FAMILY SCALING SUMMARY ---")
    print(f"{'N':>10} | {'Baseline Ops':>14} | {'Compressed Ops':>16} | {'Eliminated':>12} | {'R_C':>8} | {'Wall (s)':>10} | {'Peak RAM':>10}")
    print("-" * 95)
    for p in crit_test["points"]:
        print(f"{p['N']:>10} | {p['c_baseline']:>14} | {p['c_compressed']:>16} | {p['operations_eliminated']:>12} | {p['ratio_rc']:>8.4f} | {p['wall_clock_sec']:>10.4f} | {p['peak_ram_mb']:>8.2f} MB")
    print("-" * 95)
    print(f"Fitted Power-Law Exponent (alpha): {measured_alpha:.6f}")
    print(f"Decision Gate Classification: {decision_gate_verdict}")
    print(f"Exactness: Mismatches={exactness['output_mismatches']}, FP={exactness['false_positives']}, FN={exactness['false_negatives']}")

    return master_results


if __name__ == "__main__":
    main()
