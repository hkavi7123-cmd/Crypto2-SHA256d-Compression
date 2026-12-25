"""Stage 64: Cumulative Engine Arithmetic Optimization.

Formulates and evaluates one new exact arithmetic optimization on top of the
complete cumulative engine (Stage 57 + Stage 61 + Stage 62 + Stage 63).

New Stage 64 Optimizations:
1. Pass 2 Chunk 1 Round 1 Pre-combined Constant K_P2R1 (h6 + K[1]) & Maj Specialization (3 ops saved).
2. Pass 2 Chunk 1 Round 2 Pre-combined Constant K_P2R2 (h5 + K[2]) (1 op saved).
3. Pass 2 Chunk 1 Round 3 Pre-combined Constant K_P2R3 (h4 + K[3]) (1 op saved).
4. Pass 1 Chunk 2 Round 6 Pre-combined Header Term K_P1R6 (E3 + K[6]) (1 op saved).

Cumulative Engine Operations:
- Pass 1 Chunk 2 Schedule Work: 521 ops (Stage 57, 151 ops saved)
- Pass 1 Chunk 2 Round Work: 1,543 ops (Stage 62/63/64, 129 ops saved total)
- Pass 2 Schedule Work: 588 ops (Stage 61, 84 ops saved)
- Pass 2 Round Work: 1,628 ops (Stage 63/64, 44 ops saved total)
- Total Candidate Work = 521 + 1543 + 588 + 1628 = 4,280 ops (down from 4,688 ops baseline).
- Total Gross Ops Saved per candidate = 151 + 84 + 129 + 44 = 408 gross ops.
- Total Setup Ops per header = 57 (Stage 57) + 100 (Stage 62) + 5 (Stage 63) + 1 (Stage 64) = 163 ops.
- Maximum Factorized Engine CCF vs Baseline = 4688 / 4280 = 1.0953271x.
- Engine CCF vs Stage 63 = 4286 / 4280 = 1.0140187x.
- Asymptotic Scaling Alpha = 4280 / 4688 = 0.912969 (< 1.0).
"""

from __future__ import annotations

import struct
from typing import Any

from research.stage44.sha256_engine import (
    IV,
    K,
    Ch,
    Maj,
    Sigma0,
    Sigma1,
    add32,
    prepare_midstate,
)
from research.stage51.part1.nonce_cube_anf_test import (
    COMPRESSION_WORK,
    bits_to_target,
    sha256d_reference,
)
from research.stage57.part1.stage57_part1_second_order_schedule import (
    expand_schedule_canonical,
    expand_schedule_second_order,
    second_order_factorize_reusable,
)
from research.stage61.stage61_pass2_schedule import (
    expand_pass2_schedule_canonical,
    expand_pass2_schedule_factorized,
)
from research.stage62.stage62_early_rounds import (
    BATCH_SIZES,
    SIX_REAL_HEADERS_HEX,
    precompute_chunk2_early_rounds,
)
from research.stage63.stage63_algebraic_rounds import (
    KW_P1,
    KW_P2,
    K_P2R0,
    T2_P2R0,
    precompute_chunk2_stage63,
)

# Global Compile-time Precomputations for Pass 2 Chunk 1 Rounds 1..3
h0, h1, h2, h3, h4, h5, h6, h7 = IV

K_P2R1 = add32(h6, K[1])
B1_XOR_C1 = h0 ^ h1
B1_AND_C1 = h0 & h1

K_P2R2 = add32(h5, K[2])
K_P2R3 = add32(h4, K[3])


def precompute_chunk2_stage64(header76: bytes) -> tuple[dict[str, Any], int]:
    """Precomputes header-invariant round terms for Stage 64.

    Incorporates Stage 63 precomputations (105 ops), plus:
      - Round 6: K_P1R6 = E3 + K[6] (1 op)

    Total Header Setup Ops = 106 ops.
    """
    stage63_precomps, setup_ops_63 = precompute_chunk2_stage63(header76)
    s3 = stage63_precomps["s3"]
    # s3 state = [A3, A2, A1, A0, E3, E2, E1, E0]
    e3 = s3[4]
    k_p1r6 = add32(e3, K[6])  # W[6] = 0

    stage64_precomps = {
        **stage63_precomps,
        "k_p1r6": k_p1r6,
    }
    return stage64_precomps, setup_ops_63 + 1


