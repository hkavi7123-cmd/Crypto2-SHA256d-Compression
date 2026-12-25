"""Stage 45 Part 2: basis transformation and carry-divergence probes."""

from __future__ import annotations

import json
import os
import struct
from collections import Counter
from typing import Any

from research.stage45.basis_discovery.residual_basis_discovery import (
    REQUIRED_N_VALUES,
    generate_residual_family,
    residual_to_int,
)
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
)
from research.stage44.stage44_differential_transition import sha256_single_round
from stage13.src.baseline.baseline_sha256d import sha256d_reference

WORD_MASK = MASK32
SHA_SCHEDULE_OPS = 48 * 14
SHA_ROUND_OPS = 64 * 26
SHA_FEEDFORWARD_OPS = 8
SHA_COMPRESSION_OPS = SHA_SCHEDULE_OPS + SHA_ROUND_OPS + SHA_FEEDFORWARD_OPS
CANONICAL_SHA256D_OPS = 3 * SHA_COMPRESSION_OPS
PART1_RESULTS_PATH = os.path.join(os.path.dirname(__file__), "..", "stage45_basis_discovery_results.json")


def state_xor(left: tuple[int, ...] | list[int], right: tuple[int, ...] | list[int]) -> tuple[int, ...]:
    return tuple((a ^ b) & WORD_MASK for a, b in zip(left, right))


def carry_mask(a: int, b: int) -> int:
    total = (a + b) & WORD_MASK
    return ((a ^ b ^ total) >> 1) & WORD_MASK


def carry_chain_span(a: int, b: int) -> tuple[int, int]:
    """Return longest contiguous run of actual carry-out bits and checks."""
    remaining = carry_mask(a, b)
    longest = 0
    checks = 0
    while remaining:
        remaining &= (remaining << 1) & MASK32
        longest += 1
        checks += 1
    return longest, checks


def round_addition_inputs(state: tuple[int, ...], message_word: int, round_index: int) -> list[tuple[str, int, int]]:
    a, b, c, d, e, f, g, h = state
    sig1 = Sigma1(e)
    ch = Ch(e, f, g)
    t1a = (h + sig1) & WORD_MASK
    t1b = (t1a + ch) & WORD_MASK
    t1c = (t1b + K[round_index]) & WORD_MASK
    t1 = (t1c + message_word) & WORD_MASK
    sig0 = Sigma0(a)
    maj = Maj(a, b, c)
    t2 = (sig0 + maj) & WORD_MASK
    return [
        ("T1_h_sig1", h, sig1),
        ("T1_plus_Ch", t1a, ch),
        ("T1_plus_K", t1b, K[round_index]),
        ("T1_plus_W", t1c, message_word),
        ("T2_sig0_maj", sig0, maj),
        ("new_a_T1_T2", t1, t2),
        ("new_e_d_T1", d, t1),
    ]


def _load_part1_summary(path: str = PART1_RESULTS_PATH) -> dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def build_part1_basis_snapshots(
    header76: bytes,
    part1_path: str = PART1_RESULTS_PATH,
    n_values: list[int] | None = None,
) -> tuple[dict[str, Any], dict[int, dict[str, Any]]]:
    """Replay Part 1 residual extraction and materialize its omitted basis data."""
    summary = _load_part1_summary(part1_path)
    part1_cases = {case["N"]: case for case in summary["benchmark_cases"]}
    if n_values is None:
        n_values = REQUIRED_N_VALUES
    snapshots = {}
    generated = {}
    for count in n_values:
        if count not in part1_cases:
            raise ValueError(f"Part 1 result is missing N={count}")
        family = generate_residual_family(header76, count)
        replay_meter: dict[str, int] = {}
        replay_mismatches = 0
        for candidate in family["candidates"]:
            replay = trace_candidate(header76, candidate["nonce"], family["midstate"], replay_meter)
            replay_mismatches += int(replay["digest"] != candidate["trace_digest"])
            replay_mismatches += int(tuple(replay["schedule_chunk2"]) != tuple(candidate["schedule"]))
            candidate["trace"] = struct.pack(">520I", *(word for row in replay["trace_chunk2"] for word in row))
        family["part2_trace_replay_work"] = replay_meter.get("transition_processing", 0)
        family["part2_trace_replay_mismatches"] = replay_mismatches
        if replay_mismatches:
            raise ValueError(f"Part 1 trace replay mismatch at N={count}")
        residuals = [residual_to_int(item["residual"]) for item in family["candidates"]]
        base = residuals[0]
        corrections = [value ^ base for value in residuals]
        basis_result = gf2_basis(corrections)
        part1 = part1_cases[count]
        correction_terms = [value.bit_count() for value in basis_result["coordinates"]]
        if len(basis_result["basis"]) != part1["basis_rank"]:
            raise ValueError(f"Rebuilt Part 1 basis rank mismatch at N={count}")
        if len(set(corrections)) != part1["unique_candidate_corrections"]:
            raise ValueError(f"Rebuilt Part 1 correction count mismatch at N={count}")
        if max(correction_terms, default=0) != part1["maximum_coefficient_terms_per_candidate"]:
            raise ValueError(f"Rebuilt Part 1 coefficient maximum mismatch at N={count}")
        if any(decode_coordinates(basis_result["basis"], coordinate) != correction for coordinate, correction in zip(basis_result["coordinates"], corrections)):
            raise AssertionError(f"Part 1 basis does not reconstruct corrections at N={count}")
        snapshots[count] = {
            "N": count,
            "base_residual_hex": f"{base:016x}",
            "basis_vectors_hex": [f"{value:016x}" for value in basis_result["basis"]],
            "coefficient_hex": [f"{value:x}" for value in basis_result["coordinates"]],
            "basis_rank": len(basis_result["basis"]),
            "unique_corrections": len(set(corrections)),
            "basis_replay_matches_part1_summary": True,
        }
        generated[count] = {
            "family": family,
            "residuals": residuals,
            "corrections": corrections,
            "basis": basis_result["basis"],
            "coefficients": basis_result["coordinates"],
            "basis_work": basis_result,
        }
    return {"source": "Part 1 deterministic residual generator and summary artifact", "cases": snapshots}, generated


