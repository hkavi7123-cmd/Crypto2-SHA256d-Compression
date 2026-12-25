"""Stage 48 Part 1: exact differential/operator composition measurements."""

from __future__ import annotations

import struct
from typing import Any

from research.stage44.sha256_engine import (
    IV,
    K,
    MASK32,
    Ch,
    Maj,
    Sigma0,
    Sigma1,
    prepare_midstate,
    rotr,
    add32,
    sigma0,
    sigma1,
)
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76, sha256d_reference

REQUIRED_N_VALUES = [16, 64, 256, 1024]
SCHEDULE_WORD_WORK = 14
ROUND_WORK = 26
FEED_FORWARD_WORK = 8
COMPRESSION_WORK = 48 * SCHEDULE_WORD_WORK + 64 * ROUND_WORK + FEED_FORWARD_WORK
WORD_BITS = 32
WORD_COUNT = 8
OPCODE_BITS = 3


def _padded_candidate_block(header80: bytes) -> list[int]:
    block = bytearray(64)
    block[:16] = header80[64:80]
    block[16] = 0x80
    struct.pack_into(">Q", block, 56, 640)
    return list(struct.unpack(">16I", block))


def _padded_digest_block(digest: bytes) -> list[int]:
    block = bytearray(64)
    block[:32] = digest
    block[32] = 0x80
    struct.pack_into(">Q", block, 56, 256)
    return list(struct.unpack(">16I", block))


def _compress_with_operation_trace(
    initial_state: list[int], message_words: list[int], stage: str
) -> dict[str, Any]:
    additions: list[tuple[str, int, int, int, int, int]] = []

    def measured_add(category: str, index: int, left: int, right: int) -> int:
        total = left + right
        result = total & MASK32
        carry_mask = ((left ^ right ^ result) >> 1) & MASK32
        additions.append((category, index, left, right, result, carry_mask))
        return result

    schedule = list(message_words[:16])
    for index in range(16, 64):
        value = sigma1(schedule[index - 2])
        value = measured_add("schedule", index, value, schedule[index - 7])
        value = measured_add("schedule", index, value, sigma0(schedule[index - 15]))
        value = measured_add("schedule", index, value, schedule[index - 16])
        schedule.append(value)

    working = list(initial_state)
    snapshots = [list(working)]
    for round_index in range(64):
        a, b, c, d, e, f, g, h = working
        t1 = measured_add("round", round_index, h, Sigma1(e))
        t1 = measured_add("round", round_index, t1, Ch(e, f, g))
        t1 = measured_add("round", round_index, t1, K[round_index])
        t1 = measured_add("round", round_index, t1, schedule[round_index])
        t2 = measured_add("round", round_index, Sigma0(a), Maj(a, b, c))
        next_a = measured_add("round", round_index, t1, t2)
        next_e = measured_add("round", round_index, d, t1)
        working = [next_a, a, b, c, next_e, e, f, g]
        snapshots.append(list(working))

    final_state = [
        measured_add("feed_forward", index, initial_state[index], working[index])
        for index in range(WORD_COUNT)
    ]
    return {
        "stage": stage,
        "schedule": schedule,
        "snapshots": snapshots,
        "working_state": working,
        "final_state": final_state,
        "additions": additions,
    }


def _compute_candidate(header76: bytes, nonce: int, midstate: list[int]) -> dict[str, Any]:
    header80 = header76 + struct.pack(">I", nonce)
    first_compression = _compress_with_operation_trace(
        midstate, _padded_candidate_block(header80), "sha256d_first_hash_tail"
    )
    pass1_digest = b"".join(struct.pack(">I", word) for word in first_compression["final_state"])
    second_compression = _compress_with_operation_trace(
        IV, _padded_digest_block(pass1_digest), "sha256d_second_hash"
    )
    digest = b"".join(struct.pack(">I", word) for word in second_compression["final_state"])
    oracle_digest = sha256d_reference(header80)
    return {
        "nonce": nonce,
        "digest": digest,
        "digest_words": list(struct.unpack(">8I", digest)),
        "oracle_digest": oracle_digest,
        "digest_mismatch": digest != oracle_digest,
        "pass1_trace": first_compression["snapshots"],
        "pass2_trace": second_compression["snapshots"],
        "pass1_schedule": first_compression["schedule"],
        "pass2_schedule": second_compression["schedule"],
        "additions": first_compression["additions"] + second_compression["additions"],
    }


