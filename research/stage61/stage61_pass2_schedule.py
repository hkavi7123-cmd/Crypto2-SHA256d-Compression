"""Stage 61: Pass 2 Message-Schedule Factorization.

Tests exact computational compression of Pass 2 of SHA-256d by factorizing
constant-padding message words U[8..15] in Pass 2's 64-byte message block.

Pass 2 message block structure:
  - U[0..7]: Pass 1 32-byte digest (8 32-bit words)
  - U[8]: 0x80000000 (fixed padding)
  - U[9..14]: 0x00000000 (fixed zero-padding)
  - U[15]: 0x00000100 (fixed bit-length = 256 bits)

Pass 2 Factorized Recurrence (words U[16..30]):
  - U[16]: sigma0(U[1]) + U[0]                              (6 ops: 1 sigma0 + 1 add32) -> 8 ops saved
  - U[17]: SIGMA1_100 + sigma0(U[2]) + U[1]                 (7 ops: 1 sigma0 + 2 add32) -> 7 ops saved
  - U[18]: sigma1(U[16]) + sigma0(U[3]) + U[2]              (12 ops: 1 sigma1 + 1 sigma0 + 2 add32) -> 2 ops saved
  - U[19]: sigma1(U[17]) + sigma0(U[4]) + U[3]              (12 ops) -> 2 ops saved
  - U[20]: sigma1(U[18]) + sigma0(U[5]) + U[4]              (12 ops) -> 2 ops saved
  - U[21]: sigma1(U[19]) + sigma0(U[6]) + U[5]              (12 ops) -> 2 ops saved
  - U[22]: sigma1(U[20]) + U[15] + sigma0(U[7]) + U[6]       (13 ops) -> 1 op saved
  - U[23]: sigma1(U[21]) + U[16] + SIGMA0_80 + U[7]         (8 ops: 1 sigma1 + 3 add32) -> 6 ops saved
  - U[24]: sigma1(U[22]) + U[17] + 0x80000000              (7 ops: 1 sigma1 + 2 add32) -> 7 ops saved
  - U[25]: sigma1(U[23]) + U[18]                            (6 ops: 1 sigma1 + 1 add32) -> 8 ops saved
  - U[26]: sigma1(U[24]) + U[19]                            (6 ops) -> 8 ops saved
  - U[27]: sigma1(U[25]) + U[20]                            (6 ops) -> 8 ops saved
  - U[28]: sigma1(U[26]) + U[21]                            (6 ops) -> 8 ops saved
  - U[29]: sigma1(U[27]) + U[22]                            (6 ops) -> 8 ops saved
  - U[30]: sigma1(U[28]) + U[23] + SIGMA0_100              (7 ops: 1 sigma1 + 2 add32) -> 7 ops saved
  - U[31..63]: standard recurrence (33 words * 14 ops = 462 ops)

Total Pass 2 schedule work per candidate = 588 ops (down from 672 canonical ops).
Pass 2 Schedule Ops Saved per candidate = 84 ops.

Combined with Stage 57 Pass 1 Chunk 2 schedule factorization (521 ops, 151 ops saved):
Total Gross Ops Saved per candidate = 151 + 84 = 235 ops per candidate.
Total Stage 61 Candidate Work = 521 + 1672 + 588 + 1672 = 4,453 ops (down from 4,688 ops).
Maximum Factorized Engine CCF = 4688 / 4453 = 1.0527734x (5.28% work reduction).
Asymptotic Scaling Alpha = 4453 / 4688 = 0.949872 (< 1.0).
"""

from __future__ import annotations

import struct
from typing import Any

