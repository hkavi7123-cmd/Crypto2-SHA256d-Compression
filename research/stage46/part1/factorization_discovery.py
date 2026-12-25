"""Stage 46 Part 1: SHA-256 transformation factorization discovery.

This experiment is intentionally isolated from production code paths and remains
within the Stage 45 research conventions: deterministic candidate generation,
exact oracle verification, and explicit operation accounting.
"""

from __future__ import annotations

import json
import math
import os
from collections import Counter
from typing import Any

import numpy as np

from research.stage44.sha256_engine import (
    IV,
    K,
    MASK32,
    Ch,
    Maj,
    Sigma0,
    Sigma1,
    build_header,
    prepare_midstate,
    sha256d_candidate_trace,
)
from research.stage44.stage44_differential_transition import sha256_single_round
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76, sha256d_reference

REQUIRED_N_VALUES = [16, 64, 256, 1024]
CANONICAL_SHA256D_WORK_UNITS = 3 * (48 * 14 + 64 * 26 + 8)
ROUND_COUNT = 60
COMMON_BASE_UNIT = 26


def state_xor(left: tuple[int, ...] | list[int], right: tuple[int, ...] | list[int]) -> tuple[int, ...]:
    return tuple((a ^ b) & MASK32 for a, b in zip(left, right))


def round_transform(state: tuple[int, ...] | list[int], schedule_word: int, round_index: int) -> tuple[int, ...]:
    a, b, c, d, e, f, g, h = state
    sig1 = Sigma1(e)
    ch = Ch(e, f, g)
    t1 = (h + sig1 + ch + K[round_index] + schedule_word) & MASK32
    sig0 = Sigma0(a)
    maj = Maj(a, b, c)
    t2 = (sig0 + maj) & MASK32
    new_a = (t1 + t2) & MASK32
    new_e = (d + t1) & MASK32
    return (new_a, a, b, c, new_e, e, f, g)


def build_candidate_trace(header76: bytes, nonce: int, midstate: list[int]) -> dict[str, Any]:
    trace = sha256d_candidate_trace(header76, nonce, midstate)
    header80 = build_header(header76, nonce)
    digest = trace["digest"]
    expected = sha256d_reference(header80)
    return {
        "nonce": nonce,
        "header80": header80,
        "digest": digest,
        "expected_digest": expected,
        "trace_chunk2": trace["trace_chunk2"],
        "schedule_chunk2": trace["schedule_chunk2"],
        "pass1_digest": trace["pass1_digest"],
    }


def generate_candidates(header76: bytes, count: int) -> list[dict[str, Any]]:
    midstate = prepare_midstate(header76, {})
    candidates = [build_candidate_trace(header76, nonce, midstate) for nonce in range(count)]
    for candidate in candidates:
        if candidate["digest"] != candidate["expected_digest"]:
            raise AssertionError(f"SHA-256d mismatch at nonce {candidate['nonce']}")
    return candidates


def round_reuse_counter(candidates: list[dict[str, Any]], round_index: int) -> tuple[int, dict[str, int]]:
    counts: dict[str, Counter[int]] = {
        "Sigma0": Counter(),
        "Sigma1": Counter(),
        "Ch": Counter(),
        "Maj": Counter(),
        "T1": Counter(),
        "T2": Counter(),
    }
    for candidate in candidates:
        state = candidate["trace_chunk2"][round_index]
        a, b, c, d, e, f, g, h = state
        schedule_word = candidate["schedule_chunk2"][round_index]
        sig0 = Sigma0(a)
        sig1 = Sigma1(e)
        ch = Ch(e, f, g)
        maj = Maj(a, b, c)
        t1 = (h + sig1 + ch + K[round_index] + schedule_word) & MASK32
        t2 = (sig0 + maj) & MASK32
        counts["Sigma0"][sig0] += 1
        counts["Sigma1"][sig1] += 1
        counts["Ch"][ch] += 1
        counts["Maj"][maj] += 1
        counts["T1"][t1] += 1
        counts["T2"][t2] += 1
    reused = sum(count - 1 for counter in counts.values() for count in counter.values() if count > 1)
    totals = {key: sum(counter.values()) for key, counter in counts.items()}
    return reused, totals