def _embed_residual_basis(value: int) -> tuple[int, ...]:
    a3 = value & WORD_MASK
    e3 = (value >> 32) & WORD_MASK
    return (a3, 0, 0, 0, e3, 0, 0, 0)


def _state_at(candidate: dict[str, Any], trace_index: int) -> tuple[int, ...]:
    return struct.unpack_from(">8I", candidate["trace"], trace_index * 32)


def run_case(count: int, generated: dict[str, Any]) -> dict[str, Any]:
    family = generated["family"]
    candidates = family["candidates"]
    basis = generated["basis"]
    coefficients = generated["coefficients"]
    rank = len(basis)
    base_state = _state_at(candidates[0], 4)
    basis_deltas = [_embed_residual_basis(value) for value in basis]
    all_rounds = []
    operation_counts = {
        "C_basis_transform": 0,
        "C_shared_rounds": 0,
        "C_candidate_correction": family["operation_counts"]["transition_processing"] + family["part2_trace_replay_work"],
        "C_carry_handling": 0,
        "C_reconstruction": 0,
        "C_verification": 0,
        "C_oracle": 0,
    }
    shared_six = candidates[0]["shared_six"]
    shared_six_mismatches = sum(candidate["shared_six"] != shared_six for candidate in candidates)
    exact_reconstruction_mismatches = 0
    reconstructed_final_states: list[tuple[int, ...] | None] = [None] * count

    for round_index in range(4, 64):
        base_input = base_state
        base_schedule_word = candidates[0]["schedule"][round_index]
        base_output = tuple(sha256_single_round(list(base_input), base_schedule_word, round_index))
        operation_counts["C_shared_rounds"] += 26

        transformed_basis = []
        for basis_delta in basis_deltas:
            perturbed_input = state_xor(base_input, basis_delta)
            perturbed_output = tuple(sha256_single_round(list(perturbed_input), base_schedule_word, round_index))
            transformed_basis.append(state_xor(perturbed_output, base_output))
            operation_counts["C_basis_transform"] += 26 + 16

        carry_sites: list[set[int]] = [set() for _ in range(7)]
        carry_input_sites: list[set[tuple[int, int]]] = [set() for _ in range(7)]
        carry_chain_lengths: list[list[int]] = [[] for _ in range(7)]
        actual_state_frequencies: Counter[tuple[int, ...]] = Counter()
        actual_output_frequencies: Counter[tuple[int, ...]] = Counter()
        distinct_message_words: set[int] = set()
        shared_intermediates: dict[str, set[int]] = {
            key: set() for key in ("Sigma0", "Sigma1", "Ch", "Maj", "T1", "T2")
        }
        xor_hw_in: list[int] = []
        xor_hw_out: list[int] = []
        predicted_mismatches = 0
        correction_word_count = 0
        correction_bit_count = 0
        coefficients_applied = 0

        for candidate_index, candidate in enumerate(candidates):
            actual_input = _state_at(candidate, round_index)
            actual_output = _state_at(candidate, round_index + 1)
            message_word = candidate["schedule"][round_index]
            actual_in_delta = state_xor(actual_input, base_input)
            actual_out_delta = state_xor(actual_output, base_output)
            xor_hw_in.append(sum(value.bit_count() for value in actual_in_delta))
            xor_hw_out.append(sum(value.bit_count() for value in actual_out_delta))
            actual_state_frequencies[actual_input] += 1
            actual_output_frequencies[actual_output] += 1
            distinct_message_words.add(message_word)

            predicted_output = list(base_output)
            coefficient = coefficients[candidate_index]
            selected = coefficient
            while selected:
                lowest = selected & -selected
                basis_index = lowest.bit_length() - 1
                predicted_output = [a ^ b for a, b in zip(predicted_output, transformed_basis[basis_index])]
                selected ^= lowest
                coefficients_applied += 1
                operation_counts["C_reconstruction"] += 8
            predicted_output_tuple = tuple(predicted_output)
            correction = state_xor(actual_output, predicted_output_tuple)
            changed_words = sum(value != 0 for value in correction)
            correction_word_count += changed_words
            correction_bit_count += sum(value.bit_count() for value in correction)
            operation_counts["C_candidate_correction"] += 8 + changed_words
            predicted_mismatches += int(predicted_output_tuple != actual_output)
            operation_counts["C_verification"] += 8
            reconstructed_output = state_xor(predicted_output_tuple, correction)
            exact_reconstruction_mismatches += int(reconstructed_output != actual_output)
            if round_index == 63:
                reconstructed_final_states[candidate_index] = reconstructed_output

            for name, left, right in round_addition_inputs(actual_input, message_word, round_index):
                # Intermediate signatures and seven carry-site sets are tracked separately.
                mask = carry_mask(left, right)
                index = ("T1_h_sig1", "T1_plus_Ch", "T1_plus_K", "T1_plus_W", "T2_sig0_maj", "new_a_T1_T2", "new_e_d_T1").index(name)
                carry_sites[index].add(mask)
                carry_input_sites[index].add((left, right))
                chain, checks = carry_chain_span(left, right)
                carry_chain_lengths[index].append(chain)
                operation_counts["C_carry_handling"] += 5 + checks
            a, b, c, d, e, f, g, h = actual_input
            sig0 = Sigma0(a)
            sig1 = Sigma1(e)
            ch_value = Ch(e, f, g)
            maj_value = Maj(a, b, c)
            t1 = (h + sig1 + ch_value + K[round_index] + message_word) & WORD_MASK
            t2 = (sig0 + maj_value) & WORD_MASK
            shared_intermediates["Sigma0"].add(sig0)
            shared_intermediates["Sigma1"].add(sig1)
            shared_intermediates["Ch"].add(ch_value)
            shared_intermediates["Maj"].add(maj_value)
            shared_intermediates["T1"].add(t1)
            shared_intermediates["T2"].add(t2)

        all_rounds.append({
            "round": round_index,
            "basis_rank_in": len(basis_deltas),
            "message_word_distinct_count": len(distinct_message_words),
            "mean_input_xor_hamming_weight": sum(xor_hw_in) / count,
            "max_input_xor_hamming_weight": max(xor_hw_in, default=0),
            "mean_output_xor_hamming_weight": sum(xor_hw_out) / count,
            "max_output_xor_hamming_weight": max(xor_hw_out, default=0),
            "distinct_actual_input_states": len(actual_state_frequencies),
            "shared_actual_input_state_values": sum(amount for amount in actual_state_frequencies.values() if amount > 1),
            "shared_actual_output_state_values": sum(amount for amount in actual_output_frequencies.values() if amount > 1),
            "distinct_shared_intermediates": {name: len(values) for name, values in shared_intermediates.items()},
            "shared_intermediate_reuse_slots": {name: count - len(values) for name, values in shared_intermediates.items()},
            "basis_prediction_mismatch_candidates": predicted_mismatches,
            "basis_prediction_exact_fraction": (count - predicted_mismatches) / count,
            "average_correction_changed_words": correction_word_count / count,
            "average_correction_changed_bits": correction_bit_count / count,
            "coefficient_applications": coefficients_applied,
            "carry_sites": [
                {
                    "site": name,
                    "distinct_carry_patterns": len(carry_sites[index]),
                    "distinct_addition_inputs": len(carry_input_sites[index]),
                    "mean_carry_chain_span": sum(carry_chain_lengths[index]) / count,
                    "maximum_carry_chain_span": max(carry_chain_lengths[index], default=0),
                }
                for index, name in enumerate(("T1_h_sig1", "T1_plus_Ch", "T1_plus_K", "T1_plus_W", "T2_sig0_maj", "new_a_T1_T2", "new_e_d_T1"))
            ],
        })
        basis_deltas = transformed_basis
        base_state = base_output

    final_digest_mismatches = 0
    final_fp = 0
    final_fn = 0
    final_state_reconstruction_mismatches = 0
    for candidate_index, candidate in enumerate(candidates):
        final_round_state = reconstructed_final_states[candidate_index]
        if final_round_state is None:
            raise AssertionError("Part 2 did not reconstruct the final round state")
        midstate = family["midstate"]
        first_hash_state = [(midstate[index] + final_round_state[index]) & WORD_MASK for index in range(8)]
        first_digest = b"".join(struct.pack(">I", word) for word in first_hash_state)
        second_block = bytearray(64)
        second_block[:32] = first_digest
        second_block[32] = 0x80
        struct.pack_into(">Q", second_block, 56, 256)
        second_words = list(struct.unpack(">16I", bytes(second_block)))
        final_hash_state, _, _ = sha256_compress_with_trace(IV, second_words)
        reconstructed_digest = b"".join(struct.pack(">I", word) for word in final_hash_state)
        canonical = sha256d_reference(candidate["header"])
        final_digest_mismatches += int(reconstructed_digest != canonical)
        final_fp += sum((actual & (~expected & 0xFF)).bit_count() for actual, expected in zip(reconstructed_digest, canonical))
        final_fn += sum((expected & (~actual & 0xFF)).bit_count() for actual, expected in zip(reconstructed_digest, canonical))
        final_state_reconstruction_mismatches += int(reconstructed_digest != candidate["trace_digest"])
        operation_counts["C_verification"] += 32 + 1
        operation_counts["C_oracle"] += CANONICAL_SHA256D_OPS
        operation_counts["C_reconstruction"] += 8 + SHA_COMPRESSION_OPS

    operation_counts["C_total"] = sum(operation_counts.values())
    exactness = {
        "basis_prediction_is_exact_through_all_rounds": all(row["basis_prediction_mismatch_candidates"] == 0 for row in all_rounds),
        "exact_candidate_correction_reconstruction": exact_reconstruction_mismatches == 0,
            "round_state_reconstruction_mismatches": exact_reconstruction_mismatches,
        "final_state_reconstruction_mismatches": final_state_reconstruction_mismatches,
        "digest_mismatches": final_digest_mismatches,
        "FP": final_fp,
        "FN": final_fn,
        "exact": exact_reconstruction_mismatches == 0 and final_state_reconstruction_mismatches == 0 and final_digest_mismatches == final_fp == final_fn == 0,
        "oracle": "stage13.src.baseline.baseline_sha256d.sha256d_reference",
    }
    baseline = count * CANONICAL_SHA256D_OPS
    return {
        "N": count,
        "part1_basis_rank": rank,
        "part1_unique_corrections": len(set(generated["corrections"])),
        "part1_basis_rebuilt_and_summary_validated": True,
        "rounds": all_rounds,
        "exactness": exactness,
        "operation_counts": operation_counts,
        "C_per_candidate": operation_counts["C_total"] / count,
        "same_model_canonical_baseline": baseline,
        "CCF_vs_same_model_baseline": baseline / operation_counts["C_total"] if operation_counts["C_total"] else 0.0,
        "candidate_specific_correction_words_total": sum(row["average_correction_changed_words"] * count for row in all_rounds),
        "candidate_specific_correction_bits_total": sum(row["average_correction_changed_bits"] * count for row in all_rounds),
    }


