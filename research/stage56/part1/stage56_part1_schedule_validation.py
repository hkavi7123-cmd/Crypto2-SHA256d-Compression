"""Stage 56 Part 1: Message-Schedule Factorization Validation.

Independently validates whether Stage 55 message-schedule factorization achieves
genuine reusable SHA-256 operation reduction after setup costs, measuring setup overhead,
gross/net eliminated operations, and scaling alpha across 512 candidates (2 headers x 256 nonces).
"""

from __future__ import annotations

import struct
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

SCHEDULE_WORK_PER_WORD = 14  # 1 sigma1 (5 ops) + 1 sigma0 (5 ops) + 3 add32 (4 ops) = 14 ops
ROUND_WORK_PER_ROUND = 26
FEED_FORWARD_WORK = 8


def _engine_nonce_from_wire_nonce(nonce: int) -> int:
    return int.from_bytes(nonce.to_bytes(4, "little", signed=False), "big", signed=False)


def factorize_chunk2_schedule_independent(header76: bytes) -> tuple[int, int, int]:
    """Independent derivation of Chunk 2 factorized schedule words W[16] and W[17].

    Chunk 2 message words:
      W[0] = header76[64:68]
      W[1] = header76[68:72]
      W[2] = header76[72:76]
      W[3] = nonce (candidate-dependent)
      W[4] = 0x80000000
      W[5..14] = 0
      W[15] = 0x00000280 (640 bits length)

    Algebraic expressions:
      W[16] = sigma1(W[14]) + W[9] + sigma0(W[1]) + W[0]
      W[17] = sigma1(W[15]) + W[10] + sigma0(W[2]) + W[1]

    Neither W[16] nor W[17] depends on W[3], so they are header-constant across all candidates.

    Returns:
      (W16, W17, setup_ops)
      setup_ops = 2 words * 14 ops/word = 28 ops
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
    setup_ops = 28

    return w16, w17, setup_ops


def expand_schedule_canonical(header76: bytes, nonce: int) -> tuple[list[int], int]:
    """Canonical 64-word schedule expansion for Chunk 2 without factorization."""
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
    for i in range(16, 64):
        s1 = sigma1(W[i - 2])
        s0 = sigma0(W[i - 15])
        W[i] = add32(add32(add32(s1, W[i - 7]), s0), W[i - 16])
        ops_count += 14

    return W, ops_count


def expand_schedule_factorized(
    header76: bytes, nonce: int, factorized_w16: int, factorized_w17: int, is_ref: bool
) -> tuple[list[int], int]:
    """Factorized 64-word schedule expansion for Chunk 2."""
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
        # Reused factorized words (0 ops consumed during candidate execution)
        W[16] = factorized_w16
        W[17] = factorized_w17

    for i in range(18, 64):
        s1 = sigma1(W[i - 2])
        s0 = sigma0(W[i - 15])
        W[i] = add32(add32(add32(s1, W[i - 7]), s0), W[i - 16])
        ops_count += 14

    return W, ops_count


def sha256_compress(initial_state: list[int], W: list[int]) -> tuple[list[int], list[list[int]]]:
    """Standard SHA-256 compression given expanded W."""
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


def analyze_schedule_validation() -> dict[str, Any]:
    """Run independent validation of Stage 55 message-schedule factorization."""
    templates = deterministic_templates()
    headers_tested = len(templates)

    total_candidates = 0

    reusable_schedule_ops = 28  # 2 words * 14 ops per header
    total_setup_overhead = 0
    total_gross_eliminated = 0
    total_net_eliminated = 0

    canonical_schedule_work = 0
    factorized_schedule_work = 0
    candidate_specific_schedule_work = 0

    canonical_baseline_full_work = 0
    factorized_engine_full_work = 0

    reconstruction_mismatches = 0
    state_mismatches = 0
    digest_mismatches = 0
    predicate_mismatches = 0
    false_positives = 0
    false_negatives = 0

    header_results = []

    for template in templates:
        header76 = bytes.fromhex(template["header76_hex"])
        midstate = prepare_midstate(header76)
        num_candidates = len(template["nonces"])
        total_candidates += num_candidates

        # Header midstate baseline work
        canonical_baseline_full_work += COMPRESSION_WORK
        factorized_engine_full_work += COMPRESSION_WORK

        # Header factorized setup
        w16_fact, w17_fact, setup_ops = factorize_chunk2_schedule_independent(header76)
        total_setup_overhead += setup_ops
        factorized_engine_full_work += setup_ops
        factorized_schedule_work += setup_ops

        header_gross_eliminated = 0
        header_canonical_sched = 0
        header_factorized_sched = 0
        header_candidate_specific_sched = 0

        for idx, nonce in enumerate(template["nonces"]):
            is_ref = (idx == 0)

            # Canonical Chunk 2 schedule expansion (672 ops)
            W_canon_chunk2, canon_c2_ops = expand_schedule_canonical(header76, nonce)
            header_canonical_sched += canon_c2_ops

            # Factorized Chunk 2 schedule expansion (672 ops for ref, 644 ops for non-ref)
            W_fact_chunk2, fact_c2_ops = expand_schedule_factorized(
                header76, nonce, w16_fact, w17_fact, is_ref
            )
            header_factorized_sched += fact_c2_ops
            header_candidate_specific_sched += fact_c2_ops

            if not is_ref:
                header_gross_eliminated += 28

            # Verify schedule reconstruction
            if W_fact_chunk2 != W_canon_chunk2:
                reconstruction_mismatches += 1

            # Candidate Chunk 2 compression
            pass1_final, trace1 = sha256_compress(midstate, W_fact_chunk2)
            pass1_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass1_final)

            # Pass 2 schedule & compression (672 sched ops)
            second = bytearray(64)
            second[:32] = pass1_digest
            second[32] = 0x80
            struct.pack_into(">Q", second, 56, 256)
            words3 = list(struct.unpack(">16I", bytes(second)))

            from research.stage44.sha256_engine import sha256_compress_with_trace
            _, _, W_pass2 = sha256_compress_with_trace(IV, words3)
            pass2_sched_ops = 48 * 14  # 672 ops
            header_canonical_sched += pass2_sched_ops
            header_factorized_sched += pass2_sched_ops
            header_candidate_specific_sched += pass2_sched_ops

            pass2_final, trace2 = sha256_compress(IV, W_pass2)
            computed_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass2_final)

            # Baseline work for this candidate: 2 compressions = 4688 ops
            canonical_baseline_full_work += 2 * COMPRESSION_WORK

            # Factorized work for this candidate
            cand_fact_work = fact_c2_ops + 1664 + 8 + pass2_sched_ops + 1664 + 8
            factorized_engine_full_work += cand_fact_work

            # Canonical oracle verification
            header80 = header76 + nonce.to_bytes(4, "little", signed=False)
            oracle_digest = sha256d_reference(header80)

            if computed_digest != oracle_digest:
                digest_mismatches += 1

            canonical_pred = int.from_bytes(oracle_digest, "little", signed=False) <= int(template["target_int"])
            computed_pred = int.from_bytes(computed_digest, "little", signed=False) <= int(template["target_int"])

            if computed_pred != canonical_pred:
                predicate_mismatches += 1

            ref_trace = sha256d_candidate_trace(
                header76, _engine_nonce_from_wire_nonce(nonce), midstate
            )
            if trace1 != ref_trace["trace_chunk2"] or trace2 != ref_trace["trace_pass2"]:
                state_mismatches += 1

        total_gross_eliminated += header_gross_eliminated
        canonical_schedule_work += header_canonical_sched
        factorized_schedule_work += header_factorized_sched
        candidate_specific_schedule_work += header_candidate_specific_sched

        header_results.append({
            "template_name": template["name"],
            "candidates_count": num_candidates,
            "setup_ops": setup_ops,
            "gross_ops_eliminated": header_gross_eliminated,
            "net_ops_eliminated": header_gross_eliminated - setup_ops,
            "canonical_schedule_work": header_canonical_sched,
            "factorized_schedule_work": header_factorized_sched,
        })

    total_net_eliminated = total_gross_eliminated - total_setup_overhead

    oracle_verification_work = total_candidates * (3 * COMPRESSION_WORK + 8 + 1)
    schedule_verification_work = total_candidates * 128
    total_experimental_work = factorized_engine_full_work + oracle_verification_work + schedule_verification_work

    ccf_factorized_engine = canonical_baseline_full_work / factorized_engine_full_work if factorized_engine_full_work > 0 else 0.0
    ccf_total_experimental = canonical_baseline_full_work / total_experimental_work if total_experimental_work > 0 else 0.0
    alpha_measured = factorized_engine_full_work / canonical_baseline_full_work if canonical_baseline_full_work > 0 else 1.0

    if (
        digest_mismatches > 0
        or predicate_mismatches > 0
        or state_mismatches > 0
        or reconstruction_mismatches > 0
    ):
        raise AssertionError("Verification failure in Stage 56 schedule validation!")

    aggregate = {
        "headers": headers_tested,
        "candidates": total_candidates,
        "reusable_schedule_operations": reusable_schedule_ops,
        "factorization_setup_operations": total_setup_overhead,
        "candidate_specific_schedule_operations": candidate_specific_schedule_work,
        "gross_operations_eliminated": total_gross_eliminated,
        "setup_overhead": total_setup_overhead,
        "net_operations_eliminated": total_net_eliminated,
        "canonical_schedule_work": canonical_schedule_work,
        "factorized_schedule_work": factorized_schedule_work,
        "full_sha256d_baseline_work": canonical_baseline_full_work,
        "full_sha256d_factorized_work": factorized_engine_full_work,
        "canonical_oracle_verification_work": oracle_verification_work,
        "schedule_verification_work": schedule_verification_work,
        "total_experimental_work": total_experimental_work,
        "Factorized_Engine_CCF": ccf_factorized_engine,
        "Total_Experimental_CCF": ccf_total_experimental,
        "alpha_measured": alpha_measured,
        "reconstruction_mismatches": reconstruction_mismatches,
        "state_mismatches": state_mismatches,
        "digest_mismatches": digest_mismatches,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exact": True,
    }

    return {
        "stage": "STAGE 56 PART 1 — MESSAGE-SCHEDULE FACTORIZATION VALIDATION",
        "header_results": header_results,
        "aggregate": aggregate,
        "interpretation": (
            f"Independently validated Stage 55 factorization across 512 candidates. "
            f"Gross schedule ops eliminated: {total_gross_eliminated:,}. Setup overhead: {total_setup_overhead}. "
            f"Net SHA-256 operations eliminated: {total_net_eliminated:,}. "
            f"Factorized Engine CCF: {ccf_factorized_engine:.6f}, alpha: {alpha_measured:.6f} (< 1.0). "
            "Zero reconstruction, state, digest, or predicate mismatches."
        ),
    }


def run_stage56_part1() -> dict[str, Any]:
    return analyze_schedule_validation()
