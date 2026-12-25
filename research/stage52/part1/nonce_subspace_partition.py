"""Measure exact predicate homogeneity and reusable SHA operation signatures."""

from __future__ import annotations

from collections import Counter
from typing import Any

from research.stage44.sha256_engine import IV, prepare_midstate, sha256d_candidate_trace
from research.stage51.part1.nonce_cube_anf_test import (
    COMPRESSION_WORK,
    NONCE_CUBE_SIZE,
    deterministic_templates,
    sha256d_reference,
)

BIT_ORDERS = {
    "low_to_high": list(range(8)),
    "high_to_low": list(reversed(range(8))),
    "alternating_ends": [0, 7, 1, 6, 2, 5, 3, 4],
}
SCHEDULE_WORK_PER_WORD = 14
ROUND_WORK_PER_ROUND = 26
FEED_FORWARD_WORK_PER_WORD = 1
SCHEDULE_SIGNATURE_KEY_WORK = 5
ROUND_SIGNATURE_KEY_WORK = 10
FEED_FORWARD_SIGNATURE_KEY_WORK = 3


def _engine_nonce_from_wire_nonce(nonce: int) -> int:
    return int.from_bytes(nonce.to_bytes(4, "little", signed=False), "big", signed=False)


def _collect_candidates(template: dict[str, Any]) -> tuple[list[dict[str, Any]], list[int]]:
    header76 = bytes.fromhex(template["header76_hex"])
    midstate = prepare_midstate(header76)
    candidates = []
    for nonce in template["nonces"]:
        trace = sha256d_candidate_trace(
            header76,
            _engine_nonce_from_wire_nonce(nonce),
            midstate,
        )
        header80 = header76 + nonce.to_bytes(4, "little", signed=False)
        oracle_digest = sha256d_reference(header80)
        digest_mismatches = sum(a != b for a, b in zip(trace["digest"], oracle_digest))
        canonical_predicate = int.from_bytes(oracle_digest, "little", signed=False) <= int(template["target_int"])
        candidates.append({
            "nonce": nonce,
            "low_cube_bits": nonce & (NONCE_CUBE_SIZE - 1),
            "trace": trace,
            "oracle_digest": oracle_digest,
            "canonical_predicate": canonical_predicate,
            "digest_mismatches": digest_mismatches,
        })
    return candidates, midstate


def _partition_tree(
    candidates: list[dict[str, Any]],
    bit_order: list[int],
) -> list[dict[str, Any]]:
    groups_by_depth: list[dict[str, list[int]]] = [{"": list(range(len(candidates)))}]
    for bit_index in bit_order:
        next_groups: dict[str, list[int]] = {}
        for path, candidate_indices in groups_by_depth[-1].items():
            for bit_value in (0, 1):
                child_path = path + str(bit_value)
                child_indices = [
                    candidate_index
                    for candidate_index in candidate_indices
                    if ((candidates[candidate_index]["low_cube_bits"] >> bit_index) & 1) == bit_value
                ]
                if child_indices:
                    next_groups[child_path] = child_indices
        groups_by_depth.append(next_groups)
    return groups_by_depth


def _duplicate_signature_metrics(
    signatures: list[tuple[Any, ...]],
    operation_work: int,
) -> dict[str, int]:
    frequencies = Counter(signatures)
    repeated_instances = sum(frequency - 1 for frequency in frequencies.values())
    shared_signature_classes = sum(frequency > 1 for frequency in frequencies.values())
    return {
        "signature_instances": len(signatures),
        "unique_signatures": len(frequencies),
        "shared_signature_classes": shared_signature_classes,
        "repeated_instances": repeated_instances,
        "potential_reusable_sha_work": repeated_instances * operation_work,
    }


def _subspace_reuse_metrics(
    candidates: list[dict[str, Any]],
    candidate_indices: list[int],
    midstate: list[int],
) -> dict[str, Any]:
    combined = {
        "schedule": {"signature_instances": 0, "unique_signatures": 0, "shared_signature_classes": 0, "repeated_instances": 0, "potential_reusable_sha_work": 0},
        "round": {"signature_instances": 0, "unique_signatures": 0, "shared_signature_classes": 0, "repeated_instances": 0, "potential_reusable_sha_work": 0},
        "feed_forward": {"signature_instances": 0, "unique_signatures": 0, "shared_signature_classes": 0, "repeated_instances": 0, "potential_reusable_sha_work": 0},
    }
    for compression in ("pass1", "pass2"):
        schedule_name = "schedule_chunk2" if compression == "pass1" else "schedule_pass2"
        trace_name = "trace_chunk2" if compression == "pass1" else "trace_pass2"
        initial_state = midstate if compression == "pass1" else IV
        schedules = [candidates[index]["trace"][schedule_name] for index in candidate_indices]
        traces = [candidates[index]["trace"][trace_name] for index in candidate_indices]

        schedule_signatures = []
        for schedule in schedules:
            for word_index in range(16, 64):
                schedule_signatures.append((
                    word_index,
                    schedule[word_index - 2],
                    schedule[word_index - 7],
                    schedule[word_index - 15],
                    schedule[word_index - 16],
                ))
        schedule_metrics = _duplicate_signature_metrics(schedule_signatures, SCHEDULE_WORK_PER_WORD)

        round_signatures = []
        for schedule, trace in zip(schedules, traces):
            for round_index in range(64):
                round_signatures.append((round_index, tuple(trace[round_index]), schedule[round_index]))
        round_metrics = _duplicate_signature_metrics(round_signatures, ROUND_WORK_PER_ROUND)

        feed_forward_signatures = []
        for trace in traces:
            working_state = trace[64]
            for word_index in range(8):
                feed_forward_signatures.append((word_index, initial_state[word_index], working_state[word_index]))
        feed_forward_metrics = _duplicate_signature_metrics(
            feed_forward_signatures, FEED_FORWARD_WORK_PER_WORD
        )
        for category, metrics in (
            ("schedule", schedule_metrics),
            ("round", round_metrics),
            ("feed_forward", feed_forward_metrics),
        ):
            for key in combined[category]:
                combined[category][key] += metrics[key]

    return {
        "exact_operation_signature_work": combined,
        "potential_reusable_sha_work": sum(
            category["potential_reusable_sha_work"] for category in combined.values()
        ),
        "sha_work_actually_eliminated": 0,
    }


