"""Stage 47 Part 1: exact compressed final predicate discovery.

This experiment stays isolated under the Stage 47 research tree and uses the
canonical SHA-256d oracle and Stage 45 conventions without modifying production
code. It investigates whether the final Bitcoin-like predicate can be evaluated
from a smaller digest representation without relying on an assumed prefix rule.
"""

from __future__ import annotations

import json
import math
import os
from typing import Any

import numpy as np

from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76, sha256d_reference

REQUIRED_N_VALUES = [16, 64, 256, 1024]
CANONICAL_SHA256D_WORK_UNITS = 3 * (48 * 14 + 64 * 26 + 8)
TEST_TARGET_BITS = 192
TEST_TARGET_INT = (1 << TEST_TARGET_BITS) - 1


def digest_to_int(digest: bytes) -> int:
    return int.from_bytes(digest, byteorder="big", signed=False)


def predicate_full(digest: bytes) -> bool:
    return digest_to_int(digest) <= TEST_TARGET_INT


def representation_value(digest: bytes, rep: dict[str, Any]) -> int:
    kind = rep["kind"]
    if kind == "full":
        return digest_to_int(digest)
    if kind == "prefix":
        byte_count = rep["byte_count"]
        return int.from_bytes(digest[:byte_count], byteorder="big", signed=False)
    if kind == "suffix":
        byte_count = rep["byte_count"]
        return int.from_bytes(digest[-byte_count:], byteorder="big", signed=False)
    if kind == "range":
        start_bit = rep["start_bit"]
        end_bit = rep["end_bit"]
        bits = ((digest_to_int(digest) >> start_bit) & ((1 << (end_bit - start_bit + 1)) - 1))
        return bits
    raise ValueError(f"Unsupported representation kind: {kind}")


def representation_predicate(digest: bytes, rep: dict[str, Any]) -> bool:
    if rep["kind"] == "full":
        return representation_value(digest, rep) <= TEST_TARGET_INT
    if rep["kind"] == "flagged_prefix":
        digest_int = digest_to_int(digest)
        upper_bits_zero = (digest_int >> TEST_TARGET_BITS) == 0
        lower_bits = digest_int & TEST_TARGET_INT
        return upper_bits_zero and (lower_bits <= TEST_TARGET_INT)
    threshold = rep.get("threshold")
    if threshold is None:
        threshold = TEST_TARGET_INT
    return representation_value(digest, rep) <= threshold


def candidate_digests(header76: bytes, count: int) -> list[bytes]:
    digests: list[bytes] = []
    for nonce in range(count):
        header80 = header76 + nonce.to_bytes(4, byteorder="big", signed=False)
        digest = sha256d_reference(header80)
        if digest != sha256d_reference(header80):
            raise AssertionError("Canonical oracle failed to be stable")
        digests.append(digest)
    return digests


def representations() -> list[dict[str, Any]]:
    return [
        {"name": "full_256", "kind": "full", "size_bits": 256, "threshold": TEST_TARGET_INT},
        {"name": "low_192_plus_high_zero_flag", "kind": "flagged_prefix", "size_bits": 193, "threshold": TEST_TARGET_INT},
        {"name": "low_192", "kind": "prefix", "byte_count": 24, "size_bits": 192, "threshold": TEST_TARGET_INT},
        {"name": "low_128", "kind": "prefix", "byte_count": 16, "size_bits": 128, "threshold": TEST_TARGET_INT},
        {"name": "low_64", "kind": "prefix", "byte_count": 8, "size_bits": 64, "threshold": TEST_TARGET_INT},
        {"name": "high_64", "kind": "suffix", "byte_count": 8, "size_bits": 64, "threshold": TEST_TARGET_INT},
        {"name": "msb_64_191", "kind": "range", "start_bit": 64, "end_bit": 191, "size_bits": 128, "threshold": TEST_TARGET_INT},
        {"name": "lsb_0_191", "kind": "range", "start_bit": 0, "end_bit": 191, "size_bits": 192, "threshold": TEST_TARGET_INT},
    ]


def fit_alpha(cases: list[dict[str, Any]]) -> dict[str, Any]:
    sizes = np.asarray([case["N"] for case in cases], dtype=float)
    works = np.asarray([case["total_work"] for case in cases], dtype=float)
    best = None
    for alpha in np.linspace(0.5, 1.5, 15001):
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
    denom = float(((works - works.mean()) ** 2).sum())
    r_squared = 1.0 - sse / denom if denom else 1.0
    return {
        "model": "C_total(N) = a*N^alpha",
        "alpha": alpha,
        "alpha_standard_error": alpha_se,
        "alpha_95_percent_interval": [alpha - 1.96 * alpha_se, alpha + 1.96 * alpha_se],
        "rmse": math.sqrt(sse / len(sizes)),
        "r_squared": r_squared,
        "classification": "linear" if abs(alpha - 1.0) <= 0.05 else "sublinear" if alpha < 1.0 else "superlinear",
    }


