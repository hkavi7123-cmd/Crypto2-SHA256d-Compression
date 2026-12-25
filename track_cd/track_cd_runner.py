"""Track C + Track D Cross-Overlap Audit and Combined Accounting.

Loads Track C and Track D manifests and final accounts, computes intersections
with Stage 10, Stage 13, Stage 14, Track B, and between C and D.
Enforces the authoritative global accounting formula:
    C_final = 3346 - |(S_C U S_D) \\ (S_10 U S_13 U S_14 U S_B)|
"""

import sys
import os
import json
from typing import Dict, Any, Set, List

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from combined_audit.global_operation_ledger import (
    GlobalOperationLedger, StageStatus
)
from combined_audit.execute_no_overlap_audit import (
    build_stage10_provenance_operations,
    build_stage13_claimed_operations,
    build_stage14_claimed_operations
)


def run_track_cd_audit() -> Dict[str, Any]:
    print("=" * 70)
    print("PHASE 10: RUNNING TRACK C + TRACK D CROSS-OVERLAP AUDIT")
    print("=" * 70)

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    track_c_dir = os.path.join(repo_root, "track_c")
    track_d_dir = os.path.join(repo_root, "track_d")
    track_cd_dir = os.path.join(repo_root, "track_cd")
    os.makedirs(track_cd_dir, exist_ok=True)

    # 1. Initialize and load global ledger
    ledger = GlobalOperationLedger()
    p_ops = build_stage10_provenance_operations()
    ledger.register_provenance_operations(p_ops)
    ledger.claim_operations("Stage10", [x["operation_id"] for x in p_ops], stage_status=StageStatus.BASELINE_INTEGRATED)
    ledger.claim_operations("Stage13", build_stage13_claimed_operations(ledger.baseline_ops), stage_status=StageStatus.ACTIVE_FOR_REDUCTION)
    ledger.claim_operations("Stage14", build_stage14_claimed_operations(p_ops, ledger.baseline_ops), stage_status=StageStatus.ACTIVE_FOR_REDUCTION)

    # Historical sets
    s10_ops: Set[str] = set(ledger.provenance_ops.keys())
    s13_ops: Set[str] = set(ledger.stage_claims["Stage13"].unique_new_operations)
    s14_ops: Set[str] = set(ledger.stage_claims["Stage14"].unique_new_operations)
    # Track B claimed 0 ops
    sb_ops: Set[str] = set()

    # Load Track C artifacts
    with open(os.path.join(track_c_dir, "track_c_operation_manifest.json"), "r") as f:
        c_manifest = json.load(f)
    with open(os.path.join(track_c_dir, "track_c_final_accounting.json"), "r") as f:
        c_accounting = json.load(f)
    with open(os.path.join(track_c_dir, "track_c_results.json"), "r") as f:
        c_results = json.load(f)

    # Load Track D artifacts
    with open(os.path.join(track_d_dir, "track_d_operation_manifest.json"), "r") as f:
        d_manifest = json.load(f)
    with open(os.path.join(track_d_dir, "track_d_final_accounting.json"), "r") as f:
        d_accounting = json.load(f)
    with open(os.path.join(track_d_dir, "track_d_results.json"), "r") as f:
        d_results = json.load(f)

    sc_ops: Set[str] = set(c_manifest.get("claimed_operations", []))
    sd_ops: Set[str] = set(d_manifest.get("claimed_operations", []))

    # Compute pairwise intersections
    sc_cap_sd = sc_ops & sd_ops
    sc_cap_s10 = sc_ops & s10_ops
    sc_cap_s13 = sc_ops & s13_ops
    sc_cap_s14 = sc_ops & s14_ops
    sc_cap_sb = sc_ops & sb_ops

    sd_cap_s10 = sd_ops & s10_ops
    sd_cap_s13 = sd_ops & s13_ops
    sd_cap_s14 = sd_ops & s14_ops
    sd_cap_sb = sd_ops & sb_ops

    # Triple intersections
    sc_sd_s10 = sc_ops & sd_ops & s10_ops
    sc_sd_s13 = sc_ops & sd_ops & s13_ops
    sc_sd_s14 = sc_ops & sd_ops & s14_ops
    sc_sd_sb = sc_ops & sd_ops & sb_ops

    # All prior credited sets
    s_prior = s10_ops | s13_ops | s14_ops | sb_ops

    # Combined candidate operations
    sc_cup_sd = sc_ops | sd_ops

    # Genuinely new operations eliminated by C U D
    sc_cup_sd_new = sc_cup_sd - s_prior

    delta_c_unique = len(sc_ops - s_prior)
    delta_d_unique = len(sd_ops - s_prior)
    delta_cd_unique = len(sc_cup_sd_new)

    start_condition_baseline = 3346
    final_classical_workload = start_condition_baseline - delta_cd_unique

    # Classification logic
    if delta_cd_unique == 0:
        combined_classification = "NO_ADDITIONAL_REDUCTION"
    elif delta_cd_unique < 50:
        combined_classification = "MINOR_REDUCTION"
    elif delta_cd_unique < 500:
        combined_classification = "SUBSTANTIAL_REDUCTION"
    elif final_classical_workload <= 14371: # 10^9 target threshold
        combined_classification = "10^9_TARGET_ACHIEVED"
    else:
        combined_classification = "MAJOR_BREAKTHROUGH"

    overlap_report = {
        "start_condition_workload": 3346,
        "track_c_claimed_count": len(sc_ops),
        "track_d_claimed_count": len(sd_ops),
        "intersections": {
            "S_C_cap_S_D": sorted(list(sc_cap_sd)),
            "S_C_cap_S_10": sorted(list(sc_cap_s10)),
            "S_C_cap_S_13": sorted(list(sc_cap_s13)),
            "S_C_cap_S_14": sorted(list(sc_cap_s14)),
            "S_C_cap_S_B": sorted(list(sc_cap_sb)),
            "S_D_cap_S_10": sorted(list(sd_cap_s10)),
            "S_D_cap_S_13": sorted(list(sd_cap_s13)),
            "S_D_cap_S_14": sorted(list(sd_cap_s14)),
            "S_D_cap_S_B": sorted(list(sd_cap_sb)),
            "S_C_cap_S_D_cap_S_10": sorted(list(sc_sd_s10)),
            "S_C_cap_S_D_cap_S_13": sorted(list(sc_sd_s13)),
            "S_C_cap_S_D_cap_S_14": sorted(list(sc_sd_s14)),
            "S_C_cap_S_D_cap_S_B": sorted(list(sc_sd_sb))
        },
        "intersection_counts": {
            "|S_C_cap_S_D|": len(sc_cap_sd),
            "|S_C_cap_S_10|": len(sc_cap_s10),
            "|S_C_cap_S_13|": len(sc_cap_s13),
            "|S_C_cap_S_14|": len(sc_cap_s14),
            "|S_C_cap_S_B|": len(sc_cap_sb),
            "|S_D_cap_S_10|": len(sd_cap_s10),
            "|S_D_cap_S_13|": len(sd_cap_s13),
            "|S_D_cap_S_14|": len(sd_cap_s14),
            "|S_D_cap_S_B|": len(sd_cap_sb),
            "|S_C_cap_S_D_cap_S_10|": len(sc_sd_s10),
            "|S_C_cap_S_D_cap_S_13|": len(sc_sd_s13),
            "|S_C_cap_S_D_cap_S_14|": len(sc_sd_s14),
            "|S_C_cap_S_D_cap_S_B|": len(sc_sd_sb)
        },
        "union_statistics": {
            "|S_C U S_D|": len(sc_cup_sd),
            "|(S_C U S_D) \\ S_prior|": len(sc_cup_sd_new),
            "delta_C_unique": delta_c_unique,
            "delta_D_unique": delta_d_unique,
            "delta_CD_unique": delta_cd_unique
        }
    }

    final_accounting = {
        "start_condition": 3346,
        "canonical_baseline_b": 3472,
        "stage10_integrated_ops": len(s10_ops),
        "stage13_unique_ops": len(s13_ops),
        "stage14_unique_ops": len(s14_ops),
        "track_b_unique_ops": len(sb_ops),
        "track_c_claimed_ops": len(sc_ops),
        "track_c_unique_new_ops": delta_c_unique,
        "track_d_claimed_ops": len(sd_ops),
        "track_d_unique_new_ops": delta_d_unique,
        "track_cd_union_claimed_ops": len(sc_cup_sd),
        "track_cd_union_new_ops": delta_cd_unique,
        "total_unique_post_baseline_eliminated": len(s13_ops) + len(s14_ops) + delta_cd_unique,
        "authoritative_current_classical_result": final_classical_workload,
        "final_effective_workload": final_classical_workload,
        "final_speedup_vs_3346": 3346.0 / final_classical_workload if final_classical_workload > 0 else float('inf'),
        "final_speedup_vs_3472": 3472.0 / final_classical_workload if final_classical_workload > 0 else float('inf'),
        "target_1e9_workload_ops_per_candidate": 3.472e-06,
        "target_1e9_achieved": (final_classical_workload <= 3.472e-06),
        "track_c_classification": c_accounting.get("final_classification", "NO_ADDITIONAL_REDUCTION"),
        "track_d_classification": d_accounting.get("final_classification", "NO_ADDITIONAL_REDUCTION"),
        "combined_c_d_classification": combined_classification
    }

    results_summary = {
        "timestamp": "2026-09-27T22:10:00Z",
        "description": "Comprehensive Track C + Track D Parallel Exact Reduction Investigation Summary",
        "start_workload": 3346,
        "track_c": {
            "modules_tested": ["C1", "C2", "C3", "C4", "C5", "C6"],
            "classification": c_accounting.get("final_classification", "NO_ADDITIONAL_REDUCTION"),
            "unique_ops_saved": delta_c_unique,
            "details": c_results
        },
        "track_d": {
            "modules_tested": ["D1", "D2", "D3", "D4", "D5", "D6"],
            "classification": d_accounting.get("final_classification", "NO_ADDITIONAL_REDUCTION"),
            "unique_ops_saved": delta_d_unique,
            "details": d_results
        },
        "combined_accounting": final_accounting
    }

    # Save artifacts
    overlap_path = os.path.join(track_cd_dir, "track_cd_overlap_report.json")
    with open(overlap_path, "w") as f:
        json.dump(overlap_report, f, indent=2)

    accounting_path = os.path.join(track_cd_dir, "track_cd_final_accounting.json")
    with open(accounting_path, "w") as f:
        json.dump(final_accounting, f, indent=2)

    results_path = os.path.join(track_cd_dir, "track_cd_results.json")
    with open(results_path, "w") as f:
        json.dump(results_summary, f, indent=2)

    print(f"Artifacts successfully written to {track_cd_dir}:")
    print(f"  - {os.path.basename(overlap_path)}")
    print(f"  - {os.path.basename(accounting_path)}")
    print(f"  - {os.path.basename(results_path)}")
    print("=" * 70)
    print(f"COMBINED CLASSIFICATION: {combined_classification}")
    print(f"FINAL AUTHORITATIVE CLASSICAL WORKLOAD: {final_classical_workload} ops/candidate")
    print("=" * 70)

    return final_accounting


if __name__ == "__main__":
    run_track_cd_audit()
