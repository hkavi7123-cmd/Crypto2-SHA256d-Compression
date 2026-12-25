"""Measure exact early exit at SHA-256d final predicate evaluation.

The saved Stage 47 Part 1 result supplies the target, header, and N values.
All SHA-256 rounds remain mandatory. Once the second SHA-256 compression has
completed its 64 rounds, the target predicate only needs its first one or two
feed-forward words; remaining output-word additions cannot change those words.
"""

from __future__ import annotations

import json
import os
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
    add32,
    sha256_compress_with_trace,
    sigma0,
    sigma1,
)
from stage13.src.baseline.baseline_sha256d import sha256d_reference

PART1_RESULTS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "part1", "stage47_part1_results.json"
)
SCHEDULE_WORK_PER_COMPRESSION = 48 * 14
ROUND_WORK_PER_COMPRESSION = 64 * 26
FEED_FORWARD_WORK_PER_WORD = 1
COMPRESSION_WORK = SCHEDULE_WORK_PER_COMPRESSION + ROUND_WORK_PER_COMPRESSION + 8
CANONICAL_SHA256D_WORK_PER_CANDIDATE = 3 * COMPRESSION_WORK
PREDICATE_COMPARE_WORK_PER_WORD = 1
PREDICATE_BRANCH_WORK_PER_WORD = 1


def load_part1_artifacts(path: str = PART1_RESULTS_PATH) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        artifacts = json.load(handle)
    required = {"N_values", "header76_hex", "test_target_int", "aggregate"}
    if not required.issubset(artifacts):
        raise ValueError("Stage 47 Part 1 results are missing required configuration")
    if artifacts["aggregate"].get("best_exact_representation", {}).get("size_bits") != 193:
        raise ValueError("Stage 47 Part 1 artifact does not identify the exact 193-bit representation")
    if artifacts["test_target_int"] != (1 << 192) - 1:
        raise ValueError("Stage 47 Part 1 artifact target does not match the 193-bit predicate")
    return artifacts


def _padded_header_tail(header80: bytes) -> list[int]:
    block = bytearray(64)
    block[:16] = header80[64:80]
    block[16] = 0x80
    struct.pack_into(">Q", block, 56, 640)
    return list(struct.unpack(">16I", block))


def _second_hash_block(first_digest: bytes) -> list[int]:
    block = bytearray(64)
    block[:32] = first_digest
    block[32] = 0x80
    struct.pack_into(">Q", block, 56, 256)
    return list(struct.unpack(">16I", block))


def _predicate_from_final_state(
    initial_state: list[int], working_state: list[int]
) -> tuple[bool, int, list[int]]:
    """Return exact high-64-zero predicate, words checked, and output words."""
    first_word = add32(initial_state[0], working_state[0])
    output_words = [first_word]
    if first_word != 0:
        return False, 1, output_words

    second_word = add32(initial_state[1], working_state[1])
    output_words.append(second_word)
    return second_word == 0, 2, output_words


def _second_compression_early(block_words: list[int]) -> tuple[bool, int, int]:
    """Run all second-hash schedule/round work and only needed feed-forward."""
    schedule = list(block_words[:16])
    for index in range(16, 64):
        value = sigma1(schedule[index - 2])
        value = add32(value, schedule[index - 7])
        value = add32(value, sigma0(schedule[index - 15]))
        value = add32(value, schedule[index - 16])
        schedule.append(value)

    working = list(IV)
    for round_index in range(64):
        a, b, c, d, e, f, g, h = working
        t1 = add32(h, Sigma1(e))
        t1 = add32(t1, Ch(e, f, g))
        t1 = add32(t1, K[round_index])
        t1 = add32(t1, schedule[round_index])
        t2 = add32(Sigma0(a), Maj(a, b, c))
        next_a = add32(t1, t2)
        next_e = add32(d, t1)
        working = [next_a, a, b, c, next_e, e, f, g]

    predicate, words_checked, _ = _predicate_from_final_state(IV, working)
    sha_work = (
        SCHEDULE_WORK_PER_COMPRESSION
        + ROUND_WORK_PER_COMPRESSION
        + words_checked * FEED_FORWARD_WORK_PER_WORD
    )
    return predicate, words_checked, sha_work


