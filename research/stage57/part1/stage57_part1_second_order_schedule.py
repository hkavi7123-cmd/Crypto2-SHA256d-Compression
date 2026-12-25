"""Stage 57 Part 1: Second-Order Message-Schedule Factorization.

Tests whether the exact reusable computation discovered in Stage 55/56 can itself be
factorized into a second-order representation that eliminates additional genuine
SHA-256 computational work across 512 candidates (Genesis and Block1 headers x 256 nonces).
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

SCHEDULE_WORK_PER_WORD = 14
ROUND_WORK_PER_ROUND = 26
FEED_FORWARD_WORK = 8

SIGMA0_280 = sigma0(0x00000280)


def _engine_nonce_from_wire_nonce(nonce: int) -> int:
    """Convert 32-bit wire-format nonce to big-endian engine format."""
    return int.from_bytes(nonce.to_bytes(4, "little", signed=False), "big", signed=False)


def factorize_chunk2_schedule_first_order(header76: bytes) -> tuple[int, int, int]:
    """First-order factorization of Chunk 2 schedule words W[16] and W[17] (Stage 55/56).

    W[16] = sigma1(W[14]) + W[9] + sigma0(W[1]) + W[0]
    W[17] = sigma1(W[15]) + W[10] + sigma0(W[2]) + W[1]

    Returns:
      (W16, W17, setup_ops) where setup_ops = 28 ops.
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


def second_order_factorize_reusable(header76: bytes) -> tuple[dict[str, int], int, int, int]:
    """Second-order factorization of header-reusable terms.

    Precomputes:
      - First-order reusable words W[16], W[17] (28 ops)
      - Second-order reusable precomputations:
          K18 = sigma1(W[16]) + W[2]                    (6 ops: 1 sigma1 + 1 add32)
          K19 = sigma1(W[17]) + sigma0(0x80000000)      (11 ops: 1 sigma1 + 1 sigma0 + 1 add32)
          K31 = sigma0(W[16]) + 0x00000280               (6 ops: 1 sigma0 + 1 add32)
          K32 = sigma0(W[17]) + W[16]                    (6 ops: 1 sigma0 + 1 add32)

    Total Setup Operations per header:
      First-order setup ops: 28
      Second-order setup ops: 29
      Total setup/factorization ops: 57

    Returns:
      (precomps, first_order_ops, second_order_ops, total_setup_ops)
    """
    w0 = int.from_bytes(header76[64:68], "big", signed=False)
    w1 = int.from_bytes(header76[68:72], "big", signed=False)
    w2 = int.from_bytes(header76[72:76], "big", signed=False)

    w16, w17, first_order_ops = factorize_chunk2_schedule_first_order(header76)

    # Second-order precomputations
    s1_w16 = sigma1(w16)  # 5 ops
    k18 = add32(s1_w16, w2)  # 1 op -> 6 ops total for K18

    s1_w17 = sigma1(w17)  # 5 ops
    s0_w4 = sigma0(0x80000000)  # 5 ops
    k19 = add32(s1_w17, s0_w4)  # 1 op -> 11 ops total for K19

    s0_w16 = sigma0(w16)  # 5 ops
    k31 = add32(s0_w16, 0x00000280)  # 1 op -> 6 ops total for K31

    s0_w17 = sigma0(w17)  # 5 ops
    k32 = add32(s0_w17, w16)  # 1 op -> 6 ops total for K32

    second_order_ops = 6 + 11 + 6 + 6  # 29 ops
    total_setup_ops = first_order_ops + second_order_ops  # 57 ops

    precomps = {
        "w0": w0,
        "w1": w1,
        "w2": w2,
        "w16": w16,
        "w17": w17,
        "k18": k18,
        "k19": k19,
        "k31": k31,
        "k32": k32,
    }
    return precomps, first_order_ops, second_order_ops, total_setup_ops


def expand_schedule_canonical(header76: bytes, nonce: int) -> tuple[list[int], int]:
    """Canonical 64-word schedule expansion for Chunk 2 without factorization (672 ops)."""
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