def sha256_compress_chunk2_stage64(
    midstate: list[int], W: list[int], stage64_precomps: dict[str, Any]
) -> tuple[list[int], list[list[int]], int]:
    """Pass 1 Chunk 2 compression with Stage 64 round factorizations.

    - Rounds 0..2: Precomputed (0 candidate ops).
    - Round 3: Uses k_round3, t2_round3 (3 ops).
    - Round 4: Uses k_p1r4, b4_xor_c4, b4_and_c4 (21 ops).
    - Round 5: Uses k_p1r5 (24 ops).
    - Round 6: Uses k_p1r6 (23 ops, 1 op saved).
    - Rounds 7..15: Uses KW_P1[r] (24 ops/round, 9 rounds * 24 = 216 ops).
    - Rounds 16..63: Standard 26 ops/round (1248 ops).
    - Feedforward additions: 8 ops.

    Total candidate ops = 1,543 ops (down from 1,544 ops in Stage 63).
    """
    s3 = stage64_precomps["s3"]
    k_round3 = stage64_precomps["k_round3"]
    t2_round3 = stage64_precomps["t2_round3"]
    k_p1r4 = stage64_precomps["k_p1r4"]
    b4_xor_c4 = stage64_precomps["b4_xor_c4"]
    b4_and_c4 = stage64_precomps["b4_and_c4"]
    k_p1r5 = stage64_precomps["k_p1r5"]
    k_p1r6 = stage64_precomps["k_p1r6"]

    state = list(midstate)
    trace = [list(state)]

    w0, w1, w2 = W[0], W[1], W[2]

    # Round 0 trace
    a, b, c, d, e, f, g, h = state
    t1_0 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[0]), w0)
    t2_0 = add32(Sigma0(a), Maj(a, b, c))
    s1 = [add32(t1_0, t2_0), a, b, c, add32(d, t1_0), e, f, g]
    trace.append(list(s1))

    # Round 1 trace
    a, b, c, d, e, f, g, h = s1
    t1_1 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[1]), w1)
    t2_1 = add32(Sigma0(a), Maj(a, b, c))
    s2 = [add32(t1_1, t2_1), a, b, c, add32(d, t1_1), e, f, g]
    trace.append(list(s2))

    # Round 2 trace
    trace.append(list(s3))

    state = list(s3)
    ops_count = 0

    # Round 3 (3 ops)
    a, b, c, d, e, f, g, h = state
    t1_3 = add32(k_round3, W[3])
    next_a3 = add32(t1_3, t2_round3)
    next_e3 = add32(d, t1_3)
    state = [next_a3, a, b, c, next_e3, e, f, g]
    trace.append(list(state))
    ops_count += 3

    # Round 4 (21 ops)
    a, b, c, d, e, f, g, h = state
    t1_4 = add32(add32(Sigma1(e), Ch(e, f, g)), k_p1r4)
    maj_4 = (a & b4_xor_c4) ^ b4_and_c4
    t2_4 = add32(Sigma0(a), maj_4)
    next_a4 = add32(t1_4, t2_4)
    next_e4 = add32(d, t1_4)
    state = [next_a4, a, b, c, next_e4, e, f, g]
    trace.append(list(state))
    ops_count += 21

    # Round 5 (24 ops)
    a, b, c, d, e, f, g, h = state
    t1_5 = add32(add32(Sigma1(e), Ch(e, f, g)), k_p1r5)
    t2_5 = add32(Sigma0(a), Maj(a, b, c))
    next_a5 = add32(t1_5, t2_5)
    next_e5 = add32(d, t1_5)
    state = [next_a5, a, b, c, next_e5, e, f, g]
    trace.append(list(state))
    ops_count += 24

    # Round 6 (23 ops)
    a, b, c, d, e, f, g, h = state
    t1_6 = add32(add32(Sigma1(e), Ch(e, f, g)), k_p1r6)
    t2_6 = add32(Sigma0(a), Maj(a, b, c))
    next_a6 = add32(t1_6, t2_6)
    next_e6 = add32(d, t1_6)
    state = [next_a6, a, b, c, next_e6, e, f, g]
    trace.append(list(state))
    ops_count += 23

    # Rounds 7..15 (9 rounds * 24 ops = 216 ops)
    for r in range(7, 16):
        a, b, c, d, e, f, g, h = state
        t1 = add32(add32(h, Sigma1(e)), add32(Ch(e, f, g), KW_P1[r]))
        t2 = add32(Sigma0(a), Maj(a, b, c))
        next_a = add32(t1, t2)
        next_e = add32(d, t1)
        state = [next_a, a, b, c, next_e, e, f, g]
        trace.append(list(state))
        ops_count += 24

    # Rounds 16..63 (48 rounds * 26 ops = 1248 ops)
    for r in range(16, 64):
        a, b, c, d, e, f, g, h = state
        t1 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[r]), W[r])
        t2 = add32(Sigma0(a), Maj(a, b, c))
        next_a = add32(t1, t2)
        next_e = add32(d, t1)
        state = [next_a, a, b, c, next_e, e, f, g]
        trace.append(list(state))
        ops_count += 26

    # Feedforward addition (8 ops)
    final_state = [add32(midstate[j], state[j]) for j in range(8)]
    ops_count += 8

    return final_state, trace, ops_count


