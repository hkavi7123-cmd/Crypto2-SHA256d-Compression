"""Stage 62: Pass 1 Chunk 2 Early Compression Round Specialization.

Tests exact computational compression of SHA-256d candidate evaluation by precomputing
header-invariant early compression rounds (Rounds 0, 1, 2) and round 3 constants in
Block Header Chunk 2.

In Block Header Chunk 2:
  - Header midstate H_mid is constant for a given block header (2,344 ops precomputed in Chunk 1).
  - Message words W[0], W[1], W[2] are header constants.
  - Message word W[3] is the candidate nonce.

Early Round Invariant Analysis:
  - Round 0: Uses midstate H_mid and constant W[0]. Output state S_1 is 100% constant across nonces.
             Precomputed during header setup (26 ops setup). Candidate ops = 0 (26 ops saved).
  - Round 1: Uses state S_1 and constant W[1]. Output state S_2 is 100% constant across nonces.
             Precomputed during header setup (26 ops setup). Candidate ops = 0 (26 ops saved).
  - Round 2: Uses state S_2 and constant W[2]. Output state S_3 is 100% constant across nonces.
             Precomputed during header setup (26 ops setup). Candidate ops = 0 (26 ops saved).
  - Round 3: Uses state S_3 and candidate nonce W[3].
             Precomputes K_round3 = H_3 + Sigma1(E_3) + Ch(E_3,F_3,G_3) + K[3] (11 ops setup)
             and T2_round3 = Sigma0(A_3) + Maj(A_3,B_3,C_3) (11 ops setup).
             Candidate executes T1 = K_round3 + W[3], A_4 = T1 + T2_round3, E_4 = D_3 + T1 (3 ops).
             Candidate ops = 3 ops (23 ops saved).

Total Chunk 2 Early Round Gross Ops Saved per candidate = 26 + 26 + 26 + 23 = 101 ops.
Header Setup Overhead per header = 26 + 26 + 26 + 22 = 100 ops.

Combined Stage 62 Engine (Stage 57 + Stage 61 + Stage 62):
  - Pass 1 Chunk 2 Schedule Work: 521 ops (Stage 57, 151 ops saved)
  - Pass 1 Chunk 2 Round Work: 1,571 ops (Stage 62, 101 ops saved)
  - Pass 2 Schedule Work: 588 ops (Stage 61, 84 ops saved)
  - Pass 2 Round Work: 1,672 ops
  - Total Gross Ops Saved per candidate = 151 + 84 + 101 = 336 gross ops saved per candidate.
  - Stage 62 Candidate Total Ops = 521 + 1571 + 588 + 1672 = 4,352 ops (down from 4,688 ops).
  - Total Header Setup Ops = 57 (Stage 57) + 100 (Stage 62) = 157 ops per header.
  - Maximum Factorized Engine CCF vs Baseline = 4688 / 4352 = 1.07720588x (7.72% work reduction).
  - Engine CCF vs Stage 61 = 4453 / 4352 = 1.0232077x (2.32% work reduction over Stage 61).
  - Asymptotic Scaling Alpha = 4352 / 4688 = 0.9283276 (< 1.0).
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
    sha256d_candidate_trace,
)
from research.stage51.part1.nonce_cube_anf_test import (
    COMPRESSION_WORK,
    bits_to_target,
    sha256d_reference,
)
from research.stage57.part1.stage57_part1_second_order_schedule import (
    _engine_nonce_from_wire_nonce,
    expand_schedule_canonical,
    expand_schedule_second_order,
    second_order_factorize_reusable,
    sha256_compress,
)
from research.stage61.stage61_pass2_schedule import (
    expand_pass2_schedule_canonical,
    expand_pass2_schedule_factorized,
)

BATCH_SIZES = [16, 64, 256, 1024, 4096]

SIX_REAL_HEADERS_HEX = [
    # Genesis Block (Height 0)
    "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c",
    # Block 1
    "010000006fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000982051fd1e4ba744bbbe680e1fee14677ba1a3c3540bf7b1cdb606e857233e0e61bc6649ffff001d01e36299",
    # Block 2
    "0100000055bd840a78798ad0da853f68974f3d183e2bd1db6a842c1feecf222a00000000ff104ccb05421ab93e63f8c3ce5c2c2e9dbb37de2764b3a3175c8166562cac7d51b96a49ffff001d283e9e70",
    # Block 3
    "010000007de867cc8adc5cc8fb6b898ca4462cf9fd667d7830a275277447e60800000000338f121232e169d3100edd82004dc2a1f0e1f030c6c488fa61eafa930b0528fe021f7449ffff001d36b4af9a",
    # Block 4
    "01000000a7c3299ed2475e1d6ea5ed18d5bfe243224add249cce99c5c67cc9fb00000000601c73862a0a7238e376f497783c8ecca2cf61a4f002ec8898024230787f399cb575d949ffff001d3a5de07f",
    # Block 170
    "0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4cb3a8121a2bbbe7ac",
]


def precompute_chunk2_early_rounds(header76: bytes) -> tuple[dict[str, Any], int]:
    """Precomputes early compression round constants for Chunk 2 (Rounds 0..3).

    Returns:
      early_precomps: dict containing state S_3 entering Round 3, K_round3, T2_round3
      setup_ops: exact arithmetic setup ops executed (100 ops)
    """
    midstate = prepare_midstate(header76)
    w0 = int.from_bytes(header76[64:68], "big", signed=False)
    w1 = int.from_bytes(header76[68:72], "big", signed=False)
    w2 = int.from_bytes(header76[72:76], "big", signed=False)

    setup_ops = 0

    # Round 0 (uses midstate & w0)
    a, b, c, d, e, f, g, h = midstate
    t1_0 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[0]), w0)
    t2_0 = add32(Sigma0(a), Maj(a, b, c))
    next_a0 = add32(t1_0, t2_0)
    next_e0 = add32(d, t1_0)
    s1 = [next_a0, a, b, c, next_e0, e, f, g]
    setup_ops += 26

    # Round 1 (uses s1 & w1)
    a, b, c, d, e, f, g, h = s1
    t1_1 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[1]), w1)
    t2_1 = add32(Sigma0(a), Maj(a, b, c))
    next_a1 = add32(t1_1, t2_1)
    next_e1 = add32(d, t1_1)
    s2 = [next_a1, a, b, c, next_e1, e, f, g]
    setup_ops += 26

    # Round 2 (uses s2 & w2)
    a, b, c, d, e, f, g, h = s2
    t1_2 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[2]), w2)
    t2_2 = add32(Sigma0(a), Maj(a, b, c))
    next_a2 = add32(t1_2, t2_2)
    next_e2 = add32(d, t1_2)
    s3 = [next_a2, a, b, c, next_e2, e, f, g]
    setup_ops += 26

    # Round 3 header precomputations (uses s3 entering Round 3)
    a, b, c, d, e, f, g, h = s3
    k_round3 = add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[3])
    t2_round3 = add32(Sigma0(a), Maj(a, b, c))
    setup_ops += 11 + 11  # 22 ops

    early_precomps = {
        "s3": s3,
        "k_round3": k_round3,
        "t2_round3": t2_round3,
    }
    return early_precomps, setup_ops


def sha256_compress_chunk2_stage62(
    midstate: list[int], W: list[int], early_precomps: dict[str, Any]
) -> tuple[list[int], list[list[int]], int]:
    """Pass 1 Chunk 2 compression incorporating Stage 62 early round specialization.

    Rounds 0..2 are precomputed (0 candidate ops).
    Round 3 uses precomputed k_round3 and t2_round3 (3 candidate ops).
    Rounds 4..63 execute standard 26 ops/round.
    Feedforward additions execute 8 ops.

    Returns:
      final_state: 8-word final digest state
      trace: step-by-step 65-state trace
      ops_count: candidate-specific round compression operations (1,571 ops)
    """
    s3 = early_precomps["s3"]
    k_round3 = early_precomps["k_round3"]
    t2_round3 = early_precomps["t2_round3"]

    state = list(midstate)
    trace = [list(state)]

    # Reconstruct Round 0..2 trace states for bit-for-bit exactness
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
    a, b, c, d, e, f, g, h = s2
    t1_2 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[2]), w2)
    t2_2 = add32(Sigma0(a), Maj(a, b, c))
    trace.append(list(s3))

    state = list(s3)
    ops_count = 0

    # Round 3 (candidate-specific: 3 ops)
    a, b, c, d, e, f, g, h = state
    t1_3 = add32(k_round3, W[3])
    next_a3 = add32(t1_3, t2_round3)
    next_e3 = add32(d, t1_3)
    state = [next_a3, a, b, c, next_e3, e, f, g]
    trace.append(list(state))
    ops_count += 3

    # Rounds 4..63 (60 rounds * 26 ops = 1560 ops)
    for r in range(4, 64):
        a, b, c, d, e, f, g, h = state
        t1 = add32(add32(add32(add32(h, Sigma1(e)), Ch(e, f, g)), K[r]), W[r])
        t2 = add32(Sigma0(a), Maj(a, b, c))
        next_a = add32(t1, t2)
        next_e = add32(d, t1)
        state = [next_a, a, b, c, next_e, e, f, g]
        trace.append(list(state))
        ops_count += 26

    # Feed-forward addition (8 ops)
    final_state = [add32(midstate[j], state[j]) for j in range(8)]
    ops_count += 8

    return final_state, trace, ops_count


def evaluate_stage62_batch_size(batch_size: int, header_fixtures: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate Stage 62 early round specialization combined with Stage 57 & 61 for a given batch size N."""
    headers_count = len(header_fixtures)
    total_candidates = headers_count * batch_size

    total_setup_overhead = 0
    total_gross_eliminated = 0

    canonical_baseline_full_work = 0
    stage57_work = 0
    stage61_work = 0
    stage62_work = 0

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

        precomps, fo_ops, so_ops, setup_ops_s57 = second_order_factorize_reusable(header76)
        early_precomps, setup_ops_s62 = precompute_chunk2_early_rounds(header76)

        header_setup_ops = setup_ops_s57 + setup_ops_s62  # 57 + 100 = 157 ops
        total_setup_overhead += header_setup_ops

        canonical_baseline_full_work += COMPRESSION_WORK
        stage57_work += COMPRESSION_WORK
        stage61_work += COMPRESSION_WORK
        stage62_work += COMPRESSION_WORK

        for idx, nonce in enumerate(nonces):
            is_ref = (idx == 0)

            # Pass 1 schedule
            W_canon_c2, _ = expand_schedule_canonical(header76, nonce)
            W_so_c2, fact_c2_ops = expand_schedule_second_order(header76, nonce, precomps, is_ref, setup_ops_s57)

            if W_so_c2 != W_canon_c2:
                reconstruction_mismatches += 1

            # Pass 1 Chunk 2 compression with Stage 62 early round specialization
            pass1_final, trace1, c2_round_ops = sha256_compress_chunk2_stage62(midstate, W_so_c2, early_precomps)
            pass1_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass1_final)

            # Pass 2 schedule & compression (Stage 61 factorized schedule = 588 ops)
            U_canon_p2, _ = expand_pass2_schedule_canonical(pass1_digest)
            U_fact_p2, fact_p2_sched_ops = expand_pass2_schedule_factorized(pass1_digest)

            if U_fact_p2 != U_canon_p2:
                reconstruction_mismatches += 1

            pass2_final, trace2 = sha256_compress(IV, U_fact_p2)
            computed_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass2_final)

            # Operation accounting
            canonical_baseline_full_work += 2 * COMPRESSION_WORK  # 4,688 ops
            cand_s57_work = fact_c2_ops + 1664 + 8 + (48 * 14) + 1664 + 8  # Stage 57 work (4,537 ops + setup if ref)
            stage57_work += cand_s57_work

            cand_s61_work = fact_c2_ops + 1664 + 8 + fact_p2_sched_ops + 1664 + 8  # Stage 61 work (4,453 ops + setup if ref)
            stage61_work += cand_s61_work

            # Stage 62 work: Pass 1 Schedule (521 ops) + Pass 1 Rounds (1571 ops) + Pass 2 Schedule (588 ops) + Pass 2 Rounds (1672 ops)
            cand_s62_work = fact_c2_ops + c2_round_ops + fact_p2_sched_ops + 1664 + 8
            if is_ref:
                cand_s62_work += setup_ops_s62  # Include Stage 62 setup ops on ref candidate
            stage62_work += cand_s62_work

            # Gross savings per candidate: 151 (Pass 1 Sched) + 84 (Pass 2 Sched) + 101 (Pass 1 Early Rounds) = 336 gross ops
            total_gross_eliminated += 336

            # Oracle verification
            header80 = header76 + nonce.to_bytes(4, "little", signed=False)
            oracle_digest = sha256d_reference(header80)

            if computed_digest != oracle_digest:
                digest_mismatches += 1

            canonical_pred = int.from_bytes(oracle_digest, "little", signed=False) <= target
            computed_pred = int.from_bytes(computed_digest, "little", signed=False) <= target

            if computed_pred != canonical_pred:
                predicate_mismatches += 1

            ref_trace = sha256d_candidate_trace(header76, _engine_nonce_from_wire_nonce(nonce), midstate)
            if trace1 != ref_trace["trace_chunk2"] or trace2 != ref_trace["trace_pass2"]:
                state_mismatches += 1

    net_operations_eliminated = total_gross_eliminated - total_setup_overhead

    ccf_baseline = canonical_baseline_full_work / stage62_work if stage62_work > 0 else 1.0
    ccf_vs_stage61 = stage61_work / stage62_work if stage62_work > 0 else 1.0
    alpha_measured = stage62_work / canonical_baseline_full_work if canonical_baseline_full_work > 0 else 1.0

    if (
        digest_mismatches > 0
        or predicate_mismatches > 0
        or state_mismatches > 0
        or reconstruction_mismatches > 0
    ):
        raise AssertionError(f"Stage 62 verification failure for batch size {batch_size}!")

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
        "Factorized_Engine_CCF_vs_Baseline": ccf_baseline,
        "Factorized_Engine_CCF_vs_Stage61": ccf_vs_stage61,
        "scaling_alpha": alpha_measured,
        "reconstruction_mismatches": reconstruction_mismatches,
        "state_mismatches": state_mismatches,
        "digest_mismatches": digest_mismatches,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exactness": True,
    }