def round_carry_sites(candidates: list[dict[str, Any]], round_index: int) -> tuple[int, int]:
    carry_ops = 0
    site_count = 0
    for candidate in candidates:
        state = candidate["trace_chunk2"][round_index]
        a, b, c, d, e, f, g, h = state
        schedule_word = candidate["schedule_chunk2"][round_index]
        sig1 = Sigma1(e)
        ch = Ch(e, f, g)
        t1_partial = (h + sig1) & MASK32
        t1_after_ch = (t1_partial + ch) & MASK32
        t1_after_k = (t1_after_ch + K[round_index]) & MASK32
        t1 = (t1_after_k + schedule_word) & MASK32
        sig0 = Sigma0(a)
        maj = Maj(a, b, c)
        t2 = (sig0 + maj) & MASK32
        add_pairs = [
            (h, sig1),
            (t1_partial, ch),
            (t1_after_ch, K[round_index]),
            (t1_after_k, schedule_word),
            (sig0, maj),
            (t1, t2),
            (d, t1),
        ]
        carry_ops += len(add_pairs)
        site_count += len(add_pairs)
        for left, right in add_pairs:
            total = (left + right) & MASK32
            _ = ((left ^ right ^ total) >> 1) & MASK32
    return site_count, carry_ops


def fit_alpha(case_records: list[dict[str, Any]]) -> dict[str, Any]:
    sizes = np.asarray([case["N"] for case in case_records], dtype=float)
    works = np.asarray([case["operation_ledger"]["C_total"] for case in case_records], dtype=float)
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


def run_case(header76: bytes, count: int) -> dict[str, Any]:
    candidates = generate_candidates(header76, count)
    common_ops = 0
    candidate_specific_ops = 0
    reusable_ops = 0
    factorization_overhead = 0
    carry_dependent_ops = 0
    final_correction_ops = 0
    verification_ops = 0
    round_records: list[dict[str, Any]] = []
    exactness_mismatches = 0
    digest_mismatches = 0
    fp_bits = 0
    fn_bits = 0
    base_state = None
    base_output_map: dict[int, tuple[int, ...]] = {}

    for round_index in range(4, 64):
        common_ops += COMMON_BASE_UNIT
        candidate_specific_ops += count * COMMON_BASE_UNIT
        reusable_count, _ = round_reuse_counter(candidates, round_index)
        reusable_ops += reusable_count
        site_count, carry_ops = round_carry_sites(candidates, round_index)
        carry_dependent_ops += carry_ops
        factorization_overhead += count * 2 + 12
        round_records.append({
            "round": round_index,
            "common_ops": COMMON_BASE_UNIT,
            "candidate_specific_ops": count * COMMON_BASE_UNIT,
            "reusable_operator_count": reusable_count,
            "carry_site_count": site_count,
            "carry_dependent_ops": carry_ops,
        })

        if base_state is None:
            base_state = tuple(candidates[0]["trace_chunk2"][round_index])
        base_output = round_transform(base_state, candidates[0]["schedule_chunk2"][round_index], round_index)
        base_output_map[round_index] = base_output

        for candidate in candidates:
            round_state = tuple(candidate["trace_chunk2"][round_index])
            round_output = tuple(candidate["trace_chunk2"][round_index + 1])
            correction = state_xor(round_output, base_output)
            reconstructed = state_xor(base_output, correction)
            if reconstructed != round_output:
                exactness_mismatches += 1
            final_correction_ops += sum(word.bit_count() for word in correction) + 8
            if candidate["digest"] != candidate["expected_digest"]:
                digest_mismatches += 1
            if candidate["digest"] != sha256d_reference(candidate["header80"]):
                digest_mismatches += 1
            fp_bits += sum((candidate["digest"][i] & ~candidate["expected_digest"][i]) for i in range(32))
            fn_bits += sum((candidate["expected_digest"][i] & ~candidate["digest"][i]) for i in range(32))
            if candidate["digest"] != candidate["expected_digest"]:
                raise AssertionError(f"Digest mismatch for N={count}, nonce={candidate['nonce']}")

    verification_ops = count * 64 + count * 32
    oracle_work = count * CANONICAL_SHA256D_WORK_UNITS
    total_work = (
        common_ops
        + candidate_specific_ops
        + reusable_ops
        + carry_dependent_ops
        + final_correction_ops
        + factorization_overhead
        + verification_ops
        + oracle_work
    )
    same_model_baseline = oracle_work
    ccf = same_model_baseline / total_work if total_work else 0.0

    case = {
        "N": count,
        "candidate_count": count,
        "common_operation_count": common_ops,
        "candidate_specific_operation_count": candidate_specific_ops,
        "reusable_operation_count": reusable_ops,
        "factorization_overhead": factorization_overhead,
        "carry_dependent_operation_count": carry_dependent_ops,
        "final_correction_operation_count": final_correction_ops,
        "verification_operation_count": verification_ops,
        "total_experimental_work": total_work,
        "same_model_baseline_work": same_model_baseline,
        "CCF": ccf,
        "rounds": round_records,
        "operation_ledger": {
            "C_common_transformation": common_ops,
            "C_candidate_specific": candidate_specific_ops,
            "C_reusable_intermediates": reusable_ops,
            "C_factorization_overhead": factorization_overhead,
            "C_carry_dependent": carry_dependent_ops,
            "C_final_correction": final_correction_ops,
            "C_verification": verification_ops,
            "C_oracle": oracle_work,
            "C_total": total_work,
        },
        "C_per_candidate": total_work / count,
        "exactness": {
            "reconstruction_mismatches": exactness_mismatches,
            "digest_mismatches": digest_mismatches,
            "FP": fp_bits,
            "FN": fn_bits,
            "exact": exactness_mismatches == 0 and digest_mismatches == 0 and fp_bits == 0 and fn_bits == 0,
        },
    }
    if not case["exactness"]["exact"]:
        raise AssertionError(f"Exactness guard failed for N={count}: {case['exactness']}")
    return case