def _analyze_partition_order(
    template_name: str,
    candidates: list[dict[str, Any]],
    midstate: list[int],
    order_name: str,
    bit_order: list[int],
) -> dict[str, Any]:
    groups_by_depth = _partition_tree(candidates, bit_order)
    depth_summaries = []
    subspace_records = []
    predicate_classification_work = 0
    signature_index_work = 0
    for depth, groups in enumerate(groups_by_depth):
        homogeneous_count = 0
        heterogeneous_count = 0
        homogeneous_true_count = 0
        homogeneous_false_count = 0
        size_histogram: Counter[int] = Counter()
        shared_schedule_nodes = 0
        repeated_schedule_operations = 0
        shared_round_nodes = 0
        repeated_round_operations = 0
        shared_feed_forward_nodes = 0
        repeated_feed_forward_operations = 0
        potential_reusable_sha_work = 0
        index_work = 0
        comparisons = 0
        for path, indices in sorted(groups.items()):
            labels = [candidates[index]["canonical_predicate"] for index in indices]
            label_set = set(labels)
            homogeneous = len(label_set) == 1
            homogeneous_count += int(homogeneous)
            heterogeneous_count += int(not homogeneous)
            if homogeneous:
                homogeneous_true_count += int(labels[0])
                homogeneous_false_count += int(not labels[0])
            comparisons += max(0, len(indices) - 1)
            size_histogram[len(indices)] += 1

            reuse = _subspace_reuse_metrics(candidates, indices, midstate)
            operation_work = reuse["exact_operation_signature_work"]
            shared_schedule_nodes += operation_work["schedule"]["shared_signature_classes"]
            repeated_schedule_operations += operation_work["schedule"]["repeated_instances"]
            shared_round_nodes += operation_work["round"]["shared_signature_classes"]
            repeated_round_operations += operation_work["round"]["repeated_instances"]
            shared_feed_forward_nodes += operation_work["feed_forward"]["shared_signature_classes"]
            repeated_feed_forward_operations += operation_work["feed_forward"]["repeated_instances"]
            potential_reusable_sha_work += reuse["potential_reusable_sha_work"]

            signature_instances_per_candidate = 2 * (48 + 64 + 8)
            index_work += len(indices) * signature_instances_per_candidate * 10
            subspace_records.append({
                "template": template_name,
                "partition_order": order_name,
                "depth": depth,
                "path_bits": path,
                "size": len(indices),
                "homogeneous": homogeneous,
                "shared_predicate": labels[0] if homogeneous else None,
                "exact_reusable_sha_work_potential": reuse["potential_reusable_sha_work"],
                "sha_work_actually_eliminated": 0,
            })
        predicate_classification_work += comparisons
        signature_index_work += index_work
        depth_summaries.append({
            "depth": depth,
            "bit_fixed_order": bit_order[:depth],
            "subspace_count": len(groups),
            "subspace_size_histogram": {str(size): count for size, count in sorted(size_histogram.items())},
            "homogeneous_subspaces": homogeneous_count,
            "heterogeneous_subspaces": heterogeneous_count,
            "homogeneous_true_subspaces": homogeneous_true_count,
            "homogeneous_false_subspaces": homogeneous_false_count,
            "predicate_classification_work": comparisons,
            "signature_index_work": index_work,
            "shared_schedule_expansion_classes": shared_schedule_nodes,
            "repeated_schedule_expansion_instances": repeated_schedule_operations,
            "shared_round_operation_classes": shared_round_nodes,
            "repeated_round_operation_instances": repeated_round_operations,
            "shared_feed_forward_classes": shared_feed_forward_nodes,
            "repeated_feed_forward_instances": repeated_feed_forward_operations,
            "potential_reusable_sha_work": potential_reusable_sha_work,
            "sha_work_actually_eliminated": 0,
        })

    partition_construction_work = len(candidates) * len(bit_order) + sum(
        len(groups) for groups in groups_by_depth
    )
    return {
        "template": template_name,
        "partition_order": order_name,
        "bit_order": bit_order,
        "subspace_count_across_all_depths": sum(len(groups) for groups in groups_by_depth),
        "partition_construction_work": partition_construction_work,
        "predicate_classification_work": predicate_classification_work,
        "signature_index_work": signature_index_work,
        "depth_summaries": depth_summaries,
        "subspaces": subspace_records,
    }