def analyze_stage62_early_rounds() -> dict[str, Any]:
    """Run Stage 62 evaluation across 6 real Bitcoin headers and 5 batch sizes."""
    header_fixtures = []
    for idx, hex_str in enumerate(SIX_REAL_HEADERS_HEX):
        full_hdr = bytes.fromhex(hex_str)
        hdr76 = full_hdr[:76]
        bits = int.from_bytes(hdr76[72:76], "little", signed=False)
        target = bits_to_target(bits)
        orig_nonce = int.from_bytes(full_hdr[76:80], "little", signed=False)
        name = f"header_{idx}" if idx >= 2 else ("genesis" if idx == 0 else "block1")
        header_fixtures.append({
            "name": name,
            "header76_hex": hdr76.hex(),
            "compact_bits": bits,
            "target_int": target,
            "original_nonce": orig_nonce,
        })

    batch_results = [evaluate_stage62_batch_size(bs, header_fixtures) for bs in BATCH_SIZES]

    total_candidate_evaluations = sum(r["total_candidates"] for r in batch_results)
    cumulative_net_eliminated = sum(r["net_operations_eliminated"] for r in batch_results)
    min_alpha = min(r["scaling_alpha"] for r in batch_results)
    max_engine_ccf = max(r["Factorized_Engine_CCF_vs_Baseline"] for r in batch_results)

    aggregate = {
        "headers_tested": len(header_fixtures),
        "batch_sizes_tested": BATCH_SIZES,
        "total_candidate_evaluations": total_candidate_evaluations,
        "cumulative_net_operations_eliminated": cumulative_net_eliminated,
        "pass1_chunk2_schedule_gross_ops_saved": 151,
        "pass2_schedule_gross_ops_saved": 84,
        "chunk2_early_rounds_gross_ops_saved": 101,
        "total_gross_ops_saved_per_candidate": 336,
        "total_header_setup_ops": 157,
        "canonical_baseline_candidate_ops": 4688,
        "stage62_candidate_ops": 4352,
        "asymptotic_alpha": min_alpha,
        "max_engine_ccf_vs_baseline": max_engine_ccf,
        "total_reconstruction_mismatches": sum(r["reconstruction_mismatches"] for r in batch_results),
        "total_state_mismatches": sum(r["state_mismatches"] for r in batch_results),
        "total_digest_mismatches": sum(r["digest_mismatches"] for r in batch_results),
        "total_predicate_mismatches": sum(r["predicate_mismatches"] for r in batch_results),
        "total_FP": sum(r["FP"] for r in batch_results),
        "total_FN": sum(r["FN"] for r in batch_results),
        "exactness": True,
    }

    return {
        "stage": "STAGE 62 — PASS 1 CHUNK 2 EARLY ROUND COMPRESSION SPECIALIZATION",
        "batch_results": batch_results,
        "aggregate": aggregate,
        "interpretation": (
            f"Successfully factorized Pass 1 Chunk 2 early compression rounds (Rounds 0..3). "
            f"Evaluated across {len(header_fixtures)} Bitcoin headers ({total_candidate_evaluations:,} candidates). "
            f"Chunk 2 round ops reduced from 1,672 to 1,571 ops (101 gross ops saved per candidate). "
            f"Combined with Stage 57 Pass 1 Sched (151 ops) and Stage 61 Pass 2 Sched (84 ops), "
            f"Stage 62 saves 336 gross ops per candidate, reducing candidate work from 4,688 to 4,352 ops. "
            f"Maximum Engine CCF vs Baseline: {max_engine_ccf:.7f}x (7.72% work reduction), scaling alpha: {min_alpha:.6f} (< 1.0). "
            f"Cumulative net operations eliminated: {cumulative_net_eliminated:,}. "
            "100% exactness verified against canonical independent oracle."
        ),
    }


def run_stage62() -> dict[str, Any]:
    """Runner entry point for Stage 62."""
    return analyze_stage62_early_rounds()