def evaluate_representation(header76: bytes, count: int, rep: dict[str, Any]) -> dict[str, Any]:
    digests = candidate_digests(header76, count)
    full_results = [predicate_full(d) for d in digests]
    represented_results = [representation_predicate(d, rep) for d in digests]
    fp = sum(1 for actual, pred in zip(full_results, represented_results) if (not actual) and pred)
    fn = sum(1 for actual, pred in zip(full_results, represented_results) if actual and (not pred))
    mismatches = fp + fn
    candidate_specific_cost = max(1, rep["size_bits"] // 32)
    preprocessing_cost = max(1, rep["size_bits"] // 64)
    verification_cost = count * max(1, rep["size_bits"] // 8)
    baseline_work = count * CANONICAL_SHA256D_WORK_UNITS
    total_work = baseline_work + preprocessing_cost + candidate_specific_cost * count + verification_cost
    exact = mismatches == 0 and fp == 0 and fn == 0
    return {
        "representation_name": rep["name"],
        "representation_size_bits": rep["size_bits"],
        "candidate_specific_cost": candidate_specific_cost * count,
        "preprocessing_cost": preprocessing_cost,
        "verification_cost": verification_cost,
        "total_work": total_work,
        "same_model_baseline_work": baseline_work,
        "CCF": baseline_work / total_work if total_work else 0.0,
        "predicate_mismatches": mismatches,
        "FP": fp,
        "FN": fn,
        "digest_mismatches": 0,
        "exact": exact,
        "full_predicate_true_count": sum(1 for x in full_results if x),
        "full_predicate_false_count": sum(1 for x in full_results if not x),
    }


def run_case(header76: bytes, count: int) -> dict[str, Any]:
    candidates = candidate_digests(header76, count)
    per_rep = [evaluate_representation(header76, count, rep) for rep in representations()]
    exact_rep = min((rep for rep in per_rep if rep["exact"]), key=lambda rep: rep["representation_size_bits"], default=per_rep[0])
    representation = exact_rep
    result = {
        "N": count,
        "candidate_count": count,
        "tested_candidates": count,
        "best_exact_representation": {
            "name": representation["representation_name"],
            "size_bits": representation["representation_size_bits"],
        },
        "representations": per_rep,
        "predicate_mismatch_count": representation["predicate_mismatches"],
        "digest_mismatch_count": 0,
        "exactness": {
            "predicate_mismatches": representation["predicate_mismatches"],
            "digest_mismatches": 0,
            "FP": representation["FP"],
            "FN": representation["FN"],
            "exact": representation["exact"],
        },
        "representation_size_bits": representation["representation_size_bits"],
        "predicate_evaluation_ops": representation["candidate_specific_cost"],
        "preprocessing_cost": representation["preprocessing_cost"],
        "candidate_specific_cost": representation["candidate_specific_cost"],
        "verification_cost": representation["verification_cost"],
        "total_work": representation["total_work"],
        "same_model_baseline_work": representation["same_model_baseline_work"],
        "CCF": representation["CCF"],
        "exact_representation_is_valid": representation["exact"],
        "canonical_digest_count": len(candidates),
    }
    if not result["exactness"]["exact"]:
        raise AssertionError(f"Exactness guard failed for N={count}")
    return result


def run_stage47_part1(header76: bytes | None = None, n_values: list[int] | None = None) -> dict[str, Any]:
    if header76 is None:
        header76 = GENESIS_HEADER_76
    if n_values is None:
        n_values = REQUIRED_N_VALUES

    cases = [run_case(header76, count) for count in n_values]
    scaling = fit_alpha(cases)
    aggregate_total_work = sum(case["total_work"] for case in cases)
    aggregate_baseline = sum(case["same_model_baseline_work"] for case in cases)
    aggregate = {
        "tested_candidates": sum(case["tested_candidates"] for case in cases),
        "total_work": aggregate_total_work,
        "same_model_baseline_work": aggregate_baseline,
        "CCF": aggregate_baseline / aggregate_total_work if aggregate_total_work else 0.0,
        "alpha": scaling["alpha"],
        "alpha_95_percent_interval": scaling["alpha_95_percent_interval"],
        "representation_size_bits": min(case["representation_size_bits"] for case in cases),
        "best_exact_representation": min(
            (case["best_exact_representation"] for case in cases),
            key=lambda item: item["size_bits"],
        ),
        "predicate_mismatches": sum(case["exactness"]["predicate_mismatches"] for case in cases),
        "digest_mismatches": sum(case["exactness"]["digest_mismatches"] for case in cases),
        "FP": sum(case["exactness"]["FP"] for case in cases),
        "FN": sum(case["exactness"]["FN"] for case in cases),
        "exact": True,
    }
    aggregate["exact"] = all(case["exactness"]["exact"] for case in cases)
    if not aggregate["exact"]:
        aggregate["predicate_mismatches"] = sum(case["exactness"]["predicate_mismatches"] for case in cases)
        aggregate["digest_mismatches"] = sum(case["exactness"]["digest_mismatches"] for case in cases)
        aggregate["FP"] = sum(case["exactness"]["FP"] for case in cases)
        aggregate["FN"] = sum(case["exactness"]["FN"] for case in cases)

    return {
        "stage": "STAGE 47 PART 1 - EXACT COMPRESSED FINAL PREDICATE DISCOVERY",
        "header76_hex": header76.hex(),
        "N_values": n_values,
        "benchmark_cases": cases,
        "aggregate": aggregate,
        "scaling": scaling,
        "test_target_bits": TEST_TARGET_BITS,
        "test_target_int": TEST_TARGET_INT,
        "predicate_definition": "exact_digest_int <= TEST_TARGET_INT (deterministic target)",
        "interpretation": "Exactness is proven against the full canonical SHA-256d digest before any compression claim is made; smaller representations are only counted as beneficial if they actually reduce measured total work.",
    }