def run_part2(header76: bytes, output_dir: str, part1_path: str = PART1_RESULTS_PATH) -> dict[str, Any]:
    os.makedirs(output_dir, exist_ok=True)
    part1_basis, generated_by_n = build_part1_basis_snapshots(header76, part1_path)
    basis_file = os.path.join(output_dir, "stage45_part1_basis_replay.json")
    with open(basis_file, "w", encoding="utf-8") as handle:
        json.dump(part1_basis, handle, indent=2)
    # Reload the exact vectors and coefficients from the serialized Part 1 replay snapshot.
    with open(basis_file, encoding="utf-8") as handle:
        loaded_basis = json.load(handle)
    for count in REQUIRED_N_VALUES:
        snapshot = loaded_basis["cases"][str(count)]
        replayed = generated_by_n[count]
        if [int(value, 16) for value in snapshot["basis_vectors_hex"]] != replayed["basis"]:
            raise AssertionError(f"serialized basis reload mismatch at N={count}")
        if [int(value, 16) for value in snapshot["coefficient_hex"]] != replayed["coefficients"]:
            raise AssertionError(f"serialized coefficient reload mismatch at N={count}")

    cases = [run_case(count, generated_by_n[count]) for count in REQUIRED_N_VALUES]
    totals = {key: sum(case["operation_counts"][key] for case in cases) for key in cases[0]["operation_counts"] if key != "C_total"}
    totals["C_total"] = sum(totals.values())
    candidates_total = sum(case["N"] for case in cases)
    baseline_total = sum(case["same_model_canonical_baseline"] for case in cases)
    exactness = {
        "tested_candidates": candidates_total,
        "digest_mismatches": sum(case["exactness"]["digest_mismatches"] for case in cases),
        "FP": sum(case["exactness"]["FP"] for case in cases),
        "FN": sum(case["exactness"]["FN"] for case in cases),
        "basis_prediction_exact_all_rounds": all(case["exactness"]["basis_prediction_is_exact_through_all_rounds"] for case in cases),
        "round_state_reconstruction_mismatches": sum(case["exactness"]["round_state_reconstruction_mismatches"] for case in cases),
        "final_state_reconstruction_mismatches": sum(case["exactness"]["final_state_reconstruction_mismatches"] for case in cases),
    }
    exactness["exact"] = all(exactness[key] == 0 for key in (
        "digest_mismatches", "FP", "FN", "round_state_reconstruction_mismatches",
        "final_state_reconstruction_mismatches",
    ))
    fit_x = [float(case["N"]) for case in cases]
    fit_y = [float(case["operation_counts"]["C_total"]) for case in cases]
    import math
    log_x = [math.log(value) for value in fit_x]
    log_y = [math.log(value) for value in fit_y]
    mean_x = sum(log_x) / len(log_x)
    mean_y = sum(log_y) / len(log_y)
    denom = sum((value - mean_x) ** 2 for value in log_x)
    alpha = sum((x - mean_x) * (y - mean_y) for x, y in zip(log_x, log_y)) / denom if denom else 0.0
    intercept = mean_y - alpha * mean_x
    log_residuals = [y - (intercept + alpha * x) for x, y in zip(log_x, log_y)]
    work_mean = sum(fit_y) / len(fit_y)
    work_denom = sum((value - work_mean) ** 2 for value in fit_y)
    predicted = [math.exp(intercept + alpha * x) for x in log_x]
    work_rmse = math.sqrt(sum((actual - estimate) ** 2 for actual, estimate in zip(fit_y, predicted)) / len(fit_y))
    work_r2 = 1.0 - sum((actual - estimate) ** 2 for actual, estimate in zip(fit_y, predicted)) / work_denom if work_denom else 1.0
    scaling = {
        "model": "C_total(N) = a*N^alpha, fit in log-log space",
        "method": "ordinary least squares of ln(C_total) against ln(N); residuals and R2 also reported in original work units",
        "alpha": alpha,
        "log_intercept": intercept,
        "log_residuals": log_residuals,
        "work_unit_rmse": work_rmse,
        "work_unit_r_squared": work_r2,
        "total_work_by_N": fit_y,
        "classification": "linear" if abs(alpha - 1.0) < 0.05 else "sublinear" if alpha < 1.0 else "superlinear",
        "caveat": "Single deterministic workload curve; classification is empirical over the specified finite N range.",
    }
    return {
        "stage": "STAGE 45 PART 2 - BASIS TRANSFORMATION AND CARRY DIVERGENCE",
        "part1_results_path": os.path.relpath(part1_path, os.path.dirname(output_dir)),
        "part1_basis_vectors_serialized": True,
        "basis_replay_snapshot": os.path.basename(basis_file),
        "benchmark_cases": cases,
        "aggregate_operation_counts": totals,
        "aggregate_C_total": totals["C_total"],
        "aggregate_C_per_candidate": totals["C_total"] / candidates_total,
        "same_model_canonical_baseline": baseline_total,
        "aggregate_CCF": baseline_total / totals["C_total"] if totals["C_total"] else 0.0,
        "aggregate_exactness": exactness,
        "scaling": scaling,
        "interpretation": "Basis predictions are diagnostic only. Exact candidate corrections are retained/applied, and their direct trace plus the independent canonical oracle are charged. No computational-compression claim follows from representation rank or state sharing.",
    }