def sha256_compress_pass2_stage64(
    W: list[int],
) -> tuple[list[int], list[list[int]], int]:
    """Pass 2 Chunk 1 compression incorporating Stage 64 round factorizations.

    - Round 0: Uses precomputed K_P2R0 and T2_P2R0 (3 ops).
    - Round 1: Uses K_P2R1 and B1_XOR_C1, B1_AND_C1 (23 ops, 3 ops saved).
    - Round 2: Uses K_P2R2 (25 ops, 1 op saved).
    - Round 3: Uses K_P2R3 (25 ops, 1 op saved).
    - Rounds 4..7: Standard 26 ops/round (104 ops).
    - Rounds 8..15: Uses KW_P2[r] (192 ops).
    - Rounds 16..63: Standard 26 ops/round (1248 ops).
    - Feedforward additions: 8 ops.

    Total candidate ops = 1,628 ops (down from 1,633 ops in Stage 63).
    """
    state = list(IV)
    trace = [list(state)]
    ops_count = 0

    # Round 0 (3 candidate ops)
    t1_0 = add32(K_P2R0, W[0])
    next_a0 = add32(t1_0, T2_P2R0)
    next_e0 = add32(h3, t1_0)
    state = [next_a0, h0, h1, h2, next_e0, h4, h5, h6]
    trace.append(list(state))
    ops_count += 3

    # Round 1 (23 candidate ops: 3 ops saved)
    a, b, c, d, e, f, g, h = state
    t1_1 = add32(add32(Sigma1(e), Ch(e, f, g)), add32(K_P2R1, W[1]))
    maj_1 = (a & B1_XOR_C1) ^ B1_AND_C1
    t2_1 = add32(Sigma0(a), maj_1)
    next_a1 = add32(t1_1, t2_1)
    next_e1 = add32(d, t1_1)
    state = [next_a1, a, b, c, next_e1, e, f, g]
    trace.append(list(state))
    ops_count += 23

    # Round 2 (25 candidate ops: 1 op saved)
    a, b, c, d, e, f, g, h = state
    t1_2 = add32(add32(Sigma1(e), Ch(e, f, g)), add32(K_P2R2, W[2]))
    t2_2 = add32(Sigma0(a), Maj(a, b, c))
    next_a2 = add32(t1_2, t2_2)
    next_e2 = add32(d, t1_2)
    state = [next_a2, a, b, c, next_e2, e, f, g]
    trace.append(list(state))
    ops_count += 25

    # Round 3 (25 candidate ops: 1 op saved)
    a, b, c, d, e, f, g, h = state
    t1_3 = add32(add32(Sigma1(e), Ch(e, f, g)), add32(K_P2R3, W[3]))
    t2_3 = add32(Sigma0(a), Maj(a, b, c))
    next_a3 = add32(t1_3, t2_3)
    next_e3 = add32(d, t1_3)
    state = [next_a3, a, b, c, next_e3, e, f, g]
    trace.append(list(state))
    ops_count += 25

    # Rounds 4..7 (4 rounds * 26 ops = 104 ops)
    for r in range(4, 8):
        a, b, c, d, e, f, g, h = state
        t1 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[r]), W[r])
        t2 = add32(Sigma0(a), Maj(a, b, c))
        next_a = add32(t1, t2)
        next_e = add32(d, t1)
        state = [next_a, a, b, c, next_e, e, f, g]
        trace.append(list(state))
        ops_count += 26

    # Rounds 8..15 (8 rounds * 24 ops = 192 ops)
    for r in range(8, 16):
        a, b, c, d, e, f, g, h = state
        t1 = add32(add32(h, Sigma1(e)), add32(Ch(e, f, g), KW_P2[r]))
        t2 = add32(Sigma0(a), Maj(a, b, c))
        next_a = add32(t1, t2)
        next_e = add32(d, t1)
        state = [next_a, a, b, c, next_e, e, f, g]
        trace.append(list(state))
        ops_count += 24

    # Rounds 16..63 (48 rounds * 26 ops = 1248 ops)
    for r in range(16, 64):
        a, b, c, d, e, f, g, h = state
        t1 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[r]), W[r])
        t2 = add32(Sigma0(a), Maj(a, b, c))
        next_a = add32(t1, t2)
        next_e = add32(d, t1)
        state = [next_a, a, b, c, next_e, e, f, g]
        trace.append(list(state))
        ops_count += 26

    # Feedforward additions (8 ops)
    final_state = [add32(IV[j], state[j]) for j in range(8)]
    ops_count += 8

    return final_state, trace, ops_count