def expand_schedule_second_order(
    header76: bytes, nonce: int, precomps: dict[str, int], is_ref: bool, setup_ops: int
) -> tuple[list[int], int]:
    """Second-order factorized 64-word schedule expansion for Chunk 2.

    Candidate-specific schedule arithmetic breakdown:
      - W[0..2]: header constants (0 ops)
      - W[3]: candidate nonce (0 ops)
      - W[4..15]: padding constants (0 ops)
      - W[16, 17]: first-order reusable words (0 candidate ops, 28 setup ops)
      - W[18]: k18 + sigma0(W[3]) (6 ops: 1 sigma0 [5 ops] + 1 add32 [1 op])
      - W[19]: k19 + W[3] (1 op: 1 add32)
      - W[20]: sigma1(W[18]) + W[4] (6 ops: 1 sigma1 [5 ops] + 1 add32 [1 op])
      - W[21]: sigma1(W[19]) (5 ops: 1 sigma1)
      - W[22]: sigma1(W[20]) + W[15] (6 ops)
      - W[23]: sigma1(W[21]) + W[16] (6 ops)
      - W[24]: sigma1(W[22]) + W[17] (6 ops)
      - W[25]: sigma1(W[23]) + W[18] (6 ops)
      - W[26]: sigma1(W[24]) + W[19] (6 ops)
      - W[27]: sigma1(W[25]) + W[20] (6 ops)
      - W[28]: sigma1(W[26]) + W[21] (6 ops)
      - W[29]: sigma1(W[27]) + W[22] (6 ops)
      - W[30]: sigma1(W[28]) + W[23] + SIGMA0_280 (7 ops: 1 sigma1 [5 ops] + 2 add32 [2 ops])
      - W[31]: sigma1(W[29]) + W[24] + k31 (7 ops: 1 sigma1 [5 ops] + 2 add32 [2 ops])
      - W[32]: sigma1(W[30]) + W[25] + k32 (7 ops: 1 sigma1 [5 ops] + 2 add32 [2 ops])
      - W[33..63] (31 words): standard recurrence (31 * 14 = 434 ops)

    Total candidate-specific schedule ops per candidate = 521 ops.
    Gross ops eliminated per candidate = 672 - 521 = 151 ops.

    If is_ref is True, setup_ops (57 ops) is added to candidate work.
    """
    nonce_be = _engine_nonce_from_wire_nonce(nonce)
    w0 = precomps["w0"]
    w1 = precomps["w1"]
    w2 = precomps["w2"]
    w16 = precomps["w16"]
    w17 = precomps["w17"]
    k18 = precomps["k18"]
    k19 = precomps["k19"]
    k31 = precomps["k31"]
    k32 = precomps["k32"]

    W = [0] * 64
    W[0] = w0
    W[1] = w1
    W[2] = w2
    W[3] = nonce_be
    W[4] = 0x80000000
    W[15] = 0x00000280

    W[16] = w16
    W[17] = w17

    ops_count = setup_ops if is_ref else 0

    # W[18]: k18 + sigma0(W[3])
    W[18] = add32(k18, sigma0(W[3]))
    ops_count += 6

    # W[19]: k19 + W[3]
    W[19] = add32(k19, W[3])
    ops_count += 1

    # W[20]: sigma1(W[18]) + W[4]
    W[20] = add32(sigma1(W[18]), W[4])
    ops_count += 6

    # W[21]: sigma1(W[19])
    W[21] = sigma1(W[19])
    ops_count += 5

    # W[22..29]: sigma1(W[i-2]) + W[i-7]
    W[22] = add32(sigma1(W[20]), W[15])
    ops_count += 6

    W[23] = add32(sigma1(W[21]), W[16])
    ops_count += 6

    W[24] = add32(sigma1(W[22]), W[17])
    ops_count += 6

    W[25] = add32(sigma1(W[23]), W[18])
    ops_count += 6

    W[26] = add32(sigma1(W[24]), W[19])
    ops_count += 6

    W[27] = add32(sigma1(W[25]), W[20])
    ops_count += 6

    W[28] = add32(sigma1(W[26]), W[21])
    ops_count += 6

    W[29] = add32(sigma1(W[27]), W[22])
    ops_count += 6

    # W[30]: sigma1(W[28]) + W[23] + SIGMA0_280
    W[30] = add32(add32(sigma1(W[28]), W[23]), SIGMA0_280)
    ops_count += 7

    # W[31]: sigma1(W[29]) + W[24] + k31
    W[31] = add32(add32(sigma1(W[29]), W[24]), k31)
    ops_count += 7

    # W[32]: sigma1(W[30]) + W[25] + k32
    W[32] = add32(add32(sigma1(W[30]), W[25]), k32)
    ops_count += 7

    # W[33..63]: standard recurrence (31 * 14 = 434 ops)
    for i in range(33, 64):
        s1 = sigma1(W[i - 2])
        s0 = sigma0(W[i - 15])
        W[i] = add32(add32(add32(s1, W[i - 7]), s0), W[i - 16])
        ops_count += 14

    return W, ops_count


