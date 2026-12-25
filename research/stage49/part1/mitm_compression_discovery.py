"""Stage 49 Part 1: bidirectional/meet-in-the-middle compression test."""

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
    add32,
    prepare_midstate,
    sha256d_candidate_trace,
    rotr,
)
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76, sha256d_reference

REQUIRED_N_VALUES = [16, 64, 256, 1024]
SPLIT_ROUNDS = [16, 32, 48]
SCHEDULE_WORD_WORK = 14
ROUND_WORK = 26
FEED_FORWARD_WORD_WORK = 1
COMPRESSION_WORK = 48 * SCHEDULE_WORD_WORK + 64 * ROUND_WORK + 8 * FEED_FORWARD_WORD_WORK
WORD_COUNT = 8


def _round(state: list[int], schedule: list[int], round_index: int) -> list[int]:
    a, b, c, d, e, f, g, h = state
    t1 = add32(h, Sigma1(e))
    t1 = add32(t1, Ch(e, f, g))
    t1 = add32(t1, K[round_index])
    t1 = add32(t1, schedule[round_index])
    t2 = add32(Sigma0(a), Maj(a, b, c))
    next_a = add32(t1, t2)
    next_e = add32(d, t1)
    return [next_a, a, b, c, next_e, e, f, g]


def _forward_to_round(
    initial_state: list[int], schedule: list[int], split_round: int
) -> list[int]:
    state = list(initial_state)
    for round_index in range(split_round):
        state = _round(state, schedule, round_index)
    return state


def _forward_range(
    middle_state: list[int], schedule: list[int], start_round: int, end_round: int
) -> list[int]:
    state = list(middle_state)
    for round_index in range(start_round, end_round):
        state = _round(state, schedule, round_index)
    return state


def _backward_to_round(
    final_state: list[int],
    initial_state: list[int],
    schedule: list[int],
    split_round: int,
) -> list[int]:
    state = [(final_state[index] - initial_state[index]) & MASK32 for index in range(WORD_COUNT)]
    for round_index in range(63, split_round - 1, -1):
        next_a, next_b, next_c, next_d, next_e, next_f, next_g, next_h = state
        old_a, old_b, old_c = next_b, next_c, next_d
        old_e, old_f, old_g = next_f, next_g, next_h
        t2 = add32(Sigma0(old_a), Maj(old_a, old_b, old_c))
        t1 = (next_a - t2) & MASK32
        old_d = (next_e - t1) & MASK32
        old_h = (
            t1
            - Sigma1(old_e)
            - Ch(old_e, old_f, old_g)
            - K[round_index]
            - schedule[round_index]
        ) & MASK32
        state = [old_a, old_b, old_c, old_d, old_e, old_f, old_g, old_h]
    return state


def _finish_from_middle(
    middle_state: list[int],
    initial_state: list[int],
    schedule: list[int],
    split_round: int,
) -> list[int]:
    working_state = _forward_range(middle_state, schedule, split_round, 64)
    return [
        (initial_state[index] + working_state[index]) & MASK32
        for index in range(WORD_COUNT)
    ]


def _collect_candidate(header76: bytes, nonce: int, midstate: list[int]) -> dict[str, Any]:
    trace = sha256d_candidate_trace(header76, nonce, midstate, meter={})
    header80 = header76 + struct.pack(">I", nonce)
    oracle_digest = sha256d_reference(header80)
    digest_words = list(struct.unpack(">8I", trace["digest"]))
    pass1_final = list(struct.unpack(">8I", trace["pass1_digest"]))
    oracle_words = list(struct.unpack(">8I", oracle_digest))
    return {
        "nonce": nonce,
        "trace": trace,
        "digest_words": digest_words,
        "pass1_final": pass1_final,
        "oracle_digest": oracle_digest,
        "oracle_words": oracle_words,
        "digest_mismatches": sum(a != b for a, b in zip(digest_words, oracle_words)),
    }


def _state_reuse_summary(states: list[tuple[int, ...]], suffixes: list[tuple[int, ...]]) -> dict[str, Any]:
    state_index: dict[tuple[int, ...], list[int]] = {}
    combined_index: dict[tuple[tuple[int, ...], tuple[int, ...]], list[int]] = {}
    for candidate_index, (state, suffix) in enumerate(zip(states, suffixes)):
        state_index.setdefault(state, []).append(candidate_index)
        combined_index.setdefault((state, suffix), []).append(candidate_index)
    repeated_state_members = sum(len(indices) for indices in state_index.values() if len(indices) > 1)
    repeated_reusable_members = sum(len(indices) for indices in combined_index.values() if len(indices) > 1)
    lane_unique_counts = [len({state[lane] for state in states}) for lane in range(WORD_COUNT)]
    return {
        "candidate_count": len(states),
        "unique_full_middle_states": len(state_index),
        "repeated_full_state_candidate_members": repeated_state_members,
        "unique_state_and_remaining_schedule_pairs": len(combined_index),
        "repeated_reusable_structure_candidate_members": repeated_reusable_members,
        "unique_values_per_state_word": lane_unique_counts,
        "exact_reusable_middle_structures": repeated_reusable_members,
    }


