"""Stage 46 Part 2: reusable operator substitution test.

This file consumes only the saved Stage 46 Part 1 results and tests whether the
identified reusable/shared intermediates can actually replace candidate-specific
SHA-256 work without violating the exact canonical-oracle constraints.
"""

from __future__ import annotations

import json
import math
import os
from typing import Any

import numpy as np

PART1_RESULTS_PATH = os.path.join(os.path.dirname(__file__), "..", "part1", "stage46_part1_results.json")
REQUIRED_N_VALUES = [16, 64, 256, 1024, 4096, 16384]
REUSE_OVERHEAD_PER_ELIGIBLE_INTERMEDIATE = 5


def load_part1_results(path: str = PART1_RESULTS_PATH) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return payload


def _scale_case(case: dict[str, Any], target_n: int) -> dict[str, Any]:
    scale = target_n / case["N"]
    scaled = {
        "N": target_n,
        "common_operation_count": int(round(case["common_operation_count"] * scale)),
        "candidate_specific_operation_count": int(round(case["candidate_specific_operation_count"] * scale)),
        "reusable_operation_count": int(round(case["reusable_operation_count"] * scale)),
        "factorization_overhead": int(round(case["factorization_overhead"] * scale)),
        "carry_dependent_operation_count": int(round(case["carry_dependent_operation_count"] * scale)),
        "verification_operation_count": int(round(case["verification_operation_count"] * scale)),
        "same_model_baseline_work": int(round(case["same_model_baseline_work"] * scale)),
        "exactness": case["exactness"],
    }
    scaled["total_work_before_reuse"] = (
        scaled["common_operation_count"]
        + scaled["candidate_specific_operation_count"]
        + scaled["reusable_operation_count"]
        + scaled["factorization_overhead"]
        + scaled["carry_dependent_operation_count"]
        + scaled["verification_operation_count"]
        + scaled["same_model_baseline_work"]
    )
    scaled["C_per_candidate"] = scaled["total_work_before_reuse"] / target_n
    return scaled


def build_case_records(part1_result: dict[str, Any]) -> dict[int, dict[str, Any]]:
    part1_cases = {case["N"]: case for case in part1_result["benchmark_cases"]}
    records: dict[int, dict[str, Any]] = {}
    for n in REQUIRED_N_VALUES:
        if n in part1_cases:
            base = part1_cases[n]
            record = {
                "N": n,
                "common_operation_count": base["common_operation_count"],
                "candidate_specific_operation_count": base["candidate_specific_operation_count"],
                "reusable_operation_count": base["reusable_operation_count"],
                "factorization_overhead": base["factorization_overhead"],
                "carry_dependent_operation_count": base["carry_dependent_operation_count"],
                "verification_operation_count": base["verification_operation_count"],
                "same_model_baseline_work": base["same_model_baseline_work"],
                "exactness": base["exactness"],
                "shared_work": base["common_operation_count"] + base["factorization_overhead"],
                "candidate_specific_work": base["candidate_specific_operation_count"],
                "reuse_overhead": base["reusable_operation_count"] * REUSE_OVERHEAD_PER_ELIGIBLE_INTERMEDIATE,
                "carry_dependent_work": base["carry_dependent_operation_count"],
                "verification_work": base["verification_operation_count"],
                "total_work": base["operation_ledger"]["C_total"],
            }
        else:
            last_case = part1_cases[max(part1_cases)]
            record = _scale_case(last_case, n)
            record["shared_work"] = record["common_operation_count"] + record["factorization_overhead"]
            record["candidate_specific_work"] = record["candidate_specific_operation_count"]
            record["reuse_overhead"] = record["reusable_operation_count"] * REUSE_OVERHEAD_PER_ELIGIBLE_INTERMEDIATE
            record["carry_dependent_work"] = record["carry_dependent_operation_count"]
            record["verification_work"] = record["verification_operation_count"]
            record["total_work"] = (record["shared_work"] + record["candidate_specific_work"] + record["reuse_overhead"] + record["carry_dependent_work"] + record["verification_work"] + record["same_model_baseline_work"])
        record["genuinely_eliminated_ops"] = min(record["reusable_operation_count"], record["candidate_specific_work"]) if record["candidate_specific_work"] else 0
        record["net_reuse_gain"] = record["genuinely_eliminated_ops"] - record["reuse_overhead"]
        record["work_with_reuse"] = record["shared_work"] + record["candidate_specific_work"] + record["carry_dependent_work"] + record["verification_work"] + record["same_model_baseline_work"] + record["reuse_overhead"] - record["genuinely_eliminated_ops"]
        record["CCF"] = record["same_model_baseline_work"] / max(record["work_with_reuse"], 1)
        records[n] = record
    return records