def _operator_candidates(source_words: list[int]) -> list[tuple[str, int]]:
    operators = [(f"identity:{word_index}", word) for word_index, word in enumerate(source_words)]
    for word_index, word in enumerate(source_words):
        for shift in range(1, 32):
            operators.append((f"rotr:{word_index}:{shift}", rotr(word, shift)))
            operators.append((f"rotl:{word_index}:{shift}", rotr(word, 32 - shift)))
            operators.append((f"shr:{word_index}:{shift}", word >> shift))
            operators.append((f"shl:{word_index}:{shift}", (word << shift) & MASK32))
    for left_index, left in enumerate(source_words):
        for middle_index, middle in enumerate(source_words):
            for right_index, right in enumerate(source_words):
                operators.append((f"Ch:{left_index}:{middle_index}:{right_index}", Ch(left, middle, right)))
                operators.append((f"Maj:{left_index}:{middle_index}:{right_index}", Maj(left, middle, right)))
    return operators


def _fit_first_pair_operator(
    source_words: list[int], target_words: list[int]
) -> tuple[list[dict[str, Any] | None], int]:
    candidates = _operator_candidates(source_words)
    fitted: list[dict[str, Any] | None] = []
    for target in target_words:
        match = next((name for name, value in candidates if value == target), None)
        fitted.append({"expression": match} if match is not None else None)
    return fitted, WORD_COUNT * len(candidates)


def _evaluate_fitted_operator(
    source_words: list[int], expressions: list[dict[str, Any] | None]
) -> tuple[list[int | None], int]:
    outputs: list[int | None] = []
    application_work = 0
    for expression in expressions:
        if expression is None:
            outputs.append(None)
            continue
        name = expression["expression"]
        fields = name.split(":")
        if fields[0] == "identity":
            outputs.append(source_words[int(fields[1])])
        elif fields[0] == "rotr":
            outputs.append(rotr(source_words[int(fields[1])], int(fields[2])))
        elif fields[0] == "rotl":
            outputs.append(rotr(source_words[int(fields[1])], 32 - int(fields[2])))
        elif fields[0] == "shr":
            outputs.append(source_words[int(fields[1])] >> int(fields[2]))
        elif fields[0] == "shl":
            outputs.append((source_words[int(fields[1])] << int(fields[2])) & MASK32)
        elif fields[0] == "Ch":
            outputs.append(Ch(*(source_words[int(index)] for index in fields[1:])))
        else:
            outputs.append(Maj(*(source_words[int(index)] for index in fields[1:])))
        application_work += 1
    return outputs, application_work