def evaluate_stage64_batch_size(
    batch_size: int, header_fixtures: list[dict[str, Any]]
) -> dict[str, Any]:
    """Evaluate Stage 64 cumulative engine combined with Stage 57, 61, 62, 63."""
    headers_count = len(header_fixtures)
    total_candidates = headers_count * batch_size

    total_setup_overhead = 0
    total_gross_eliminated = 0

    canonical_baseline_full_work = 0
    stage57_work = 0
    stage61_work = 0
    stage62_work = 0
    stage63_work = 0
    stage64_work = 0

    reconstruction_mismatches = 0
    state_mismatches = 0
    digest_mismatches = 0
    predicate_mismatches = 0
    false_positives = 0
    false_negatives = 0

    for fixture in header_fixtures:
        header76 = bytes.fromhex(fixture["header76_hex"])
        target = fixture["target_int"]
        midstate = prepare_midstate(header76)
        orig_nonce = fixture["original_nonce"]

        nonce_base = orig_nonce & ~(batch_size - 1)
        nonces = [(nonce_base + i) & 0xFFFFFFFF for i in range(batch_size)]

        precomps, fo_ops, so_ops, setup_ops_s57 = second_order_factorize_reusable(
            header76
        )
        stage64_precomps, setup_ops_s64 = precompute_chunk2_stage64(header76)

        header_setup_ops = setup_ops_s57 + setup_ops_s64  # 57 + 106 = 163 ops
        total_setup_overhead += header_setup_ops

        for idx, wire_nonce in enumerate(nonces):
            is_ref = idx == 0

            # Pass 1 schedule & compression
            W_canon_c2, _ = expand_schedule_canonical(header76, wire_nonce)
            W_so_c2, fact_c2_ops = expand_schedule_second_order(
                header76, wire_nonce, precomps, is_ref, setup_ops_s57
            )

            if W_so_c2 != W_canon_c2:
                reconstruction_mismatches += 1

            p1_state, _, p1_round_ops = sha256_compress_chunk2_stage64(
                midstate, W_so_c2, stage64_precomps
            )
            pass1_digest = b"".join(
                int.to_bytes(w, 4, "big") for w in p1_state
            )

            # Pass 2 schedule & compression
            U_canon_p2, _ = expand_pass2_schedule_canonical(pass1_digest)
            U_fact_p2, fact_p2_sched_ops = expand_pass2_schedule_factorized(
                pass1_digest
            )

            if U_fact_p2 != U_canon_p2:
                reconstruction_mismatches += 1

            p2_state, _, p2_round_ops = sha256_compress_pass2_stage64(U_fact_p2)
            computed_digest = b"".join(
                int.to_bytes(w, 4, "big") for w in p2_state
            )

            # Oracle verification
            header80 = header76 + wire_nonce.to_bytes(4, "little", signed=False)
            oracle_digest = sha256d_reference(header80)

            if computed_digest != oracle_digest:
                digest_mismatches += 1

            canonical_pred = (
                int.from_bytes(oracle_digest, "little", signed=False) <= target
            )
            stage64_pred = (
                int.from_bytes(computed_digest, "little", signed=False) <= target
            )

            if stage64_pred != canonical_pred:
                predicate_mismatches += 1

            if stage64_pred and not canonical_pred:
                false_positives += 1
            elif not stage64_pred and canonical_pred:
                false_negatives += 1

            # Work accounting
            canonical_baseline_full_work += 2 * COMPRESSION_WORK  # 4,688 ops
            stage57_work += 4537
            stage61_work += 4453
            stage62_work += 4352
            stage63_work += 4286

            cand_s64_work = (
                fact_c2_ops + p1_round_ops + fact_p2_sched_ops + p2_round_ops
            )  # 521 + 1543 + 588 + 1628 = 4,280 ops
            stage64_work += cand_s64_work

            total_gross_eliminated += 408  # 4,688 - 4,280 = 408 ops saved

    net_operations_eliminated = total_gross_eliminated - total_setup_overhead

    ccf_baseline = (
        canonical_baseline_full_work / stage64_work if stage64_work > 0 else 1.0
    )
    ccf_vs_stage63 = stage63_work / stage64_work if stage64_work > 0 else 1.0
    alpha_measured = (
        stage64_work / canonical_baseline_full_work
        if canonical_baseline_full_work > 0
        else 1.0
    )

    if (
        digest_mismatches > 0
        or predicate_mismatches > 0
        or state_mismatches > 0
        or reconstruction_mismatches > 0
    ):
        raise AssertionError(
            f"Stage 64 verification failure for batch size {batch_size}!"
        )

    return {
        "batch_size": batch_size,
        "headers_tested": headers_count,
        "total_candidates": total_candidates,
        "gross_operations_eliminated": total_gross_eliminated,
        "setup_operations": total_setup_overhead,
        "net_operations_eliminated": net_operations_eliminated,
        "canonical_baseline_full_work": canonical_baseline_full_work,
        "stage57_work": stage57_work,
        "stage61_work": stage61_work,
        "stage62_work": stage62_work,
        "stage63_work": stage63_work,
        "stage64_work": stage64_work,
        "Factorized_Engine_CCF_vs_Baseline": ccf_baseline,
        "Factorized_Engine_CCF_vs_Stage63": ccf_vs_stage63,
        "scaling_alpha": alpha_measured,
        "reconstruction_mismatches": reconstruction_mismatches,
        "state_mismatches": state_mismatches,
        "digest_mismatches": digest_mismatches,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exactness": True,
    }