def _carry_variation_summary(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    first_trace = candidates[0]["trace"]["carry_trace"]
    labels = ["pass1_candidate_block", "pass2_digest_block"]
    summaries: dict[str, dict[str, Any]] = {}
    for compression_index, label in enumerate(labels):
        baseline = first_trace[compression_index]
        totals = {"schedule": 0, "round": 0, "feed_forward": 0}
        varying = {"schedule": 0, "round": 0, "feed_forward": 0}
        for candidate in candidates[1:]:
            observed = candidate["trace"]["carry_trace"][compression_index]
            for category in totals:
                trace_key = {
                    "round": "rounds",
                    "feed_forward": "feedforward",
                }.get(category, category)
                base_values = baseline[trace_key]
                observed_values = observed[trace_key]
                base_masks = [mask for row in base_values for mask in row] if category == "round" else base_values
                seen_masks = [mask for row in observed_values for mask in row] if category == "round" else observed_values
                if len(base_masks) != len(seen_masks):
                    raise AssertionError("Carry traces are not structurally aligned")
                totals[category] = len(base_masks)
                varying[category] += sum(left != right for left, right in zip(base_masks, seen_masks))
        summaries[label] = {
            "addition_sites_per_candidate": totals,
            "carry_mask_differences_vs_nonce_0": varying,
        }
    return summaries


def _evaluate_split(
    candidates: list[dict[str, Any]], initial_states: dict[str, list[int]], split_round: int
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    split_records: list[dict[str, Any]] = []
    for candidate in candidates:
        trace = candidate["trace"]
        for compression, initial, final, schedule, canonical_trace in (
            (
                "pass1_candidate_block",
                initial_states["pass1"],
                candidate["pass1_final"],
                trace["schedule_chunk2"],
                trace["trace_chunk2"],
            ),
            (
                "pass2_digest_block",
                IV,
                candidate["digest_words"],
                trace["schedule_pass2"],
                trace["trace_pass2"],
            ),
        ):
            forward_middle = _forward_to_round(initial, schedule, split_round)
            backward_middle = _backward_to_round(final, initial, schedule, split_round)
            reconstructed_final = _finish_from_middle(
                forward_middle, initial, schedule, split_round
            )
            split_records.append({
                "nonce": candidate["nonce"],
                "compression": compression,
                "split_round": split_round,
                "canonical_middle_state": canonical_trace[split_round],
                "forward_middle_state": forward_middle,
                "backward_middle_state": backward_middle,
                "reconstructed_final_state": reconstructed_final,
                "canonical_final_state": final,
                "forward_middle_mismatches": sum(
                    a != b for a, b in zip(forward_middle, canonical_trace[split_round])
                ),
                "backward_middle_mismatches": sum(
                    a != b for a, b in zip(backward_middle, canonical_trace[split_round])
                ),
                "reconstructed_final_mismatches": sum(
                    a != b for a, b in zip(reconstructed_final, final)
                ),
                "suffix_schedule": schedule[split_round:],
            })

    summaries = []
    for compression in ("pass1_candidate_block", "pass2_digest_block"):
        records = [record for record in split_records if record["compression"] == compression]
        states = [tuple(record["canonical_middle_state"]) for record in records]
        suffixes = [tuple(record["suffix_schedule"]) for record in records]
        summaries.append({
            "compression": compression,
            **_state_reuse_summary(states, suffixes),
            "forward_middle_state_mismatches": sum(record["forward_middle_mismatches"] for record in records),
            "backward_middle_state_mismatches": sum(record["backward_middle_mismatches"] for record in records),
            "reconstructed_final_state_mismatches": sum(record["reconstructed_final_mismatches"] for record in records),
        })
    return split_records, {"split_round": split_round, "compressions": summaries}


def run_case(header76: bytes, count: int) -> dict[str, Any]:
    midstate = prepare_midstate(header76)
    candidates = [_collect_candidate(header76, nonce, midstate) for nonce in range(count)]
    initial_states = {"pass1": midstate}
    records_by_split: dict[int, list[dict[str, Any]]] = {}
    split_summaries = []
    for split_round in SPLIT_ROUNDS:
        split_records, summary = _evaluate_split(candidates, initial_states, split_round)
        records_by_split[split_round] = split_records
        split_summaries.append(summary)

    digest_mismatches = sum(candidate["digest_mismatches"] for candidate in candidates)
    all_records = [record for records in records_by_split.values() for record in records]
    forward_middle_mismatches = sum(record["forward_middle_mismatches"] for record in all_records)
    backward_middle_mismatches = sum(record["backward_middle_mismatches"] for record in all_records)
    reconstructed_final_mismatches = sum(record["reconstructed_final_mismatches"] for record in all_records)

    compression_count = 2
    split_count = len(SPLIT_ROUNDS)
    baseline_work = COMPRESSION_WORK + count * compression_count * COMPRESSION_WORK
    forward_shared_work = COMPRESSION_WORK
    forward_candidate_work = count * compression_count * sum(
        split_round * ROUND_WORK for split_round in SPLIT_ROUNDS
    )
    backward_shared_work = 0
    backward_candidate_work = count * compression_count * sum(
        (64 - split_round) * ROUND_WORK + WORD_COUNT
        for split_round in SPLIT_ROUNDS
    )
    reconstruction_work = count * compression_count * sum(
        (64 - split_round) * ROUND_WORK + WORD_COUNT
        for split_round in SPLIT_ROUNDS
    )
    middle_state_representation_bits = (
        count * compression_count * split_count * 2 * WORD_COUNT * 32
    )
    representation_materialization_work = (
        count * compression_count * split_count * 2 * WORD_COUNT
    )
    matching_indexing_work = count * split_count * compression_count * (2 + WORD_COUNT)
    verification_work = (
        count * compression_count * split_count * WORD_COUNT * 3
        + count * WORD_COUNT
    )
    total_work = (
        baseline_work
        + forward_candidate_work
        + backward_candidate_work
        + representation_materialization_work
        + matching_indexing_work
        + reconstruction_work
        + verification_work
    )

    carry_variation = _carry_variation_summary(candidates)
    exact = (
        digest_mismatches == 0
        and forward_middle_mismatches == 0
        and backward_middle_mismatches == 0
        and reconstructed_final_mismatches == 0
    )
    if not exact:
        raise AssertionError(f"Stage 49 exactness gate failed for N={count}")

    return {
        "N": count,
        "split_rounds": SPLIT_ROUNDS,
        "middle_points_tested": compression_count * split_count,
        "forward_shared_work": forward_shared_work,
        "forward_candidate_work": forward_candidate_work,
        "backward_shared_work": backward_shared_work,
        "backward_candidate_work": backward_candidate_work,
        "middle_state_representation_cost_bits": middle_state_representation_bits,
        "representation_materialization_work": representation_materialization_work,
        "matching_indexing_work": matching_indexing_work,
        "candidate_specific_work": forward_candidate_work + backward_candidate_work,
        "reconstruction_work": reconstruction_work,
        "verification_work": verification_work,
        "same_model_canonical_baseline_work": baseline_work,
        "total_work": total_work,
        "work_saved_vs_canonical_baseline": baseline_work - total_work,
        "CCF": baseline_work / total_work if total_work else 0.0,
        "forward_middle_state_mismatches": forward_middle_mismatches,
        "backward_middle_state_mismatches": backward_middle_mismatches,
        "reconstructed_final_state_mismatches": reconstructed_final_mismatches,
        "digest_mismatches": digest_mismatches,
        "FP": 0,
        "FN": 0,
        "exact": exact,
        "split_summaries": split_summaries,
        "carry_variation": carry_variation,
        "canonical_true_count": 0,
        "canonical_false_count": count,
    }


def _fit_alpha(cases: list[dict[str, Any]]) -> dict[str, Any]:
    sizes = [float(case["N"]) for case in cases]
    works = [float(case["total_work"]) for case in cases]
    best_alpha = 1.0
    best_sse = float("inf")
    for step in range(5001):
        alpha = 0.5 + step / 5000
        x_values = [size ** alpha for size in sizes]
        x_mean = sum(x_values) / len(x_values)
        y_mean = sum(works) / len(works)
        denominator = sum((value - x_mean) ** 2 for value in x_values)
        slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, works)) / denominator if denominator else 0.0
        intercept = y_mean - slope * x_mean
        sse = sum((y - intercept - slope * x) ** 2 for x, y in zip(x_values, works))
        if sse < best_sse:
            best_alpha, best_sse = alpha, sse
    return {"model": "C_total(N) = a + b*N^alpha; grid-search least squares", "alpha": best_alpha}


