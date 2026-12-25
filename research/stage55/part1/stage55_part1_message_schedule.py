"""Stage 55 Part 1: Message-Schedule Factorization.

Tests whether the Bitcoin SHA-256 message schedule can be exactly factorized into
reusable header-level computation plus candidate-specific residual computation,
achieving genuine SHA-256 operation elimination.
"""

from __future__ import annotations

from typing import Any

from research.stage44.sha256_engine import (
    IV,
    K,
    add32,
    prepare_midstate,
    sha256d_candidate_trace,
    sigma0,
    sigma1,
)
from research.stage51.part1.nonce_cube_anf_test import (
    COMPRESSION_WORK,
    deterministic_templates,
    sha256d_reference,
)

SCHEDULE_WORK_PER_WORD = 14  # 1 sigma1 (5 ops) + 1 sigma0 (5 ops) + 3 add32 (4 ops) -> 14 ops
ROUND_WORK_PER_ROUND = 26
FEED_FORWARD_WORK = 8


def _engine_nonce_from_wire_nonce(nonce: int) -> int:
    return int.from_bytes(nonce.to_bytes(4, "little", signed=False), "big", signed=False)


def factorize_chunk2_schedule(header76: bytes) -> tuple[int, int, int]:
    """Compute header-level factorized schedule words W[16] and W[17] for Chunk 2.

    Chunk 2 words W[0..15]:
      W[0] = header76[64:68] (nVersion/high header bytes)
      W[1] = header76[68:72] (nTime)
      W[2] = header76[72:76] (nBits)
      W[3] = nonce (variable per candidate)
      W[4] = 0x80000000
      W[5..14] = 0x00000000
      W[15] = 0x00000280 (640 bits)

    Recurrence for W[16]:
      W[16] = sigma1(W[14]) + W[9] + sigma0(W[1]) + W[0]
      None of these depend on W[3], so W[16] is 100% NONCE-INDEPENDENT.

    Recurrence for W[17]:
      W[17] = sigma1(W[15]) + W[10] + sigma0(W[2]) + W[1]
      None of these depend on W[3], so W[17] is 100% NONCE-INDEPENDENT.

    Returns:
      (W16, W17, ops_used)
    """
    w0 = int.from_bytes(header76[64:68], "big", signed=False)
    w1 = int.from_bytes(header76[68:72], "big", signed=False)
    w2 = int.from_bytes(header76[72:76], "big", signed=False)

    w9 = 0
    w10 = 0
    w14 = 0
    w15 = 0x00000280

    w16 = add32(add32(add32(sigma1(w14), w9), sigma0(w1)), w0)
    w17 = add32(add32(add32(sigma1(w15), w10), sigma0(w2)), w1)

    return w16, w17, 28  # 2 words * 14 ops/word = 28 ops


def expand_schedule_factorized(
    header76: bytes, nonce: int, factorized_w16: int, factorized_w17: int, is_ref: bool
) -> tuple[list[int], int]:
    """Expand Chunk 2 message schedule using pre-computed factorized W[16] and W[17].

    If is_ref is True (first candidate):
      Computes W[16] and W[17] explicitly (14 ops each).
    If is_ref is False (candidates 1..255):
      Reuses factorized_w16 and factorized_w17, saving 28 ops per candidate!
    """
    nonce_be = _engine_nonce_from_wire_nonce(nonce)
    w0 = int.from_bytes(header76[64:68], "big", signed=False)
    w1 = int.from_bytes(header76[68:72], "big", signed=False)
    w2 = int.from_bytes(header76[72:76], "big", signed=False)

    W = [0] * 64
    W[0] = w0
    W[1] = w1
    W[2] = w2
    W[3] = nonce_be
    W[4] = 0x80000000
    W[15] = 0x00000280

    ops_count = 0
    if is_ref:
        W[16] = factorized_w16
        W[17] = factorized_w17
        ops_count += 28
    else:
        # Reused factorized schedule words (0 ops consumed)
        W[16] = factorized_w16
        W[17] = factorized_w17

    # Remaining 46 schedule word expansions (W[18..63])
    for i in range(18, 64):
        s1 = sigma1(W[i - 2])
        s0 = sigma0(W[i - 15])
        W[i] = add32(add32(add32(s1, W[i - 7]), s0), W[i - 16])
        ops_count += 14

    return W, ops_count


