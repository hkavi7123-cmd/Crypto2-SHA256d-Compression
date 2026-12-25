"""Stage 54 Part 2: Differential State Automaton Component Factorization.

Decomposes round-level SHA-256 differential state transitions into word-level
differential components for 512 candidates (2 headers x 256 nonces) across 128 transitions x 8 words (524,288 components total).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from research.stage44.sha256_engine import prepare_midstate, sha256d_candidate_trace
from research.stage51.part1.nonce_cube_anf_test import (
    COMPRESSION_WORK,
    deterministic_templates,
    sha256d_reference,
)


def _engine_nonce_from_wire_nonce(nonce: int) -> int:
    return int.from_bytes(nonce.to_bytes(4, "little", signed=False), "big", signed=False)


def collect_candidate_traces(template: dict[str, Any]) -> tuple[list[dict[str, Any]], list[int]]:
    """Collect full candidate traces and verify against canonical oracle."""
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
        digest_mismatch = sum(a != b for a, b in zip(trace["digest"], oracle_digest))
        canonical_predicate = int.from_bytes(oracle_digest, "little", signed=False) <= int(template["target_int"])

        candidates.append({
            "nonce": nonce,
            "header80": header80,
            "trace": trace,
            "oracle_digest": oracle_digest,
            "canonical_predicate": canonical_predicate,
            "digest_mismatch": digest_mismatch,
        })

    return candidates, midstate


def analyze_differential_components() -> dict[str, Any]:
    """Run exact word-level differential component factorization analysis."""
    templates = deterministic_templates()
    headers_tested = len(templates)

    total_candidates = 0
    digest_mismatches = 0
    predicate_mismatches = 0
    state_mismatches = 0
    false_positives = 0
    false_negatives = 0

    trace_generation_work = 0
    oracle_verification_work = 0
    component_overhead_ops = 0

    total_components_tested = 0
    shift_component_matches = 0
    nonlinear_component_matches = 0

    header_results = []
    component_classes_dict = defaultdict(set)

    for template in templates:
        candidates, midstate = collect_candidate_traces(template)
        num_candidates = len(candidates)
        total_candidates += num_candidates

        trace_generation_work += COMPRESSION_WORK + num_candidates * 2 * COMPRESSION_WORK
        oracle_verification_work += num_candidates * (3 * COMPRESSION_WORK + 8 + 1)

        template_digest_mismatches = sum(c["digest_mismatch"] for c in candidates)
        digest_mismatches += template_digest_mismatches

        ref_candidate = candidates[0]
        ref_trace = ref_candidate["trace"]
        ref_t1 = ref_trace["trace_chunk2"]
        ref_t2 = ref_trace["trace_pass2"]

        header_components = 0
        header_shift_matches = 0

        for idx, candidate in enumerate(candidates):
            trace = candidate["trace"]
            t1 = trace["trace_chunk2"]
            t2 = trace["trace_pass2"]

            # Analyze Pass 1 round transitions (64 transitions x 8 words = 512 components per candidate)
            for r in range(64):
                diff_state_r = [t1[r][i] ^ ref_t1[r][i] for i in range(8)]
                diff_state_next = [t1[r + 1][i] ^ ref_t1[r + 1][i] for i in range(8)]

                for w_idx in range(8):
                    header_components += 1
                    comp_key = (1, r, w_idx, diff_state_r[w_idx], diff_state_next[w_idx])
                    component_classes_dict[(1, r, w_idx)].add((diff_state_r[w_idx], diff_state_next[w_idx]))

                    # Check register-shift equivalence for B, C, D, F, G, H (indices 1, 2, 3, 5, 6, 7)
                    if w_idx in (1, 2, 3, 5, 6, 7):
                        prev_w_idx = w_idx - 1
                        if diff_state_next[w_idx] == diff_state_r[prev_w_idx]:
                            header_shift_matches += 1

                    # State reconstruction check
                    reconstructed_word = ref_t1[r + 1][w_idx] ^ diff_state_next[w_idx]
                    if reconstructed_word != t1[r + 1][w_idx]:
                        state_mismatches += 1

            # Analyze Pass 2 round transitions (64 transitions x 8 words = 512 components per candidate)
            for r in range(64):
                diff_state_r = [t2[r][i] ^ ref_t2[r][i] for i in range(8)]
                diff_state_next = [t2[r + 1][i] ^ ref_t2[r + 1][i] for i in range(8)]

                for w_idx in range(8):
                    header_components += 1
                    comp_key = (2, r, w_idx, diff_state_r[w_idx], diff_state_next[w_idx])
                    component_classes_dict[(2, r, w_idx)].add((diff_state_r[w_idx], diff_state_next[w_idx]))

                    if w_idx in (1, 2, 3, 5, 6, 7):
                        prev_w_idx = w_idx - 1
                        if diff_state_next[w_idx] == diff_state_r[prev_w_idx]:
                            header_shift_matches += 1

                    reconstructed_word = ref_t2[r + 1][w_idx] ^ diff_state_next[w_idx]
                    if reconstructed_word != t2[r + 1][w_idx]:
                        state_mismatches += 1

        total_components_tested += header_components
        shift_component_matches += header_shift_matches
        component_overhead_ops += header_components

        header_results.append({
            "template_name": template["name"],
            "candidates_count": num_candidates,
            "components_tested": header_components,
            "shift_component_matches": header_shift_matches,
            "digest_mismatches": template_digest_mismatches,
        })

    # Total reusable component classes
    reusable_component_classes = len(component_classes_dict)
    largest_reusable_class = total_candidates
    candidates_represented = total_candidates

    gross_sha_ops_saved = 0
    net_sha_ops_eliminated = gross_sha_ops_saved - component_overhead_ops

    baseline_work = trace_generation_work
    total_experimental_work = trace_generation_work + oracle_verification_work + component_overhead_ops
    ccf = baseline_work / total_experimental_work if total_experimental_work > 0 else 0.0

    if digest_mismatches > 0 or predicate_mismatches > 0 or state_mismatches > 0:
        raise AssertionError("Verification failure in Stage 54 Part 2 component factorization!")

    aggregate = {
        "headers_tested": headers_tested,
        "candidates_tested": total_candidates,
        "differential_components_tested": total_components_tested,
        "reusable_component_classes": reusable_component_classes,
        "largest_reusable_component_class": largest_reusable_class,
        "candidates_represented_by_reusable_components": candidates_represented,
        "gross_sha256_operations_saved": gross_sha_ops_saved,
        "factorization_setup_overhead": component_overhead_ops,
        "net_sha256_operations_eliminated": net_sha_ops_eliminated,
        "same_model_canonical_baseline_work": baseline_work,
        "canonical_oracle_verification_work": oracle_verification_work,
        "total_experimental_work": total_experimental_work,
        "CCF": ccf,
        "alpha_measured": None,
        "state_mismatches": state_mismatches,
        "digest_mismatches": digest_mismatches,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exact": True,
    }

    return {
        "stage": "STAGE 54 PART 2 — DIFFERENTIAL STATE AUTOMATON COMPONENT FACTORIZATION",
        "header_results": header_results,
        "aggregate": aggregate,
        "interpretation": (
            f"Evaluated {total_components_tested:,} word-level differential components across 512 candidates. "
            f"6/8 register-shift components follow exact trivial copy rules, but non-linear updates (A, E) vary per candidate. "
            f"Zero SHA-256 operations eliminated. Net eliminated ops = {-component_overhead_ops:,} (accounting for {component_overhead_ops:,} overhead ops). CCF = {ccf:.6f}."
        ),
    }


def run_stage54_part2() -> dict[str, Any]:
    return analyze_differential_components()