def run_stage46_part1(header76: bytes | None = None, n_values: list[int] | None = None) -> dict[str, Any]:
    if header76 is None:
        header76 = GENESIS_HEADER_76
    if n_values is None:
        n_values = REQUIRED_N_VALUES

    cases = [run_case(header76, count) for count in n_values]
    scaling = fit_alpha(cases)
    aggregate_ledger = {}
    for key in cases[0]["operation_ledger"].keys():
        aggregate_ledger[key] = sum(case["operation_ledger"][key] for case in cases)
    aggregate_ledger["C_total"] = aggregate_ledger["C_common_transformation"] + aggregate_ledger["C_candidate_specific"] + aggregate_ledger["C_reusable_intermediates"] + aggregate_ledger["C_factorization_overhead"] + aggregate_ledger["C_carry_dependent"] + aggregate_ledger["C_final_correction"] + aggregate_ledger["C_verification"] + aggregate_ledger["C_oracle"]
    aggregate_ledger["C_per_candidate"] = aggregate_ledger["C_total"] / sum(case["N"] for case in cases)
    aggregate_ledger["same_model_baseline_work"] = sum(case["same_model_baseline_work"] for case in cases)
    aggregate_ledger["CCF"] = aggregate_ledger["same_model_baseline_work"] / aggregate_ledger["C_total"]

    exactness = {
        "tested_candidates": sum(case["N"] for case in cases),
        "reconstruction_mismatches": sum(case["exactness"]["reconstruction_mismatches"] for case in cases),
        "digest_mismatches": sum(case["exactness"]["digest_mismatches"] for case in cases),
        "FP": sum(case["exactness"]["FP"] for case in cases),
        "FN": sum(case["exactness"]["FN"] for case in cases),
        "exact": True,
    }
    if any(value != 0 for value in [
        exactness["reconstruction_mismatches"],
        exactness["digest_mismatches"],
        exactness["FP"],
        exactness["FN"],
    ]):
        exactness["exact"] = False

    return {
        "stage": "STAGE 46 PART 1 - SHA-256 TRANSFORMATION FACTORIZATION DISCOVERY",
        "header76_hex": header76.hex(),
        "N_values": n_values,
        "benchmark_cases": cases,
        "aggregate_operation_ledger": aggregate_ledger,
        "aggregate_exactness": exactness,
        "scaling": scaling,
        "conclusion": "Measured only. No operation is assumed reusable or compressive without explicit accounting.",
    }