def run_stage52_part1() -> dict[str, Any]:
    templates = deterministic_templates()
    if any(len(template["nonces"]) != NONCE_CUBE_SIZE for template in templates):
        raise AssertionError("Stage 52 expects the isolated Part 1 8-bit cubes")
    trace_generation_work = 0
    oracle_verification_work = 0
    candidates_by_template: dict[str, list[dict[str, Any]]] = {}
    midstates: dict[str, list[int]] = {}
    digest_mismatches = 0
    for template in templates:
        candidates, midstate = _collect_candidates(template)
        candidates_by_template[template["name"]] = candidates
        midstates[template["name"]] = midstate
        trace_generation_work += COMPRESSION_WORK + len(candidates) * 2 * COMPRESSION_WORK
        oracle_verification_work += len(candidates) * (
            3 * COMPRESSION_WORK + 8 + 1
        )
        digest_mismatches += sum(candidate["digest_mismatches"] for candidate in candidates)

    partition_orders = BIT_ORDERS
    partition_results = []
    for template in templates:
        candidates = candidates_by_template[template["name"]]
        for order_name, bit_order in partition_orders.items():
            partition_results.append(_analyze_partition_order(
                template["name"], candidates, midstates[template["name"]], order_name, bit_order
            ))

    partition_work = sum(result["partition_construction_work"] for result in partition_results)
    classification_work = sum(result["predicate_classification_work"] for result in partition_results)
    matching_work = sum(result["signature_index_work"] for result in partition_results)
    baseline_work = trace_generation_work
    total_work = (
        trace_generation_work
        + oracle_verification_work
        + partition_work
        + classification_work
        + matching_work
    )
    predicate_mismatches = sum(
        candidate["digest_mismatches"]
        for candidates in candidates_by_template.values()
        for candidate in candidates
    )
    false_positives = 0
    false_negatives = 0
    if digest_mismatches or predicate_mismatches:
        raise AssertionError("Canonical oracle or predicate comparison failed")

    potential_reuse = max(
        (
            depth["potential_reusable_sha_work"]
            for result in partition_results
            for depth in result["depth_summaries"]
        ),
        default=0,
    )
    aggregate = {
        "tested_candidates": sum(len(candidates) for candidates in candidates_by_template.values()),
        "partition_trees": len(partition_results),
        "partition_construction_work": partition_work,
        "predicate_classification_work": classification_work,
        "signature_index_work": matching_work,
        "candidate_trace_generation_work": trace_generation_work,
        "canonical_oracle_verification_work": oracle_verification_work,
        "same_model_canonical_baseline_work": baseline_work,
        "total_work": total_work,
        "work_saved_vs_canonical_baseline": baseline_work - total_work,
        "CCF": baseline_work / total_work if total_work else 0.0,
        "maximum_single_subspace_partition_reuse_potential": potential_reuse,
        "sha_work_actually_eliminated": 0,
        "digest_mismatches": digest_mismatches,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exact": True,
    }
    return {
        "stage": "STAGE 52 PART 1 - EXACT NONCE-DOMAIN SUBSPACE PARTITIONING",
        "source_part1_implementation": "research.stage51.part1.nonce_cube_anf_test",
        "candidate_definition": "Two real Bitcoin templates; the 8-bit nonce cube centered on each template's known accepted nonce, using little-endian wire encoding.",
        "partition_bit_orders": partition_orders,
        "operation_model": {
            "schedule_word_work": 14,
            "round_work": 26,
            "feed_forward_word_work": 1,
            "compression_work": COMPRESSION_WORK,
            "same_model_baseline": "One shared first-block midstate plus two complete nonce-dependent SHA-256 compressions per candidate.",
            "signature_index_work_per_schedule_node": SCHEDULE_SIGNATURE_KEY_WORK,
            "signature_index_work_per_round_node": ROUND_SIGNATURE_KEY_WORK,
            "signature_index_work_per_feed_forward_node": FEED_FORWARD_SIGNATURE_KEY_WORK,
            "exact_reuse_rule": "Schedule expansions share only if all four recurrence operands match; round nodes share only if the full 8-word entering state and W[t] match; feed-forward adds share only if both operands match.",
            "accounting_note": "Signature matches are discovered post-hash and are reported as potential only. The experiment does not implement cache reuse and credits zero SHA work as actually eliminated.",
        },
        "benchmark_cases": partition_results,
        "aggregate": aggregate,
        "interpretation": "Predicate homogeneity is exact within each reported subspace. Post-hoc operation-signature matches are not credited as savings; actual SHA work eliminated by this experiment is zero.",
    }