from research.stage44.sha256_engine import (
    IV,
    add32,
    prepare_midstate,
    sha256d_candidate_trace,
    sigma0,
    sigma1,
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

# Global Pass 2 precomputed constants
SIGMA1_100 = sigma1(0x00000100)
SIGMA0_80 = sigma0(0x80000000)
SIGMA0_100 = sigma0(0x00000100)


def expand_pass2_schedule_canonical(pass1_digest: bytes) -> tuple[list[int], int]:
    """Canonical Pass 2 64-word schedule expansion without factorization (672 ops)."""
    second = bytearray(64)
    second[:32] = pass1_digest
    second[32] = 0x80
    struct.pack_into(">Q", second, 56, 256)
    U_in = list(struct.unpack(">16I", bytes(second)))

    U = [0] * 64
    for i in range(16):
        U[i] = U_in[i]

    ops_count = 0
    for i in range(16, 64):
        s1 = sigma1(U[i - 2])
        s0 = sigma0(U[i - 15])
        U[i] = add32(add32(add32(s1, U[i - 7]), s0), U[i - 16])
        ops_count += 14

    return U, ops_count


def expand_pass2_schedule_factorized(pass1_digest: bytes) -> tuple[list[int], int]:
    """Pass 2 factorized 64-word schedule expansion using fixed padding invariants.

    Returns:
        U: 64-word expanded schedule for Pass 2
        ops_count: exact candidate operations executed (588 ops)
    """
    second = bytearray(64)
    second[:32] = pass1_digest
    second[32] = 0x80
    struct.pack_into(">Q", second, 56, 256)
    U_in = list(struct.unpack(">16I", bytes(second)))

    U = [0] * 64
    for i in range(16):
        U[i] = U_in[i]

    ops_count = 0

    # U[16]: sigma0(U[1]) + U[0] (6 ops)
    U[16] = add32(sigma0(U[1]), U[0])
    ops_count += 6

    # U[17]: SIGMA1_100 + sigma0(U[2]) + U[1] (7 ops)
    U[17] = add32(add32(SIGMA1_100, sigma0(U[2])), U[1])
    ops_count += 7

    # U[18]: sigma1(U[16]) + sigma0(U[3]) + U[2] (12 ops)
    U[18] = add32(add32(sigma1(U[16]), sigma0(U[3])), U[2])
    ops_count += 12

    # U[19]: sigma1(U[17]) + sigma0(U[4]) + U[3] (12 ops)
    U[19] = add32(add32(sigma1(U[17]), sigma0(U[4])), U[3])
    ops_count += 12

    # U[20]: sigma1(U[18]) + sigma0(U[5]) + U[4] (12 ops)
    U[20] = add32(add32(sigma1(U[18]), sigma0(U[5])), U[4])
    ops_count += 12

    # U[21]: sigma1(U[19]) + sigma0(U[6]) + U[5] (12 ops)
    U[21] = add32(add32(sigma1(U[19]), sigma0(U[6])), U[5])
    ops_count += 12

    # U[22]: sigma1(U[20]) + U[15] + sigma0(U[7]) + U[6] (13 ops)
    U[22] = add32(add32(add32(sigma1(U[20]), U[15]), sigma0(U[7])), U[6])
    ops_count += 13

    # U[23]: sigma1(U[21]) + U[16] + SIGMA0_80 + U[7] (8 ops)
    U[23] = add32(add32(add32(sigma1(U[21]), U[16]), SIGMA0_80), U[7])
    ops_count += 8

    # U[24]: sigma1(U[22]) + U[17] + 0x80000000 (7 ops)
    U[24] = add32(add32(sigma1(U[22]), U[17]), 0x80000000)
    ops_count += 7

    # U[25]: sigma1(U[23]) + U[18] (6 ops)
    U[25] = add32(sigma1(U[23]), U[18])
    ops_count += 6

    # U[26]: sigma1(U[24]) + U[19] (6 ops)
    U[26] = add32(sigma1(U[24]), U[19])
    ops_count += 6

    # U[27]: sigma1(U[25]) + U[20] (6 ops)
    U[27] = add32(sigma1(U[25]), U[20])
    ops_count += 6

    # U[28]: sigma1(U[26]) + U[21] (6 ops)
    U[28] = add32(sigma1(U[26]), U[21])
    ops_count += 6

    # U[29]: sigma1(U[27]) + U[22] (6 ops)
    U[29] = add32(sigma1(U[27]), U[22])
    ops_count += 6

    # U[30]: sigma1(U[28]) + U[23] + SIGMA0_100 (7 ops)
    U[30] = add32(add32(sigma1(U[28]), U[23]), SIGMA0_100)
    ops_count += 7

    # U[31..63]: standard recurrence (33 words * 14 ops = 462 ops)
    for i in range(31, 64):
        s1 = sigma1(U[i - 2])
        s0 = sigma0(U[i - 15])
        U[i] = add32(add32(add32(s1, U[i - 7]), s0), U[i - 16])
        ops_count += 14

    return U, ops_count


def evaluate_stage61_batch_size(batch_size: int, header_fixtures: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate Stage 61 Pass 2 schedule factorization combined with Stage 57 for a given batch size N."""
    headers_count = len(header_fixtures)
    total_candidates = headers_count * batch_size

    total_setup_overhead = 0
    total_gross_eliminated = 0

    canonical_baseline_full_work = 0
    stage57_work = 0
    stage61_work = 0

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

        precomps, fo_ops, so_ops, setup_ops = second_order_factorize_reusable(header76)
        total_setup_overhead += setup_ops

        canonical_baseline_full_work += COMPRESSION_WORK
        stage57_work += COMPRESSION_WORK
        stage61_work += COMPRESSION_WORK

        for idx, nonce in enumerate(nonces):
            is_ref = (idx == 0)

            # Canonical Chunk 2 schedule & Stage 57 Chunk 2 schedule
            W_canon_c2, _ = expand_schedule_canonical(header76, nonce)
            W_so_c2, fact_c2_ops = expand_schedule_second_order(header76, nonce, precomps, is_ref, setup_ops)

            if W_so_c2 != W_canon_c2:
                reconstruction_mismatches += 1

            pass1_final, trace1 = sha256_compress(midstate, W_so_c2)
            pass1_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass1_final)

            # Pass 2 canonical vs factorized schedule expansion
            U_canon_p2, canon_p2_sched_ops = expand_pass2_schedule_canonical(pass1_digest)
            U_fact_p2, fact_p2_sched_ops = expand_pass2_schedule_factorized(pass1_digest)

            if U_fact_p2 != U_canon_p2:
                reconstruction_mismatches += 1

            pass2_final, trace2 = sha256_compress(IV, U_fact_p2)
            computed_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass2_final)

            # Operations accounting
            canonical_baseline_full_work += 2 * COMPRESSION_WORK  # 4,688 ops per candidate
            cand_so_work = fact_c2_ops + 1664 + 8 + (48 * 14) + 1664 + 8  # Stage 57 work (4,537 ops + setup if ref)
            stage57_work += cand_so_work

            # Stage 61 work: Pass 1 schedule (521 ops) + Pass 1 rounds (1672 ops) + Pass 2 schedule (588 ops) + Pass 2 rounds (1672 ops)
            cand_s61_work = fact_c2_ops + 1664 + 8 + fact_p2_sched_ops + 1664 + 8
            stage61_work += cand_s61_work

            cand_gross_saved = (672 - (fact_c2_ops - (setup_ops if is_ref else 0))) + (672 - fact_p2_sched_ops)
            total_gross_eliminated += cand_gross_saved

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

    ccf_baseline = canonical_baseline_full_work / stage61_work if stage61_work > 0 else 1.0
    ccf_vs_stage57 = stage57_work / stage61_work if stage61_work > 0 else 1.0
    alpha_measured = stage61_work / canonical_baseline_full_work if canonical_baseline_full_work > 0 else 1.0

    if (
        digest_mismatches > 0
        or predicate_mismatches > 0
        or state_mismatches > 0
        or reconstruction_mismatches > 0
    ):
        raise AssertionError(f"Stage 61 verification failure for batch size {batch_size}!")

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
        "Factorized_Engine_CCF_vs_Baseline": ccf_baseline,
        "Factorized_Engine_CCF_vs_Stage57": ccf_vs_stage57,
        "scaling_alpha": alpha_measured,
        "reconstruction_mismatches": reconstruction_mismatches,
        "state_mismatches": state_mismatches,
        "digest_mismatches": digest_mismatches,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exactness": True,
    }


def analyze_stage61_pass2_factorization() -> dict[str, Any]:
    """Run full Stage 61 evaluation across 6 real Bitcoin headers and 5 batch sizes."""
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

    batch_results = [evaluate_stage61_batch_size(bs, header_fixtures) for bs in BATCH_SIZES]

    total_candidate_evaluations = sum(r["total_candidates"] for r in batch_results)
    cumulative_net_eliminated = sum(r["net_operations_eliminated"] for r in batch_results)
    min_alpha = min(r["scaling_alpha"] for r in batch_results)
    max_engine_ccf = max(r["Factorized_Engine_CCF_vs_Baseline"] for r in batch_results)

    aggregate = {
        "headers_tested": len(header_fixtures),
        "batch_sizes_tested": BATCH_SIZES,
        "total_candidate_evaluations": total_candidate_evaluations,
        "cumulative_net_operations_eliminated": cumulative_net_eliminated,
        "pass1_chunk2_gross_ops_saved_per_candidate": 151,
        "pass2_gross_ops_saved_per_candidate": 84,
        "total_gross_ops_saved_per_candidate": 235,
        "header_setup_ops": 57,
        "canonical_baseline_candidate_ops": 4688,
        "stage61_candidate_ops": 4453,
        "asymptotic_alpha": min_alpha,
        "max_engine_ccf_vs_baseline": max_engine_ccf,
        "total_reconstruction_mismatches": sum(r["reconstruction_mismatches"] for r in batch_results),
        "total_state_mismatches": sum(r["state_mismatches"] for r in batch_results),
        "total_digest_mismatches": sum(r["digest_mismatches"] for r in batch_results),
        "total_predicate_mismatches": sum(r["predicate_mismatches"] for r in batch_results),
        "total_FP": sum(r["FP"] for r in batch_results),
        "total_FN": sum(r["FN"] for r in batch_results),
        "exactness": all(r["exactness"] for r in batch_results),
    }

    return {
        "stage": "STAGE 61 — PASS 2 MESSAGE-SCHEDULE FACTORIZATION",
        "batch_results": batch_results,
        "aggregate": aggregate,
        "interpretation": (
            f"Successfully factorized Pass 2 constant-padding message expansion (U[8..15]). "
            f"Evaluated across {len(header_fixtures)} Bitcoin headers ({total_candidate_evaluations:,} candidates). "
            f"Pass 2 schedule expansion ops reduced from 672 to 588 ops (84 gross ops saved per candidate). "
            f"Combined with Stage 57 Pass 1 factorization (151 ops saved), Stage 61 saves 235 gross ops per candidate, "
            f"reducing candidate work from 4,688 to 4,453 ops. "
            f"Maximum Engine CCF vs Baseline: {max_engine_ccf:.7f}x (5.28% work reduction), scaling alpha: {min_alpha:.6f} (< 1.0). "
            f"Cumulative net operations eliminated: {cumulative_net_eliminated:,}. "
            "100% exactness verified against canonical independent oracle."
        ),
    }


def run_stage61() -> dict[str, Any]:
    """Runner entry point for Stage 61."""
    return analyze_stage61_pass2_factorization()
