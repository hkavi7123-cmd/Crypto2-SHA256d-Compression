"""Stage 45 first phase: exact basis discovery for round-3 residuals.

The exact residual family is (A3, E3), the two active SHA-256 state words
created by nonce injection at first-pass chunk-2 round 3. The other six state
words are shared across the nonce family. This module measures representation
and reconstruction only; it does not transform a basis through SHA rounds.
"""

from __future__ import annotations

import json
import struct
import time
from typing import Any

from research.stage45.stage45_residual_basis import decode_coordinates, gf2_basis, trace_candidate
from research.stage44.sha256_engine import (
    IV,
    K,
    MASK32,
    Ch,
    Maj,
    Sigma0,
    Sigma1,
    sha256_compress_with_trace,
    prepare_midstate,
    sigma0,
    sigma1,
)
from research.stage44.stage44_differential_transition import sha256_single_round
from stage13.src.baseline.baseline_sha256d import sha256d_reference

REQUIRED_N_VALUES = [16, 64, 256, 1024, 4096, 16384]
WORD_MASK = MASK32
STATE_DIMENSION_BITS = 64
SHA256_SCHEDULE_OPS = 48 * 14
SHA256_ROUND_OPS = 64 * 26
SHA256_FEEDFORWARD_OPS = 8
SHA256_COMPRESSION_OPS = SHA256_SCHEDULE_OPS + SHA256_ROUND_OPS + SHA256_FEEDFORWARD_OPS
CANONICAL_SHA256D_OPS = 3 * SHA256_COMPRESSION_OPS


def residual_to_int(residual: tuple[int, int]) -> int:
    return (residual[0] & WORD_MASK) | ((residual[1] & WORD_MASK) << 32)


def int_to_residual(value: int) -> tuple[int, int]:
    return value & WORD_MASK, (value >> 32) & WORD_MASK


def expand_schedule(words: list[int]) -> tuple[list[int], int]:
    schedule = list(words[:16])
    operations = 0
    for index in range(16, 64):
        schedule.append((
            sigma1(schedule[index - 2])
            + schedule[index - 7]
            + sigma0(schedule[index - 15])
            + schedule[index - 16]
        ) & WORD_MASK)
        operations += 14
    return schedule, operations


def chunk2_message_words(header: bytes) -> list[int]:
    block = bytearray(64)
    block[:16] = header[64:80]
    block[16] = 0x80
    struct.pack_into(">Q", block, 56, 640)
    return list(struct.unpack(">16I", bytes(block)))


def reconstruct_digest_from_round3(
    reconstructed_state: tuple[int, ...],
    schedule: list[int],
    midstate: list[int],
    operation_counter: dict[str, int],
) -> bytes:
    """Continue the first SHA pass from reconstructed state after round 3."""
    state = list(reconstructed_state)
    for round_index in range(4, 64):
        state = sha256_single_round(state, schedule[round_index], round_index)
        operation_counter["C_reconstruction"] += 26
    first_hash_state = [(midstate[index] + state[index]) & WORD_MASK for index in range(8)]
    operation_counter["C_reconstruction"] += 8
    first_digest = b"".join(struct.pack(">I", word) for word in first_hash_state)

    second_block = bytearray(64)
    second_block[:32] = first_digest
    second_block[32] = 0x80
    struct.pack_into(">Q", second_block, 56, 256)
    second_words = list(struct.unpack(">16I", bytes(second_block)))
    final_state, _, _ = sha256_compress_with_trace(
        IV, second_words, operation_counter, "C_reconstruction"
    )
    return b"".join(struct.pack(">I", word) for word in final_state)