def run_early_path(header76: bytes, nonce: int) -> dict[str, Any]:
    if len(header76) != 76:
        raise ValueError("header prefix must be exactly 76 bytes")
    if not 0 <= nonce <= MASK32:
        raise ValueError("nonce must fit in 32 bits")
    header80 = header76 + struct.pack(">I", nonce)

    first_words = list(struct.unpack(">16I", header80[:64]))
    midstate, _, _ = sha256_compress_with_trace(IV, first_words)
    pass1_words, _, _ = sha256_compress_with_trace(midstate, _padded_header_tail(header80))
    pass1_digest = b"".join(struct.pack(">I", word) for word in pass1_words)

    predicate, words_checked, final_compression_work = _second_compression_early(
        _second_hash_block(pass1_digest)
    )
    first_two_compressions_work = 2 * COMPRESSION_WORK
    early_sha_work = first_two_compressions_work + final_compression_work
    comparison_overhead = words_checked * (
        PREDICATE_COMPARE_WORK_PER_WORD + PREDICATE_BRANCH_WORK_PER_WORD
    )
    return {
        "predicate": predicate,
        "nonce": nonce,
        "finalization_words_checked": words_checked,
        "early_exit_point": "after_final_word_0" if words_checked == 1 else "after_final_word_1",
        "rounds_completed_before_decision": 64,
        "early_sha_work": early_sha_work,
        "early_exit_overhead": comparison_overhead,
        "optimized_total_work": early_sha_work + comparison_overhead,
        "sha_work_saved": CANONICAL_SHA256D_WORK_PER_CANDIDATE - early_sha_work,
        "net_work_saved": CANONICAL_SHA256D_WORK_PER_CANDIDATE - early_sha_work - comparison_overhead,
    }


def _full_predicate(header76: bytes, nonce: int, target: int) -> bool:
    header80 = header76 + struct.pack(">I", nonce)
    digest = sha256d_reference(header80)
    return int.from_bytes(digest, "big", signed=False) <= target


def _make_case(header76: bytes, count: int, target: int) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    full_work = 0
    oracle_work = 0
    equivalence_check_work = 0
    true_positives = false_positives = false_negatives = mismatches = 0
    for nonce in range(count):
        early = run_early_path(header76, nonce)
        canonical_predicate = _full_predicate(header76, nonce, target)
        mismatch = early["predicate"] != canonical_predicate
        mismatches += int(mismatch)
        false_positives += int(early["predicate"] and not canonical_predicate)
        false_negatives += int(not early["predicate"] and canonical_predicate)
        true_positives += int(early["predicate"] and canonical_predicate)
        full_work += CANONICAL_SHA256D_WORK_PER_CANDIDATE
        oracle_work += CANONICAL_SHA256D_WORK_PER_CANDIDATE
        equivalence_check_work += 1
        records.append({
            **early,
            "canonical_predicate": canonical_predicate,
            "predicate_match": not mismatch,
        })

    early_sha_work = sum(item["early_sha_work"] for item in records)
    early_exit_overhead = sum(item["early_exit_overhead"] for item in records)
    optimized_work = early_sha_work + early_exit_overhead
    reaches_word_1_check = sum(item["finalization_words_checked"] == 2 for item in records)
    exits_after_word_0 = count - reaches_word_1_check
    exits_after_word_1 = reaches_word_1_check - true_positives
    early_exit_points = {
        "after_second_hash_round_64": {
            "candidate_count": count,
            "percentage": 100.0 if count else 0.0,
        },
        "after_final_word_0_check": {
            "candidate_count": count,
            "percentage": 100.0 if count else 0.0,
        },
        "reached_final_word_1_check": {
            "candidate_count": reaches_word_1_check,
            "percentage": 100.0 * reaches_word_1_check / count if count else 0.0,
        },
        "decided_false_after_final_word_0": {
            "candidate_count": exits_after_word_0,
            "percentage": 100.0 * exits_after_word_0 / count if count else 0.0,
        },
        "decided_after_final_word_1": {
            "candidate_count": exits_after_word_1 + true_positives,
            "percentage": 100.0 * (exits_after_word_1 + true_positives) / count if count else 0.0,
        },
    }
    total_experimental_work = optimized_work + oracle_work + equivalence_check_work
    return {
        "N": count,
        "full_canonical_sha_work": full_work,
        "early_exit_sha_work": early_sha_work,
        "sha_work_saved": full_work - early_sha_work,
        "early_exit_overhead": early_exit_overhead,
        "early_exit_total_work": optimized_work,
        "net_work_saved_after_overhead": full_work - optimized_work,
        "CCF": full_work / optimized_work if optimized_work else 0.0,
        "oracle_verification_work": oracle_work,
        "equivalence_check_work": equivalence_check_work,
        "total_experimental_work": total_experimental_work,
        "early_exit_points": early_exit_points,
        "predicate_mismatches": mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "canonical_true_count": true_positives + false_negatives,
        "canonical_false_count": count - true_positives - false_negatives,
        "exact": mismatches == 0 and false_positives == 0 and false_negatives == 0,
        "candidate_records": records,
    }