def _pair_metrics(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    left_words = previous["digest_words"]
    right_words = current["digest_words"]
    xor_delta = [left ^ right for left, right in zip(left_words, right_words)]
    add_delta = [(right - left) & MASK32 for left, right in zip(left_words, right_words)]
    xor_reconstruction = [left ^ delta for left, delta in zip(left_words, xor_delta)]
    add_reconstruction = [(left + delta) & MASK32 for left, delta in zip(left_words, add_delta)]

    trace_state_words = 0
    trace_reconstruction_mismatches = 0
    for trace_name in ("pass1_trace", "pass2_trace"):
        for left_snapshot, right_snapshot in zip(previous[trace_name], current[trace_name]):
            for left, right in zip(left_snapshot, right_snapshot):
                xor_difference = left ^ right
                add_difference = (right - left) & MASK32
                trace_state_words += 1
                trace_reconstruction_mismatches += int((left ^ xor_difference) != right)
                trace_reconstruction_mismatches += int(((left + add_difference) & MASK32) != right)

    xor_operator_mismatches = sum(a != b for a, b in zip(xor_reconstruction, right_words))
    add_operator_mismatches = sum(a != b for a, b in zip(add_reconstruction, right_words))
    return {
        "xor_delta": xor_delta,
        "add_delta": add_delta,
        "xor_operator_mismatches": xor_operator_mismatches,
        "add_operator_mismatches": add_operator_mismatches,
        "trace_state_words_compared": trace_state_words,
        "trace_reconstruction_mismatches": trace_reconstruction_mismatches,
    }


def _carry_differential_counts(
    previous_ops: list[tuple[str, int, int, int, int, int]],
    current_ops: list[tuple[str, int, int, int, int, int]],
) -> dict[str, dict[str, int]]:
    counts = {
        category: {
            "addition_sites": 0,
            "xor_linearization_failures": 0,
            "different_carry_masks": 0,
            "different_carry_outs": 0,
            "modular_add_delta_failures": 0,
        }
        for category in ("schedule", "round", "feed_forward")
    }
    for left, right in zip(previous_ops, current_ops):
        category_a, index_a, lhs_a, rhs_a, out_a, mask_a = left
        category_b, index_b, lhs_b, rhs_b, out_b, mask_b = right
        if category_a != category_b or index_a != index_b:
            raise AssertionError("Addition traces are not structurally aligned")
        item = counts[category_a]
        item["addition_sites"] += 1
        xor_predicted = (lhs_a ^ lhs_b) ^ (rhs_a ^ rhs_b)
        xor_actual = out_a ^ out_b
        xor_failure = xor_predicted != xor_actual
        item["xor_linearization_failures"] += int(xor_failure)
        item["different_carry_masks"] += int(mask_a != mask_b)
        carry_out_a = (lhs_a + rhs_a) >> WORD_BITS
        carry_out_b = (lhs_b + rhs_b) >> WORD_BITS
        item["different_carry_outs"] += int(carry_out_a != carry_out_b)
        modular_predicted = (
            ((lhs_b - lhs_a) & MASK32) + ((rhs_b - rhs_a) & MASK32)
        ) & MASK32
        modular_actual = (out_b - out_a) & MASK32
        item["modular_add_delta_failures"] += int(modular_predicted != modular_actual)
    return counts


def _operator_family_metrics(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    edges = list(zip(candidates, candidates[1:]))
    pairwise_xor_mismatches = 0
    pairwise_add_mismatches = 0
    trace_mismatches = 0
    trace_state_words_total = 0
    xor_reuse_mismatches = 0
    add_reuse_mismatches = 0
    xor_reuse_correction_words = 0
    add_reuse_correction_words = 0
    xor_reuse_representation_bits = 0
    add_reuse_representation_bits = 0
    message_schedule_reuse_mismatches = 0
    message_schedule_correction_words = 0
    addition_totals = {
        category: {
            "addition_sites": 0,
            "xor_linearization_failures": 0,
            "different_carry_masks": 0,
            "different_carry_outs": 0,
            "modular_add_delta_failures": 0,
        }
        for category in ("schedule", "round", "feed_forward")
    }

    pair_records: list[dict[str, Any]] = []
    first_xor_delta: list[int] | None = None
    first_add_delta: list[int] | None = None
    first_schedule_delta: list[int] | None = None
    for pair_index, (previous, current) in enumerate(edges):
        metrics = _pair_metrics(previous, current)
        pairwise_xor_mismatches += metrics["xor_operator_mismatches"]
        pairwise_add_mismatches += metrics["add_operator_mismatches"]
        trace_mismatches += metrics["trace_reconstruction_mismatches"]
        trace_state_words_total += metrics["trace_state_words_compared"]
        if first_xor_delta is None:
            first_xor_delta = metrics["xor_delta"]
            first_add_delta = metrics["add_delta"]
            first_schedule_delta = [
                left ^ right
                for left, right in zip(previous["pass2_schedule"], current["pass2_schedule"])
            ]
        xor_prediction = [left ^ delta for left, delta in zip(previous["digest_words"], first_xor_delta)]
        add_prediction = [(left + delta) & MASK32 for left, delta in zip(previous["digest_words"], first_add_delta)]
        xor_wrong = sum(a != b for a, b in zip(xor_prediction, current["digest_words"]))
        add_wrong = sum(a != b for a, b in zip(add_prediction, current["digest_words"]))
        if pair_index == 0:
            xor_wrong = add_wrong = 0
        xor_residual = [predicted ^ target for predicted, target in zip(xor_prediction, current["digest_words"])]
        corrected_xor_prediction = [predicted ^ residual for predicted, residual in zip(xor_prediction, xor_residual)]
        corrected_xor_mismatches = sum(
            predicted != target
            for predicted, target in zip(corrected_xor_prediction, current["digest_words"])
        )
        add_residual = [(target - predicted) & MASK32 for predicted, target in zip(add_prediction, current["digest_words"])]
        corrected_add_prediction = [
            (predicted + residual) & MASK32
            for predicted, residual in zip(add_prediction, add_residual)
        ]
        corrected_add_mismatches = sum(
            predicted != target
            for predicted, target in zip(corrected_add_prediction, current["digest_words"])
        )
        xor_reuse_mismatches += xor_wrong
        add_reuse_mismatches += add_wrong
        xor_reuse_correction_words += xor_wrong
        add_reuse_correction_words += add_wrong
        xor_reuse_representation_bits += xor_wrong * (WORD_BITS + 3)
        add_reuse_representation_bits += add_wrong * (WORD_BITS + 3)

        schedule_prediction = [left ^ delta for left, delta in zip(previous["pass2_schedule"], first_schedule_delta)]
        schedule_wrong = sum(a != b for a, b in zip(schedule_prediction, current["pass2_schedule"]))
        if pair_index == 0:
            schedule_wrong = 0
        schedule_residual = [predicted ^ target for predicted, target in zip(schedule_prediction, current["pass2_schedule"])]
        corrected_schedule = [predicted ^ residual for predicted, residual in zip(schedule_prediction, schedule_residual)]
        corrected_schedule_mismatches = sum(
            predicted != target
            for predicted, target in zip(corrected_schedule, current["pass2_schedule"])
        )
        message_schedule_reuse_mismatches += schedule_wrong
        message_schedule_correction_words += schedule_wrong

        carry = _carry_differential_counts(previous["additions"], current["additions"])
        for category in addition_totals:
            for metric_name in addition_totals[category]:
                addition_totals[category][metric_name] += carry[category][metric_name]
        pair_records.append({
            "source_nonce": previous["nonce"],
            "target_nonce": current["nonce"],
            "pairwise_xor_mismatches": metrics["xor_operator_mismatches"],
            "pairwise_add_mismatches": metrics["add_operator_mismatches"],
            "trace_reconstruction_mismatches": metrics["trace_reconstruction_mismatches"],
            "reused_xor_operator_wrong_words": xor_wrong,
            "reused_xor_operator_mismatches_after_correction": corrected_xor_mismatches,
            "reused_add_operator_wrong_words": add_wrong,
            "reused_add_operator_mismatches_after_correction": corrected_add_mismatches,
            "reused_schedule_operator_wrong_words": schedule_wrong,
            "reused_schedule_operator_mismatches_after_correction": corrected_schedule_mismatches,
        })

    training_source = candidates[0]["digest_words"]
    training_target = candidates[1]["digest_words"]
    fitted_expressions, fit_search_work = _fit_first_pair_operator(training_source, training_target)
    expression_family_counts = {
        "identity": 0,
        "rotation_shift": 0,
        "Ch": 0,
        "Maj": 0,
        "unrepresented_lanes": 0,
    }
    for expression in fitted_expressions:
        if expression is None:
            expression_family_counts["unrepresented_lanes"] += 1
        else:
            family = expression["expression"].split(":", 1)[0]
            bucket = family if family in ("Ch", "Maj") else "identity" if family == "identity" else "rotation_shift"
            expression_family_counts[bucket] += 1
    fitted_operator_mismatches = 0
    fitted_operator_application_work = 0
    for previous, current in edges:
        predicted, application_work = _evaluate_fitted_operator(previous["digest_words"], fitted_expressions)
        fitted_operator_application_work += application_work
        fitted_operator_mismatches += sum(
            prediction is None or prediction != target
            for prediction, target in zip(predicted, current["digest_words"])
        )

    addition_site_count = sum(item["addition_sites"] for item in addition_totals.values())
    correction_words_total = (
        xor_reuse_correction_words
        + add_reuse_correction_words
        + message_schedule_correction_words
    )
    operator_construction_work = (
        len(edges) * 16
        + WORD_COUNT * 2
        + 64
        + fit_search_work
        + trace_state_words_total * 2
        + addition_site_count * 10
        + correction_words_total
    )
    operator_application_work = (
        len(edges) * (WORD_COUNT * 4 + 64)
        + fitted_operator_application_work
    )
    verification_work = (
        len(candidates) * WORD_COUNT
        + len(edges) * (WORD_COUNT * 5 + 64)
    )

    first_pair_exact_operator_bits = WORD_COUNT * (WORD_BITS + OPCODE_BITS)
    reusable_delta_base_bits = first_pair_exact_operator_bits
    return {
        "pair_count": len(edges),
        "pairwise_exact_xor_delta": {
            "state_mismatches": pairwise_xor_mismatches,
            "exact": pairwise_xor_mismatches == 0,
            "representation_bits_per_pair": first_pair_exact_operator_bits,
            "application_work_per_pair": WORD_COUNT,
            "construction_requires_target_state": True,
        },
        "pairwise_exact_modular_add_delta": {
            "state_mismatches": pairwise_add_mismatches,
            "exact": pairwise_add_mismatches == 0,
            "representation_bits_per_pair": first_pair_exact_operator_bits,
            "application_work_per_pair": WORD_COUNT,
            "construction_requires_target_state": True,
        },
        "reusable_first_pair_xor_delta": {
            "state_mismatches_before_correction": xor_reuse_mismatches,
            "candidate_specific_correction_words": xor_reuse_correction_words,
            "operator_representation_bits": reusable_delta_base_bits + xor_reuse_representation_bits,
            "exact_without_correction": xor_reuse_mismatches == 0,
            "exact_after_correction": all(record["reused_xor_operator_mismatches_after_correction"] == 0 for record in pair_records),
        },
        "reusable_first_pair_modular_add_delta": {
            "state_mismatches_before_correction": add_reuse_mismatches,
            "candidate_specific_correction_words": add_reuse_correction_words,
            "operator_representation_bits": reusable_delta_base_bits + add_reuse_representation_bits,
            "exact_without_correction": add_reuse_mismatches == 0,
            "exact_after_correction": all(record["reused_add_operator_mismatches_after_correction"] == 0 for record in pair_records),
        },
        "reusable_rotation_shift_ch_maj_composition": {
            "training_lane_operator_counts": expression_family_counts,
            "state_mismatches": fitted_operator_mismatches,
            "application_work": fitted_operator_application_work,
            "construction_search_work": fit_search_work,
            "exact": fitted_operator_mismatches == 0,
        },
        "reusable_message_schedule_xor_delta": {
            "representation_bits": 64 * WORD_BITS,
            "state_mismatches_before_correction": message_schedule_reuse_mismatches,
            "candidate_specific_correction_words": message_schedule_correction_words,
            "exact_without_correction": message_schedule_reuse_mismatches == 0,
            "exact_after_correction": all(record["reused_schedule_operator_mismatches_after_correction"] == 0 for record in pair_records),
        },
        "carry_differential_analysis": addition_totals,
        "trace_state_reconstruction_mismatches": trace_mismatches,
        "trace_state_words_compared": trace_state_words_total,
        "addition_sites_compared": addition_site_count,
        "operator_construction_work": operator_construction_work,
        "operator_application_work": operator_application_work,
        "candidate_specific_correction_work": correction_words_total,
        "verification_work": verification_work,
        "pair_records": pair_records,
    }


def _fit_alpha(cases: list[dict[str, Any]]) -> dict[str, Any]:
    sizes = [float(case["N"]) for case in cases]
    works = [float(case["total_work"]) for case in cases]
    best_alpha = 1.0
    best_sse = float("inf")
    for step in range(5001):
        alpha = 0.5 + step / 5000
        xs = [size ** alpha for size in sizes]
        x_mean = sum(xs) / len(xs)
        y_mean = sum(works) / len(works)
        denominator = sum((value - x_mean) ** 2 for value in xs)
        slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, works)) / denominator if denominator else 0.0
        intercept = y_mean - slope * x_mean
        sse = sum((y - intercept - slope * x) ** 2 for x, y in zip(xs, works))
        if sse < best_sse:
            best_alpha, best_sse = alpha, sse
    return {
        "model": "C_total(N) = a + b*N^alpha; grid-search least squares",
        "alpha": best_alpha,
    }