def generate_residual_family(header76: bytes, count: int) -> dict[str, Any]:
    """Extract exact (A3,E3) residuals and verify Stage 42's equations."""
    operation_counter = {"shared_computation": 0, "transition_processing": 0}
    midstate = prepare_midstate(header76, operation_counter)
    candidates = []
    residual_formula_mismatches = 0
    shared_state_mismatches = 0
    stage42_formula_checks = 0
    stage42_formula_ops = 0

    for nonce in range(count):
        traced = trace_candidate(header76, nonce, midstate, operation_counter)
        trace = traced["trace_chunk2"]
        state_r2 = trace[3]
        state_r3 = trace[4]
        residual = (state_r3[0], state_r3[4])

        # Stage 42 residual equations, with W3 interpreted from Bitcoin wire bytes.
        nonce_bytes = struct.pack("<I", nonce & WORD_MASK)
        w3 = int.from_bytes(nonce_bytes, "big")
        a2, b2, c2, d2, e2, f2, g2, h2 = state_r2
        t1_constant = (h2 + Sigma1(e2) + Ch(e2, f2, g2) + K[3]) & WORD_MASK
        t2_constant = (Sigma0(a2) + Maj(a2, b2, c2)) & WORD_MASK
        expected_a3 = (t1_constant + w3 + t2_constant) & WORD_MASK
        expected_e3 = (d2 + t1_constant + w3) & WORD_MASK
        residual_formula_mismatches += int(residual != (expected_a3, expected_e3))
        stage42_formula_checks += 1
        stage42_formula_ops += 10

        shared_six = tuple(state_r3[index] for index in (1, 2, 3, 5, 6, 7))
        if candidates and shared_six != candidates[0]["shared_six"]:
            shared_state_mismatches += 1
        candidates.append({
            "nonce": nonce,
            "header": traced["header"],
            "residual": residual,
            "full_state": tuple(state_r3),
            "shared_six": shared_six,
            "schedule": traced["schedule_chunk2"],
            "trace_digest": traced["digest"],
        })

    operation_counter["shared_computation"] += 3 * 26
    operation_counter["transition_processing"] += stage42_formula_ops
    return {
        "candidates": candidates,
        "midstate": midstate,
        "operation_counts": operation_counter,
        "residual_formula_mismatches": residual_formula_mismatches,
        "shared_state_mismatches": shared_state_mismatches,
        "stage42_formula_checks": stage42_formula_checks,
    }