def run_stage47_part2(artifacts_path: str = PART1_RESULTS_PATH) -> dict[str, Any]:
    part1 = load_part1_artifacts(artifacts_path)
    header76 = bytes.fromhex(part1["header76_hex"])
    target = int(part1["test_target_int"])
    cases = [_make_case(header76, count, target) for count in part1["N_values"]]
    all_records = [record for case in cases for record in case["candidate_records"]]
    aggregate_full = sum(case["full_canonical_sha_work"] for case in cases)
    aggregate_early_sha = sum(case["early_exit_sha_work"] for case in cases)
    aggregate_overhead = sum(case["early_exit_overhead"] for case in cases)
    aggregate_optimized = aggregate_early_sha + aggregate_overhead
    aggregate_oracle = sum(case["oracle_verification_work"] for case in cases)
    aggregate_equivalence = sum(case["equivalence_check_work"] for case in cases)
    total_candidates = sum(case["N"] for case in cases)
    word1_checks = sum(record["finalization_words_checked"] == 2 for record in all_records)
    aggregate = {
        "tested_candidates": total_candidates,
        "full_canonical_sha_work": aggregate_full,
        "early_exit_sha_work": aggregate_early_sha,
        "sha_work_saved": aggregate_full - aggregate_early_sha,
        "early_exit_overhead": aggregate_overhead,
        "early_exit_total_work": aggregate_optimized,
        "net_work_saved_after_overhead": aggregate_full - aggregate_optimized,
        "CCF": aggregate_full / aggregate_optimized if aggregate_optimized else 0.0,
        "oracle_verification_work": aggregate_oracle,
        "equivalence_check_work": aggregate_equivalence,
        "total_experimental_work": aggregate_optimized + aggregate_oracle + aggregate_equivalence,
        "reached_final_word_1_check_count": word1_checks,
        "reached_final_word_1_check_percentage": 100.0 * word1_checks / total_candidates if total_candidates else 0.0,
        "predicate_mismatches": sum(case["predicate_mismatches"] for case in cases),
        "FP": sum(case["FP"] for case in cases),
        "FN": sum(case["FN"] for case in cases),
        "exact": all(case["exact"] for case in cases),
    }
    if not aggregate["exact"]:
        raise AssertionError("Stage 47 Part 2 exactness gate failed")

    scaling = {
        "model": "C_early_exit_total(N) = a*N^alpha (grid fit over requested N values)",
        "alpha": _fit_alpha(cases),
    }
    return {
        "stage": "STAGE 47 PART 2 - EARLY-EXIT COMPUTATIONAL PREDICATE TEST",
        "source_part1_artifacts": os.path.relpath(artifacts_path, os.path.dirname(__file__)),
        "N_values": part1["N_values"],
        "target_int": target,
        "target_predicate": "big_endian_sha256d_integer <= target; Part 1 target is 2^192 - 1, so the first two final digest words must be zero",
        "operation_model": {
            "schedule_word_work": 14,
            "round_work": 26,
            "feed_forward_add_work": 1,
            "comparison_work_per_word": PREDICATE_COMPARE_WORK_PER_WORD,
            "branch_work_per_word": PREDICATE_BRANCH_WORK_PER_WORD,
            "canonical_compressions_per_candidate": 3,
            "canonical_sha_work_per_candidate": CANONICAL_SHA256D_WORK_PER_CANDIDATE,
            "accounting_note": "Modeled operation units follow the Stage 44 SHA-256 engine convention; memory width is not counted as saved work. Oracle-verification work is separate from optimized-path CCF.",
        },
        "proof": {
            "round_level_exit": "No decision is made before all 64 rounds of the second SHA-256 compression. Its final digest words are the corresponding post-round state words plus IV feed-forward; intermediate-round words are not those final outputs.",
            "word_0_exit": "After round 64, final digest word 0 is IV[0] + state[0] modulo 2^32. If nonzero, the high-64-zero target predicate is FALSE regardless of every other output word; the remaining seven feed-forward additions cannot change it.",
            "word_1_exit": "Only when final word 0 is zero is word 1 computed. If nonzero, the predicate is FALSE; the remaining six feed-forward additions cannot change either checked word. If both are zero, the predicate is TRUE because the target is 2^192 - 1.",
            "scope": "All message schedules and all 64 rounds in all three SHA-256 compressions are executed. Only unused final feed-forward additions are skipped.",
        },
        "benchmark_cases": cases,
        "aggregate": aggregate,
        "scaling": scaling,
    }


def _fit_alpha(cases: list[dict[str, Any]]) -> float:
    """Fit exponent by grid-search least squares for C=a*N^alpha."""
    values = [(float(case["N"]), float(case["early_exit_total_work"])) for case in cases]
    best_alpha = 1.0
    best_sse = float("inf")
    for step in range(5001):
        alpha = 0.5 + step / 5000
        x_values = [n ** alpha for n, _ in values]
        x_mean = sum(x_values) / len(x_values)
        y_mean = sum(work for _, work in values) / len(values)
        denominator = sum((x - x_mean) ** 2 for x in x_values)
        slope = sum((x - x_mean) * (work - y_mean) for x, (_, work) in zip(x_values, values)) / denominator if denominator else 0.0
        intercept = y_mean - slope * x_mean
        sse = sum((work - intercept - slope * x) ** 2 for x, (_, work) in zip(x_values, values))
        if sse < best_sse:
            best_alpha, best_sse = alpha, sse
    return best_alpha