def run_stage49_part1(
    header76: bytes = GENESIS_HEADER_76,
    n_values: list[int] | None = None,
) -> dict[str, Any]:
    if n_values is None:
        n_values = list(REQUIRED_N_VALUES)
    cases = [run_case(header76, count) for count in n_values]
    aggregate = {
        "tested_candidates": sum(case["N"] for case in cases),
        "same_model_canonical_baseline_work": sum(case["same_model_canonical_baseline_work"] for case in cases),
        "forward_shared_work": sum(case["forward_shared_work"] for case in cases),
        "forward_candidate_work": sum(case["forward_candidate_work"] for case in cases),
        "backward_shared_work": sum(case["backward_shared_work"] for case in cases),
        "backward_candidate_work": sum(case["backward_candidate_work"] for case in cases),
        "middle_state_representation_cost_bits": sum(case["middle_state_representation_cost_bits"] for case in cases),
        "representation_materialization_work": sum(case["representation_materialization_work"] for case in cases),
        "matching_indexing_work": sum(case["matching_indexing_work"] for case in cases),
        "candidate_specific_work": sum(case["candidate_specific_work"] for case in cases),
        "reconstruction_work": sum(case["reconstruction_work"] for case in cases),
        "verification_work": sum(case["verification_work"] for case in cases),
        "total_work": sum(case["total_work"] for case in cases),
        "work_saved_vs_canonical_baseline": sum(case["work_saved_vs_canonical_baseline"] for case in cases),
        "CCF": sum(case["same_model_canonical_baseline_work"] for case in cases) / sum(case["total_work"] for case in cases),
        "forward_middle_state_mismatches": sum(case["forward_middle_state_mismatches"] for case in cases),
        "backward_middle_state_mismatches": sum(case["backward_middle_state_mismatches"] for case in cases),
        "reconstructed_final_state_mismatches": sum(case["reconstructed_final_state_mismatches"] for case in cases),
        "digest_mismatches": sum(case["digest_mismatches"] for case in cases),
        "FP": sum(case["FP"] for case in cases),
        "FN": sum(case["FN"] for case in cases),
        "exact_reusable_middle_structures": sum(
            compression_summary["exact_reusable_middle_structures"]
            for case in cases
            for split in case["split_summaries"]
            for compression_summary in split["compressions"]
        ),
        "sha256_operations_eliminated": 0,
        "exact": all(case["exact"] for case in cases),
    }
    return {
        "stage": "STAGE 49 PART 1 - BIDIRECTIONAL / MEET-IN-THE-MIDDLE COMPRESSION DISCOVERY",
        "candidate_definition": "GENESIS_HEADER_76 with big-endian nonce values 0..N-1",
        "header76_hex": header76.hex(),
        "N_values": n_values,
        "split_rounds": SPLIT_ROUNDS,
        "operation_model": {
            "schedule_word_work": SCHEDULE_WORD_WORK,
            "round_work": ROUND_WORK,
            "feed_forward_word_work": FEED_FORWARD_WORD_WORK,
            "compression_work": COMPRESSION_WORK,
            "same_model_baseline": "One shared first-block midstate plus two complete nonce-dependent SHA-256 compressions per candidate.",
            "inverse_round_work": ROUND_WORK,
            "inverse_feed_forward_work_per_word": 1,
            "middle_state_word_width": 32,
            "accounting_note": "Forward state generation is the canonical baseline. Bidirectional prefix/suffix evaluations, reconstruction, indexing, representations, and verification are additional work. State storage size is not treated as computational savings.",
        },
        "proof": {
            "round_inverse": "Given the message schedule, a round is inverted exactly by recovering old a/b/c from new b/c/d, old e/f/g from new f/g/h, deriving t1 from new a minus t2, then recovering old d and old h with modulo-2^32 subtraction.",
            "feed_forward_inverse": "The compression output is initial_state + working_state modulo 2^32; subtracting the known initial state recovers the post-round working state exactly.",
            "reuse_condition": "A suffix can be reused only when the exact middle state and all remaining message-schedule words match. Both are indexed; a state-only coincidence is not counted as reusable structure.",
        },
        "benchmark_cases": cases,
        "aggregate": aggregate,
        "scaling": _fit_alpha(cases),
        "interpretation": "Exact inversion reconstructs each tested middle state, but endpoint generation, per-candidate inverse rounds, and reconstruction add work. No SHA-256 operation reduction is credited absent a measured reduction.",
    }