def run_case(header76: bytes, count: int) -> dict[str, Any]:
    started = time.perf_counter()
    generated = generate_residual_family(header76, count)
    candidates = generated["candidates"]
    residuals = [residual_to_int(item["residual"]) for item in candidates]
    shared_base = residuals[0]
    corrections = [residual ^ shared_base for residual in residuals]
    basis_result = gf2_basis(corrections)
    basis = basis_result["basis"]
    coefficients = basis_result["coordinates"]

    reconstructed_residuals = []
    reconstruction_xors = 0
    coefficient_popcounts = []
    for coefficient in coefficients:
        value = shared_base ^ decode_coordinates(basis, coefficient)
        reconstruction_xors += coefficient.bit_count() + 2
        reconstructed_residuals.append(value)
    residual_mismatches = sum(a != b for a, b in zip(reconstructed_residuals, residuals))

    reconstructed_states = []
    for candidate, encoded in zip(candidates, reconstructed_residuals):
        a3, e3 = int_to_residual(encoded)
        shared_six = candidate["shared_six"]
        reconstructed_states.append((a3, shared_six[0], shared_six[1], shared_six[2], e3, shared_six[3], shared_six[4], shared_six[5]))
        coefficient_popcounts.append((coefficients[len(reconstructed_states) - 1]).bit_count())

    operation_counter = {
        "C_basis_construction": basis_result["pivot_probes"] + basis_result["vector_xors"],
        "C_encoding": count * 64 + count * ((len(basis) + 7) // 8) * 8,
        "C_coefficient_generation": basis_result["coordinate_xors"] + sum(coefficient_popcounts),
        "C_residual_generation": generated["operation_counts"]["transition_processing"],
        "C_preprocessing": generated["operation_counts"]["shared_computation"],
        "C_reconstruction": reconstruction_xors,
        "C_verification": 0,
        "C_oracle": 0,
    }
    operation_counter["C_verification"] = count * (32 + 64 + 2)
    oracle_mismatches = 0
    false_positive_bits = 0
    false_negative_bits = 0
    oracle_calls = 0
    for candidate, state in zip(candidates, reconstructed_states):
        operation_counter["C_reconstruction"] += 8  # Assemble reconstructed eight-word round-3 state.
        digest = reconstruct_digest_from_round3(
            state, candidate["schedule"], generated["midstate"], operation_counter
        )
        canonical = sha256d_reference(candidate["header"])
        oracle_calls += 1
        oracle_mismatches += int(digest != canonical)
        false_positive_bits += sum((a & (~b & 0xFF)).bit_count() for a, b in zip(digest, canonical))
        false_negative_bits += sum((b & (~a & 0xFF)).bit_count() for a, b in zip(digest, canonical))
        operation_counter["C_oracle"] += CANONICAL_SHA256D_OPS
        operation_counter["C_verification"] += 1

    operation_counter["C_total"] = sum(operation_counter.values())
    baseline_work = count * CANONICAL_SHA256D_OPS
    rank = len(basis)
    coordinate_width_bits = ((rank + 7) // 8) * 8
    represented_information_bits = 64 + rank * 64 + count * coordinate_width_bits
    original_information_bits = count * 64
    correction_hws = [value.bit_count() for value in corrections]
    unique_corrections = len(set(corrections))
    exactness = {
        "residual_reconstruction_mismatches": residual_mismatches,
        "full_state_reconstruction_mismatches": sum(
            tuple(state) != candidate["full_state"] for state, candidate in zip(reconstructed_states, candidates)
        ),
        "mismatches": oracle_mismatches,
        "FP": false_positive_bits,
        "FN": false_negative_bits,
        "oracle_calls": oracle_calls,
        "exact": residual_mismatches == 0 and oracle_mismatches == 0 and false_positive_bits == 0 and false_negative_bits == 0,
        "oracle": "stage13.src.baseline.baseline_sha256d.sha256d_reference",
    }
    return {
        "N": count,
        "candidate_scheme": "deterministic Bitcoin header prefix and nonce values 0..N-1; wire nonce is little-endian",
        "residual_definition": "R_i=(A3,E3), state words 0 and 4 after first-pass chunk-2 round 3; remaining six state words are recorded as shared",
        "residual_dimension_bits": 64,
        "basis_rank": rank,
        "basis_element_count": len(basis),
        "shared_base_bits": 64,
        "basis_size_bits": rank * 64,
        "coefficient_width_bits_per_candidate": coordinate_width_bits,
        "average_coefficient_terms_per_candidate": sum(coefficient_popcounts) / count,
        "maximum_coefficient_terms_per_candidate": max(coefficient_popcounts, default=0),
        "average_candidate_specific_correction_hamming_weight_bits": sum(correction_hws) / count,
        "maximum_candidate_specific_correction_hamming_weight_bits": max(correction_hws, default=0),
        "unique_candidate_corrections": unique_corrections,
        "total_represented_information_bits": represented_information_bits,
        "original_residual_information_bits": original_information_bits,
        "representation_storage_ratio_original_over_encoded": original_information_bits / represented_information_bits if represented_information_bits else 0.0,
        "basis_pivot_probes": basis_result["pivot_probes"],
        "basis_vector_xors": basis_result["vector_xors"],
        "coefficient_xors": basis_result["coordinate_xors"],
        "operation_counts": operation_counter,
        "C_per_candidate": operation_counter["C_total"] / count,
        "canonical_baseline_work_same_model": baseline_work,
        "CCF_vs_same_model_baseline": baseline_work / operation_counter["C_total"] if operation_counter["C_total"] else 0.0,
        "residual_formula_mismatches": generated["residual_formula_mismatches"],
        "shared_state_mismatches": generated["shared_state_mismatches"],
        "stage42_formula_checks": generated["stage42_formula_checks"],
        "exactness": exactness,
        "runtime_seconds": time.perf_counter() - started,
    }


def run_discovery(header76: bytes, n_values: list[int] | None = None) -> dict[str, Any]:
    if n_values is None:
        n_values = REQUIRED_N_VALUES
    cases = [run_case(header76, count) for count in n_values]
    exactness = {
        "tested_candidates": sum(case["N"] for case in cases),
        "mismatches": sum(case["exactness"]["mismatches"] for case in cases),
        "FP": sum(case["exactness"]["FP"] for case in cases),
        "FN": sum(case["exactness"]["FN"] for case in cases),
        "residual_reconstruction_mismatches": sum(
            case["exactness"]["residual_reconstruction_mismatches"] for case in cases
        ),
        "full_state_reconstruction_mismatches": sum(
            case["exactness"]["full_state_reconstruction_mismatches"] for case in cases
        ),
        "oracle": "stage13.src.baseline.baseline_sha256d.sha256d_reference",
    }
    exactness["exact"] = all(
        value == 0 for key, value in exactness.items()
        if key not in ("tested_candidates", "oracle")
    )
    return {
        "stage": "STAGE 45 - RESIDUAL BASIS DISCOVERY",
        "header76_hex": header76.hex(),
        "residual_model": "Stage 42 round-3 active state words A3/E3, with nonce interpreted as big-endian W3 from little-endian Bitcoin wire bytes",
        "basis_model": "GF(2)^64 incremental exact XOR basis of R_i XOR R_0",
        "required_N_values": REQUIRED_N_VALUES,
        "benchmark_cases": cases,
        "exactness": exactness,
        "conclusion_scope": "Basis representation discovery only. No claim is made that the basis can be transformed through SHA-256 more cheaply; full digest reconstruction and oracle checks are charged.",
    }


def aggregate_ledger(results: dict[str, Any]) -> dict[str, Any]:
    keys = list(results["benchmark_cases"][0]["operation_counts"])
    totals = {key: sum(case["operation_counts"][key] for case in results["benchmark_cases"]) for key in keys if key != "C_total"}
    totals["C_total"] = sum(totals.values())
    n_total = sum(case["N"] for case in results["benchmark_cases"])
    baseline = sum(case["canonical_baseline_work_same_model"] for case in results["benchmark_cases"])
    return {
        "operation_model": {
            "schedule_expansion_word": 14,
            "round": 26,
            "feedforward_add": 1,
            "full_compression": SHA256_COMPRESSION_OPS,
            "sha256d_three_compression_baseline": CANONICAL_SHA256D_OPS,
            "xor_basis_vector_elimination": "one unit per executed 64-bit vector XOR and per pivot probe",
            "coefficient_generation": "one unit per coordinate XOR and set coefficient bit emitted",
            "encoding": "one unit per residual information bit scanned plus fixed-width coefficient bits written",
            "verification": "one unit per residual/full-state equality field and one unit per digest-byte comparison plus FP/FN bit count event",
            "oracle": "same SHA logical-operation model applied to three canonical SHA-256 compression blocks, plus oracle invocation count in JSON",
        },
        "per_N_operation_counts": {str(case["N"]): case["operation_counts"] for case in results["benchmark_cases"]},
        "category_totals": totals,
        "C_total": totals["C_total"],
        "candidate_count": n_total,
        "C_per_candidate": totals["C_total"] / n_total if n_total else 0.0,
        "canonical_baseline_work_same_model": baseline,
        "CCF_vs_same_model_baseline": baseline / totals["C_total"] if totals["C_total"] else 0.0,
        "accounting_identity_holds": totals["C_total"] == sum(value for key, value in totals.items() if key != "C_total"),
        "scope_note": "Discovery experiment includes residual trace extraction and complete reconstructed SHA-256d continuation; it does not evaluate whether transforming the basis is cheaper than direct candidate processing.",
    }


def rank_growth_summary(cases: list[dict[str, Any]]) -> dict[str, Any]:
    import math
    xs = [math.log(case["N"]) for case in cases]
    ys = [math.log(max(1, case["basis_rank"])) for case in cases]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    denominator = sum((x - mean_x) ** 2 for x in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denominator if denominator else 0.0
    intercept = mean_y - slope * mean_x
    residuals = [y - (intercept + slope * x) for x, y in zip(xs, ys)]
    return {
        "method": "ordinary least-squares fit of log(rank) against log(N), descriptive finite-range statistic",
        "alpha_rank": slope,
        "intercept_log": intercept,
        "residuals_log": residuals,
        "N_values": [case["N"] for case in cases],
        "ranks": [case["basis_rank"] for case in cases],
        "interpretation": "Observed rank grows sublinearly over these tested sizes, but the residual dimension is fixed at 64 bits, so the finite-range slope is not evidence of reduced candidate computation or an asymptotic complexity result.",
    }