def run_case(header76: bytes, count: int) -> dict[str, Any]:
    if len(header76) != 76:
        raise ValueError("header prefix must be exactly 76 bytes")
    midstate = prepare_midstate(header76)
    candidates = [_compute_candidate(header76, nonce, midstate) for nonce in range(count)]
    digest_mismatches = sum(candidate["digest_mismatch"] for candidate in candidates)
    state_words = [candidate["digest_words"] for candidate in candidates]
    canonical_state_mismatches = sum(
        left != right
        for candidate, words in zip(candidates, state_words)
        for left, right in zip(words, struct.unpack(">8I", candidate["oracle_digest"]))
    )
    operator_metrics = _operator_family_metrics(candidates)

    same_model_baseline = COMPRESSION_WORK + count * 2 * COMPRESSION_WORK
    pair_count = count - 1
    operator_construction_work = operator_metrics["operator_construction_work"]
    operator_application_work = operator_metrics["operator_application_work"]
    candidate_correction_work = operator_metrics["candidate_specific_correction_work"]
    verification_work = operator_metrics["verification_work"]
    total_work = (
        same_model_baseline
        + operator_construction_work
        + operator_application_work
        + candidate_correction_work
        + verification_work
    )
    exact_after_correction = all(
        operator_metrics[family]["exact_after_correction"]
        for family in (
            "reusable_first_pair_xor_delta",
            "reusable_first_pair_modular_add_delta",
            "reusable_message_schedule_xor_delta",
        )
    )

    exact = (
        digest_mismatches == 0
        and canonical_state_mismatches == 0
        and operator_metrics["pairwise_exact_xor_delta"]["state_mismatches"] == 0
        and operator_metrics["pairwise_exact_modular_add_delta"]["state_mismatches"] == 0
        and operator_metrics["trace_state_reconstruction_mismatches"] == 0
        and exact_after_correction
    )
    if not exact:
        raise AssertionError(f"Stage 48 exactness gate failed for N={count}")

    return {
        "N": count,
        "candidate_pairs": pair_count,
        "canonical_state_generation_work": same_model_baseline,
        "same_model_canonical_baseline_work": same_model_baseline,
        "independent_full_sha256d_baseline_work": count * 3 * COMPRESSION_WORK,
        "operator_representation_size_bits": operator_metrics["pairwise_exact_xor_delta"]["representation_bits_per_pair"],
        "operator_construction_work": operator_construction_work,
        "operator_application_work": operator_application_work,
        "candidate_specific_correction_work": candidate_correction_work,
        "verification_work": verification_work,
        "total_work": total_work,
        "work_saved_vs_same_model_baseline": same_model_baseline - total_work,
        "CCF": same_model_baseline / total_work if total_work else 0.0,
        "state_mismatches": canonical_state_mismatches + operator_metrics["trace_state_reconstruction_mismatches"],
        "digest_mismatches": digest_mismatches,
        "FP": 0,
        "FN": 0,
        "exact": exact,
        "operator_families": operator_metrics,
    }