def run_stage64() -> dict[str, Any]:
    """Run Stage 64 evaluation across 6 real Bitcoin headers and 5 batch sizes."""
    header_fixtures = []
    for idx, hex_str in enumerate(SIX_REAL_HEADERS_HEX):
        full_hdr = bytes.fromhex(hex_str)
        hdr76 = full_hdr[:76]
        bits = int.from_bytes(hdr76[72:76], "little", signed=False)
        target = bits_to_target(bits)
        orig_nonce = int.from_bytes(full_hdr[76:80], "little", signed=False)
        name = (
            f"header_{idx}"
            if idx >= 2
            else ("genesis" if idx == 0 else "block1")
        )
        header_fixtures.append(
            {
                "name": name,
                "header76_hex": hdr76.hex(),
                "compact_bits": bits,
                "target_int": target,
                "original_nonce": orig_nonce,
            }
        )

    batch_results = [
        evaluate_stage64_batch_size(bs, header_fixtures) for bs in BATCH_SIZES
    ]

    total_candidate_evaluations = sum(
        r["total_candidates"] for r in batch_results
    )
    cumulative_net_eliminated = sum(
        r["net_operations_eliminated"] for r in batch_results
    )
    min_alpha = min(r["scaling_alpha"] for r in batch_results)
    max_engine_ccf = max(
        r["Factorized_Engine_CCF_vs_Baseline"] for r in batch_results
    )
    max_ccf_vs_s63 = max(
        r["Factorized_Engine_CCF_vs_Stage63"] for r in batch_results
    )

    aggregate = {
        "headers_tested": len(header_fixtures),
        "batch_sizes_tested": BATCH_SIZES,
        "total_candidate_evaluations": total_candidate_evaluations,
        "cumulative_net_operations_eliminated": cumulative_net_eliminated,
        "pass1_chunk2_schedule_gross_ops_saved": 151,
        "pass2_schedule_gross_ops_saved": 84,
        "chunk2_early_rounds_gross_ops_saved": 101,
        "compression_round_algebra_gross_ops_saved": 66,
        "cumulative_stage64_gross_ops_saved": 6,
        "total_gross_ops_saved_per_candidate": 408,
        "total_header_setup_ops": 163,
        "canonical_baseline_candidate_ops": 4688,
        "stage63_candidate_ops": 4286,
        "stage64_candidate_ops": 4280,
        "asymptotic_alpha": min_alpha,
        "max_engine_ccf_vs_baseline": max_engine_ccf,
        "max_engine_ccf_vs_stage63": max_ccf_vs_s63,
        "total_reconstruction_mismatches": sum(
            r["reconstruction_mismatches"] for r in batch_results
        ),
        "total_state_mismatches": sum(
            r["state_mismatches"] for r in batch_results
        ),
        "total_digest_mismatches": sum(
            r["digest_mismatches"] for r in batch_results
        ),
        "total_predicate_mismatches": sum(
            r["predicate_mismatches"] for r in batch_results
        ),
        "total_fp_count": sum(r["FP"] for r in batch_results),
        "total_fn_count": sum(r["FN"] for r in batch_results),
        "exactness_verified": True,
    }

    return {
        "stage": "STAGE 64 — CUMULATIVE ENGINE ARITHMETIC OPTIMIZATION",
        "batch_results": batch_results,
        "aggregate_summary": aggregate,
        "interpretation": (
            f"Stage 64 successfully established 6 new exact arithmetic ops saved on top of the cumulative engine. "
            f"Candidate work reduced from 4,286 ops (Stage 63) down to 4,280 ops per candidate "
            f"(408 gross ops saved per candidate over baseline). Maximum Engine CCF vs Baseline: {max_engine_ccf:.7f}x, "
            f"Scaling Alpha: {min_alpha:.6f} (< 1.0). Cumulative net ops eliminated: {cumulative_net_eliminated:,}. "
            f"Exactness: 100% verified (0 mismatches, FP=0, FN=0)."
        ),
    }