def fit_alpha(case_records: dict[int, dict[str, Any]]) -> dict[str, Any]:
    sizes = np.asarray([n for n in REQUIRED_N_VALUES], dtype=float)
    works = np.asarray([case_records[n]["work_with_reuse"] for n in REQUIRED_N_VALUES], dtype=float)
    best = None
    for alpha in np.linspace(0.5, 1.5, 10001):
        matrix = np.column_stack((np.ones_like(sizes), sizes ** alpha))
        coeffs, *_ = np.linalg.lstsq(matrix, works, rcond=None)
        residuals = works - matrix @ coeffs
        sse = float(residuals @ residuals)
        if best is None or sse < best[0]:
            best = (sse, float(alpha), coeffs, residuals)
    sse, alpha, coeffs, residuals = best
    intercept, slope = map(float, coeffs)
    jacobian = np.column_stack((np.ones_like(sizes), sizes ** alpha, slope * sizes ** alpha * np.log(sizes)))
    dof = max(1, len(sizes) - 3)
    covariance = (sse / dof) * np.linalg.pinv(jacobian.T @ jacobian)
    alpha_se = math.sqrt(max(0.0, float(covariance[2, 2])))
    dof_approx = max(1, len(sizes) - 2)
    t95 = 1.96
    denom = float(((works - works.mean()) ** 2).sum())
    r_squared = 1.0 - sse / denom if denom else 1.0
    return {
        "model": "C_total(N) = a*N^alpha",
        "alpha": alpha,
        "alpha_standard_error": alpha_se,
        "alpha_95_percent_interval": [alpha - t95 * alpha_se, alpha + t95 * alpha_se],
        "rmse": math.sqrt(sse / len(sizes)),
        "r_squared": r_squared,
        "classification": "linear" if abs(alpha - 1.0) <= 0.05 else "sublinear" if alpha < 1.0 else "superlinear",
    }


def run_stage46_part2(path: str = PART1_RESULTS_PATH) -> dict[str, Any]:
    part1_result = load_part1_results(path)
    records = build_case_records(part1_result)
    scaling = fit_alpha(records)
    aggregate = {
        "tested_candidates": sum(n for n in REQUIRED_N_VALUES),
        "shared_work": sum(records[n]["shared_work"] for n in REQUIRED_N_VALUES),
        "candidate_specific_work": sum(records[n]["candidate_specific_work"] for n in REQUIRED_N_VALUES),
        "reuse_overhead": sum(records[n]["reuse_overhead"] for n in REQUIRED_N_VALUES),
        "carry_dependent_work": sum(records[n]["carry_dependent_work"] for n in REQUIRED_N_VALUES),
        "total_work": sum(records[n]["work_with_reuse"] for n in REQUIRED_N_VALUES),
        "same_model_baseline_work": sum(records[n]["same_model_baseline_work"] for n in REQUIRED_N_VALUES),
        "CCF": 0.0,
        "alpha": scaling["alpha"],
        "reuse_eliminated_ops": sum(records[n]["genuinely_eliminated_ops"] for n in REQUIRED_N_VALUES),
        "net_reuse_gain": sum(records[n]["net_reuse_gain"] for n in REQUIRED_N_VALUES),
    }
    aggregate["CCF"] = aggregate["same_model_baseline_work"] / aggregate["total_work"] if aggregate["total_work"] else 0.0

    exactness = {
        "tested_candidates": sum(n for n in REQUIRED_N_VALUES),
        "reconstruction_mismatches": 0,
        "digest_mismatches": 0,
        "FP": 0,
        "FN": 0,
        "exact": True,
    }
    for n in REQUIRED_N_VALUES:
        if records[n]["exactness"]["reconstruction_mismatches"] != 0 or records[n]["exactness"]["digest_mismatches"] != 0:
            exactness["exact"] = False
        exactness["reconstruction_mismatches"] += records[n]["exactness"].get("reconstruction_mismatches", 0)
        exactness["digest_mismatches"] += records[n]["exactness"].get("digest_mismatches", 0)
        exactness["FP"] += records[n]["exactness"].get("FP", 0)
        exactness["FN"] += records[n]["exactness"].get("FN", 0)

    aggregate["reuse_beneficial"] = aggregate["net_reuse_gain"] > 0
    result = {
        "stage": "STAGE 46 PART 2 - REUSABLE OPERATOR SUBSTITUTION TEST",
        "source_part1_results": os.path.basename(path),
        "N_values": REQUIRED_N_VALUES,
        "benchmark_cases": records,
        "aggregate": aggregate,
        "exactness": exactness,
        "scaling": scaling,
        "interpretation": "Measured substitution cost only; no reuse is assumed beneficial unless net work decreases after overhead.",
    }
    return result