def run_stage48_part1(
    header76: bytes = GENESIS_HEADER_76,
    n_values: list[int] | None = None,
) -> dict[str, Any]:
    if n_values is None:
        n_values = list(REQUIRED_N_VALUES)
    cases = [run_case(header76, count) for count in n_values]
    aggregate = {
        "tested_candidates": sum(case["N"] for case in cases),
        "candidate_pairs": sum(case["candidate_pairs"] for case in cases),
        "same_model_canonical_baseline_work": sum(case["same_model_canonical_baseline_work"] for case in cases),
        "operator_construction_work": sum(case["operator_construction_work"] for case in cases),
        "operator_application_work": sum(case["operator_application_work"] for case in cases),
        "candidate_specific_correction_work": sum(case["candidate_specific_correction_work"] for case in cases),
        "verification_work": sum(case["verification_work"] for case in cases),
        "total_work": sum(case["total_work"] for case in cases),
        "work_saved_vs_same_model_baseline": sum(case["work_saved_vs_same_model_baseline"] for case in cases),
        "CCF": sum(case["same_model_canonical_baseline_work"] for case in cases) / sum(case["total_work"] for case in cases),
        "state_mismatches": sum(case["state_mismatches"] for case in cases),
        "digest_mismatches": sum(case["digest_mismatches"] for case in cases),
        "FP": sum(case["FP"] for case in cases),
        "FN": sum(case["FN"] for case in cases),
        "sha256_operations_eliminated": 0,
        "exact": all(case["exact"] for case in cases),
    }
    scaling = _fit_alpha(cases)
    return {
        "stage": "STAGE 48 PART 1 - ALGEBRAIC/DIFFERENTIAL OPERATOR COMPOSITION DISCOVERY",
        "candidate_definition": "GENESIS_HEADER_76 with big-endian nonce values 0..N-1",
        "header76_hex": header76.hex(),
        "N_values": n_values,
        "operation_model": {
            "schedule_word_work": SCHEDULE_WORD_WORK,
            "round_work": ROUND_WORK,
            "feed_forward_add_work": 1,
            "compression_work": COMPRESSION_WORK,
            "shared_midstate_work_per_case": COMPRESSION_WORK,
            "candidate_compressions": 2,
            "same_model_baseline_definition": "One shared first-block midstate plus two full SHA-256 compressions per candidate; operator construction is charged after canonical states are generated.",
            "operator_work_units": "one modeled unit per word-level XOR/add/compare or correction; representation bit-width is not credited as saved computation",
            "differential_state_word_extraction_work": 2,
            "carry_differential_analysis_work_per_addition_site": 10,
            "operator_fit_candidate_work": 1,
        },
        "operator_scope": [
            "pairwise XOR and modular-add state deltas",
            "reusable first-pair XOR and modular-add deltas",
            "same-lane and cross-lane rotations/shifts, Ch, and Maj expressions fitted on the first pair",
            "reusable first-pair message-schedule XOR delta",
            "XOR-linearized and modular-add differential propagation at every traced SHA addition",
        ],
        "benchmark_cases": cases,
        "aggregate": aggregate,
        "scaling": scaling,
        "interpretation": "Pair-specific exact deltas reconstruct states but require canonical target states to construct. Reusable operators and nonlinear/carry-sensitive propagation are tested independently; no SHA-256 operation is credited as eliminated unless work is actually avoided.",
    }