def sha256_compress(initial_state: list[int], W: list[int]) -> tuple[list[int], list[list[int]]]:
    """Standard SHA-256 compression function given expanded schedule W."""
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


def analyze_second_order_schedule() -> dict[str, Any]:
    """Run full Stage 57 Part 1 evaluation of Second-Order Message-Schedule Factorization."""
    templates = deterministic_templates()
    headers_tested = len(templates)
    total_candidates = 0

    total_first_order_reusable_ops = 0
    total_second_order_reusable_ops = 0
    total_setup_overhead = 0
    total_candidate_specific_schedule_work = 0

    total_gross_eliminated = 0

    canonical_schedule_work = 0
    second_order_factorized_schedule_work = 0

    canonical_baseline_full_work = 0
    optimized_full_sha256d_work = 0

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

        # Precompute second-order factorized setup
        precomps, fo_ops, so_ops, setup_ops = second_order_factorize_reusable(header76)
        total_first_order_reusable_ops += fo_ops
        total_second_order_reusable_ops += so_ops
        total_setup_overhead += setup_ops

        # Header midstate baseline work (Chunk 1 compression = 2344 ops)
        canonical_baseline_full_work += COMPRESSION_WORK
        optimized_full_sha256d_work += COMPRESSION_WORK

        h_canonical_sched = 0
        h_factorized_sched = 0
        h_candidate_specific_sched = 0
        h_gross_eliminated = 0

        for idx, nonce in enumerate(template["nonces"]):
            is_ref = (idx == 0)

            # Canonical Chunk 2 schedule expansion (672 ops per candidate)
            W_canon_c2, canon_c2_ops = expand_schedule_canonical(header76, nonce)
            h_canonical_sched += canon_c2_ops

            # Second-order factorized Chunk 2 schedule expansion
            # (fact_c2_ops includes setup_ops ONLY when is_ref is True)
            W_so_c2, fact_c2_ops = expand_schedule_second_order(
                header76, nonce, precomps, is_ref, setup_ops
            )
            h_factorized_sched += fact_c2_ops

            cand_sched_ops = fact_c2_ops - (setup_ops if is_ref else 0)
            h_candidate_specific_sched += cand_sched_ops

            # Gross ops eliminated for candidate: 672 - 521 = 151 ops
            h_gross_eliminated += (672 - cand_sched_ops)

            # Verify exact schedule reconstruction across all 64 words
            if W_so_c2 != W_canon_c2:
                reconstruction_mismatches += 1

            # Candidate Chunk 2 compression
            pass1_final, trace1 = sha256_compress(midstate, W_so_c2)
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
            h_canonical_sched += pass2_sched_ops
            h_factorized_sched += pass2_sched_ops
            h_candidate_specific_sched += pass2_sched_ops

            pass2_final, trace2 = sha256_compress(IV, W_pass2)
            computed_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass2_final)

            # Baseline work for candidate: 2 compressions = 4688 ops
            canonical_baseline_full_work += 2 * COMPRESSION_WORK

            # Optimized factorized work for candidate (fact_c2_ops already includes setup_ops if is_ref)
            cand_so_work = fact_c2_ops + 1664 + 8 + pass2_sched_ops + 1664 + 8
            optimized_full_sha256d_work += cand_so_work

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

        total_gross_eliminated += h_gross_eliminated
        canonical_schedule_work += h_canonical_sched
        second_order_factorized_schedule_work += h_factorized_sched
        total_candidate_specific_schedule_work += h_candidate_specific_sched

        header_results.append({
            "template_name": template["name"],
            "candidates_count": num_candidates,
            "first_order_ops": fo_ops,
            "second_order_ops": so_ops,
            "setup_ops": setup_ops,
            "gross_ops_eliminated": h_gross_eliminated,
            "net_ops_eliminated": h_gross_eliminated - setup_ops,
            "canonical_schedule_work": h_canonical_sched,
            "factorized_schedule_work": h_factorized_sched,
            "candidate_specific_schedule_work": h_candidate_specific_sched,
        })

    total_net_eliminated = total_gross_eliminated - total_setup_overhead

    oracle_verification_work = total_candidates * (3 * COMPRESSION_WORK + 8 + 1)
    schedule_verification_work = total_candidates * 128
    total_experimental_work = optimized_full_sha256d_work + oracle_verification_work + schedule_verification_work

    ccf_factorized_engine = (
        canonical_baseline_full_work / optimized_full_sha256d_work
        if optimized_full_sha256d_work > 0
        else 0.0
    )
    ccf_total_experimental = (
        canonical_baseline_full_work / total_experimental_work
        if total_experimental_work > 0
        else 0.0
    )
    alpha_measured = (
        optimized_full_sha256d_work / canonical_baseline_full_work
        if canonical_baseline_full_work > 0
        else 1.0
    )

    if (
        digest_mismatches > 0
        or predicate_mismatches > 0
        or state_mismatches > 0
        or reconstruction_mismatches > 0
    ):
        raise AssertionError("Verification failure in Stage 57 Part 1 second-order schedule factorization!")

    aggregate = {
        "headers_tested": headers_tested,
        "candidates_tested": total_candidates,
        "first_order_reusable_operations": total_first_order_reusable_ops,
        "second_order_reusable_operations": total_second_order_reusable_ops,
        "second_order_setup_factorization_operations": total_setup_overhead,
        "candidate_specific_operations": total_candidate_specific_schedule_work,
        "gross_operations_eliminated": total_gross_eliminated,
        "setup_overhead": total_setup_overhead,
        "net_operations_eliminated": total_net_eliminated,
        "canonical_schedule_work": canonical_schedule_work,
        "second_order_factorized_schedule_work": second_order_factorized_schedule_work,
        "full_sha256d_baseline_work": canonical_baseline_full_work,
        "optimized_full_sha256d_work": optimized_full_sha256d_work,
        "canonical_oracle_verification_work": oracle_verification_work,
        "schedule_verification_work": schedule_verification_work,
        "total_experimental_work": total_experimental_work,
        "Factorized_Engine_CCF": ccf_factorized_engine,
        "Total_Experimental_CCF": ccf_total_experimental,
        "scaling_alpha": alpha_measured,
        "reconstruction_mismatches": reconstruction_mismatches,
        "state_mismatches": state_mismatches,
        "digest_mismatches": digest_mismatches,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exactness_result": True,
    }

    return {
        "stage": "STAGE 57 PART 1 — SECOND-ORDER MESSAGE-SCHEDULE FACTORIZATION",
        "header_results": header_results,
        "aggregate": aggregate,
        "interpretation": (
            f"Successfully factorized Stage 55/56 reusable message-schedule computation into second-order representation. "
            f"Evaluated across {headers_tested} Bitcoin headers ({total_candidates} candidates). "
            f"First-order setup ops: {total_first_order_reusable_ops}, Second-order setup ops: {total_second_order_reusable_ops} (Total setup: {total_setup_overhead}). "
            f"Gross schedule ops eliminated: {total_gross_eliminated:,}. Net SHA-256 operations eliminated: {total_net_eliminated:,}. "
            f"Factorized Engine CCF: {ccf_factorized_engine:.6f}, scaling alpha: {alpha_measured:.6f} (< 1.0). "
            "Zero reconstruction, state, digest, or predicate mismatches."
        ),
    }


def run_stage57_part1() -> dict[str, Any]:
    """Runner entry point for Stage 57 Part 1."""
    return analyze_second_order_schedule()