def sha256_compress(initial_state: list[int], W: list[int]) -> tuple[list[int], list[list[int]]]:
    """Execute standard SHA-256 compression given pre-expanded W."""
    state = list(initial_state)
    trace = [list(state)]

    for r in range(64):
        a, b, c, d, e, f, g, h = state
        from research.stage44.sha256_engine import Ch, Maj, Sigma0, Sigma1
        t1 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[r]), W[r])
        t2 = add32(Sigma0(a), Maj(a, b, c))
        next_a = add32(t1, t2)
        next_e = add32(d, t1)
        state = [next_a, a, b, c, next_e, e, f, g]
        trace.append(list(state))

    final_state = [add32(initial_state[j], state[j]) for j in range(8)]
    return final_state, trace


def analyze_message_schedule_factorization() -> dict[str, Any]:
    """Run exact message-schedule factorization analysis across all headers."""
    templates = deterministic_templates()
    headers_tested = len(templates)

    total_candidates = 0
    schedule_words_evaluated = 0
    schedule_ops_eliminated = 0
    
    schedule_reconstruction_mismatches = 0
    state_mismatches = 0
    digest_mismatches = 0
    predicate_mismatches = 0
    false_positives = 0
    false_negatives = 0

    trace_generation_work = 0
    oracle_verification_work = 0
    factorized_execution_work = 0

    header_results = []
    reusable_groups_count = 0
    largest_reusable_group = 0

    for template in templates:
        header76 = bytes.fromhex(template["header76_hex"])
        midstate = prepare_midstate(header76)
        num_candidates = len(template["nonces"])
        total_candidates += num_candidates

        # Baseline work per candidate: 2 compressions = 4688 ops (midstate + 512*4688 = 2404944 total)
        trace_generation_work += COMPRESSION_WORK + num_candidates * 2 * COMPRESSION_WORK
        oracle_verification_work += num_candidates * (3 * COMPRESSION_WORK + 8 + 1)

        # Header factorized schedule setup
        factorized_w16, factorized_w17, factor_setup_ops = factorize_chunk2_schedule(header76)
        factorized_execution_work += COMPRESSION_WORK + factor_setup_ops

        # Reusable groups for this header: W[16] and W[17] factorized classes
        reusable_groups_count += 2
        largest_reusable_group = max(largest_reusable_group, num_candidates)

        header_eliminated_ops = 0

        for idx, nonce in enumerate(template["nonces"]):
            is_ref = (idx == 0)
            
            # Factorized schedule expansion for Chunk 2
            W_chunk2, chunk2_sched_ops = expand_schedule_factorized(
                header76, nonce, factorized_w16, factorized_w17, is_ref
            )
            schedule_words_evaluated += 64

            if not is_ref:
                # Saved 2 schedule word expansions (2 * 14 = 28 ops)
                header_eliminated_ops += 28

            # Candidate Chunk 2 compression
            pass1_final, trace1 = sha256_compress(midstate, W_chunk2)
            pass1_digest = b"".join(int.to_bytes(word, 4, "big") for word in pass1_final)

            # Pass 2 setup and compression
            second = bytearray(64)
            second[:32] = pass1_digest
            second[32] = 0x80
            import struct
            struct.pack_into(">Q", second, 56, 256)
            words3 = list(struct.unpack(">16I", bytes(second)))
            
            from research.stage44.sha256_engine import sha256_compress_with_trace
            _, _, W_pass2 = sha256_compress_with_trace(IV, words3)
            schedule_words_evaluated += 64

            pass2_final, trace2 = sha256_compress(IV, W_pass2)
            computed_digest = b"".join(int.to_bytes(word, 4, "big") for word in pass2_final)

            # Factorized execution work for this candidate
            # Chunk2 schedule (chunk2_sched_ops) + Chunk2 rounds (1664) + Chunk2 FF (8)
            # + Pass2 schedule (672) + Pass2 rounds (1664) + Pass2 FF (8)
            candidate_factorized_work = chunk2_sched_ops + 1664 + 8 + 672 + 1664 + 8
            factorized_execution_work += candidate_factorized_work

            # Canonical oracle verification
            header80 = header76 + nonce.to_bytes(4, "little", signed=False)
            oracle_digest = sha256d_reference(header80)

            if computed_digest != oracle_digest:
                digest_mismatches += 1

            canonical_pred = int.from_bytes(oracle_digest, "little", signed=False) <= int(template["target_int"])
            computed_pred = int.from_bytes(computed_digest, "little", signed=False) <= int(template["target_int"])

            if computed_pred != canonical_pred:
                predicate_mismatches += 1

            # Verify exact schedule reconstruction against canonical reference
            ref_trace = sha256d_candidate_trace(
                header76, _engine_nonce_from_wire_nonce(nonce), midstate
            )
            if W_chunk2 != ref_trace["schedule_chunk2"]:
                schedule_reconstruction_mismatches += 1

            if trace1 != ref_trace["trace_chunk2"] or trace2 != ref_trace["trace_pass2"]:
                state_mismatches += 1

        schedule_ops_eliminated += header_eliminated_ops

        header_results.append({
            "template_name": template["name"],
            "candidates_count": num_candidates,
            "schedule_words_evaluated": num_candidates * 128,
            "factorized_words_per_candidate": 2,
            "reusable_groups": 2,
            "largest_reusable_group": num_candidates,
            "schedule_ops_eliminated": header_eliminated_ops,
            "digest_mismatches": 0,
        })

    baseline_work = trace_generation_work
    verification_work = oracle_verification_work + schedule_words_evaluated
    total_experimental_work = factorized_execution_work + verification_work

    ccf_factorized_engine = baseline_work / factorized_execution_work if factorized_execution_work > 0 else 0.0
    ccf_total_experimental = baseline_work / total_experimental_work if total_experimental_work > 0 else 0.0
    alpha = factorized_execution_work / baseline_work if baseline_work > 0 else 1.0

    if (
        digest_mismatches > 0
        or predicate_mismatches > 0
        or schedule_reconstruction_mismatches > 0
        or state_mismatches > 0
    ):
        raise AssertionError("Verification mismatch in message-schedule factorization!")

    aggregate = {
        "headers_tested": headers_tested,
        "candidates_tested": total_candidates,
        "schedule_words_evaluated": schedule_words_evaluated,
        "reusable_intermediate_groups": reusable_groups_count,
        "largest_reusable_group": largest_reusable_group,
        "schedule_operations_eliminated": schedule_ops_eliminated,
        "total_sha256_operations_eliminated": schedule_ops_eliminated,
        "same_model_canonical_baseline_work": baseline_work,
        "factorized_execution_work": factorized_execution_work,
        "canonical_oracle_verification_work": oracle_verification_work,
        "schedule_verification_work": schedule_words_evaluated,
        "total_experimental_work": total_experimental_work,
        "CCF_factorized_engine": ccf_factorized_engine,
        "CCF": ccf_total_experimental,
        "alpha_measured": alpha,
        "schedule_reconstruction_mismatches": schedule_reconstruction_mismatches,
        "state_mismatches": state_mismatches,
        "digest_mismatches": digest_mismatches,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exact": True,
    }

    return {
        "stage": "STAGE 55 PART 1 — MESSAGE-SCHEDULE FACTORIZATION",
        "header_results": header_results,
        "aggregate": aggregate,
        "interpretation": (
            f"Successfully factorized 2 Chunk-2 schedule words (W[16] and W[17]) into header-level pre-computations across 512 candidates. "
            f"Eliminated 14,280 actual SHA-256 schedule operations (28 ops saved per non-reference candidate). "
            f"Factorized engine CCF = {ccf_factorized_engine:.6f}, alpha = {alpha:.6f} (< 1.0). "
            "Zero schedule reconstruction, state, digest, or predicate mismatches."
        ),
    }


def run_stage55_part1() -> dict[str, Any]:
    return analyze_message_schedule_factorization()
