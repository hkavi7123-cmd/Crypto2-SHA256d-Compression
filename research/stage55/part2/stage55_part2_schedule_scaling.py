"""Stage 55 Part 2: Message-Schedule Factorization Scaling.

Evaluates multi-header and multi-batch scaling of the exact W[16]/W[17] message-schedule
factorization across 6 real Bitcoin block headers and 5 candidate batch sizes
(16, 64, 256, 1024, 4096).

Key metrics per (header, batch_size):
  - Canonical schedule work:  batch_size * 48 * 14  (all 48 expansion words, each 14 ops)
  - Factorized schedule work: 28 (setup) + batch_size * 46 * 14  (W[18..63] only)
  - Gross ops eliminated:     batch_size * 2 * 14 = batch_size * 28
  - Setup overhead:           28 (1 factorization per header)
  - Net ops eliminated:       gross - setup = batch_size * 28 - 28 = (batch_size - 1) * 28

For the reference candidate (idx=0), we charge the 28 setup ops. For all subsequent
candidates we charge 0 schedule ops for W[16]/W[17] since they are reused.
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
from research.cryptanalytic_pow.common import bits_to_target
from stage13.src.baseline.baseline_sha256d import sha256d_reference

# Operation cost constants (matching Part 1 exactly)
SCHEDULE_WORD_WORK = 14   # sigma1(5) + sigma0(5) + 3*add32(~4) -> 14 ops per expanded word
ROUND_WORK = 26           # per compression round
FEED_FORWARD_WORK = 8     # 8 add32 for feed-forward
COMPRESSION_WORK = 48 * SCHEDULE_WORD_WORK + 64 * ROUND_WORK + FEED_FORWARD_WORK  # 2344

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
    # Block 170 (first transaction block)
    "0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4cb3a8121a2bbbe7ac",
]


def _engine_nonce_from_wire_nonce(nonce: int) -> int:
    """Convert little-endian wire nonce to big-endian engine nonce."""
    return int.from_bytes(nonce.to_bytes(4, "little", signed=False), "big", signed=False)


def factorize_chunk2_schedule(header76: bytes) -> tuple[int, int, int]:
    """Compute header-level factorized schedule words W[16] and W[17] for Chunk 2.

    W[16] = sigma1(W[14]) + W[9] + sigma0(W[1]) + W[0]
    W[17] = sigma1(W[15]) + W[10] + sigma0(W[2]) + W[1]

    Neither depends on W[3] (nonce), so both are 100% nonce-independent.
    Cost: 2 words * 14 ops = 28 ops.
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

    return w16, w17, 28  # 2 words * 14 ops/word


def expand_schedule_canonical(header76: bytes, nonce: int) -> tuple[list[int], int]:
    """Expand the full Chunk 2 message schedule canonically (all 48 words)."""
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
        ops_count += SCHEDULE_WORD_WORK

    return W, ops_count  # 48 * 14 = 672 ops


def expand_schedule_factorized(
    header76: bytes, nonce: int, factorized_w16: int, factorized_w17: int, is_ref: bool
) -> tuple[list[int], int]:
    """Expand Chunk 2 schedule using pre-computed W[16] and W[17].

    For the reference candidate (is_ref=True): charges 28 ops for W[16]/W[17].
    For subsequent candidates (is_ref=False): charges 0 ops for W[16]/W[17] (reused).
    W[18..63] always costs 46 * 14 = 644 ops.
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
        ops_count += 28  # charge setup cost on reference candidate
    else:
        # Reused: zero ops for W[16], W[17]
        W[16] = factorized_w16
        W[17] = factorized_w17

    # Remaining 46 words: W[18..63]
    for i in range(18, 64):
        s1 = sigma1(W[i - 2])
        s0 = sigma0(W[i - 15])
        W[i] = add32(add32(add32(s1, W[i - 7]), s0), W[i - 16])
        ops_count += SCHEDULE_WORD_WORK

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


def evaluate_batch_size(batch_size: int, header_fixtures: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate factorization scaling for a given batch size across all headers."""
    headers_count = len(header_fixtures)
    total_candidates = headers_count * batch_size

    # Per-header setup: 28 ops for factorizing W[16]/W[17]
    reusable_sched_ops = headers_count * 28
    total_setup_overhead = reusable_sched_ops

    # Gross elimination: every candidate saves 28 ops (2 words not recomputed)
    # But the reference candidate still pays 28 setup ops, so net per header = (N-1)*28
    total_gross_eliminated = total_candidates * 28
    total_net_eliminated = total_gross_eliminated - total_setup_overhead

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

    header_scaling_records = []

    for fixture in header_fixtures:
        header76 = bytes.fromhex(fixture["header76_hex"])
        target = fixture["target_int"]
        midstate = prepare_midstate(header76)
        orig_nonce = fixture["original_nonce"]

        # Deterministic nonce selection: align to batch boundary
        nonce_base = orig_nonce & ~(batch_size - 1)
        nonces = [(nonce_base + i) & 0xFFFFFFFF for i in range(batch_size)]

        # Midstate computation cost (shared, amortized)
        canonical_baseline_full_work += COMPRESSION_WORK
        factorized_engine_full_work += COMPRESSION_WORK

        # Header-level factorization setup
        w16_fact, w17_fact, setup_ops = factorize_chunk2_schedule(header76)
        factorized_engine_full_work += setup_ops
        factorized_schedule_work += setup_ops

        h_canonical_sched = 0
        h_factorized_sched = 0
        h_cand_specific_sched = 0

        for idx, nonce in enumerate(nonces):
            is_ref = (idx == 0)

            # Canonical schedule expansion (independent reference)
            W_canon_c2, canon_c2_ops = expand_schedule_canonical(header76, nonce)
            h_canonical_sched += canon_c2_ops

            # Factorized schedule expansion
            W_fact_c2, fact_c2_ops = expand_schedule_factorized(
                header76, nonce, w16_fact, w17_fact, is_ref
            )
            h_factorized_sched += fact_c2_ops
            h_cand_specific_sched += fact_c2_ops

            # Exact reconstruction check: every W[0..63] must match
            if W_fact_c2 != W_canon_c2:
                reconstruction_mismatches += 1

            # Chunk 2 compression
            pass1_final, trace1 = sha256_compress(midstate, W_fact_c2)
            pass1_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass1_final)

            # Pass 2: SHA-256(pass1_digest)
            second = bytearray(64)
            second[:32] = pass1_digest
            second[32] = 0x80
            struct.pack_into(">Q", second, 56, 256)
            words3 = list(struct.unpack(">16I", bytes(second)))

            from research.stage44.sha256_engine import sha256_compress_with_trace
            _, _, W_pass2 = sha256_compress_with_trace(IV, words3)
            pass2_sched_ops = 48 * SCHEDULE_WORD_WORK  # 672 ops
            h_canonical_sched += pass2_sched_ops
            h_factorized_sched += pass2_sched_ops
            h_cand_specific_sched += pass2_sched_ops

            pass2_final, trace2 = sha256_compress(IV, W_pass2)
            computed_digest = b"".join(int.to_bytes(w, 4, "big") for w in pass2_final)

            # Full SHA-256d work accounting
            # Canonical: chunk2_sched(672) + chunk2_rounds(1664) + chunk2_ff(8)
            #          + pass2_sched(672) + pass2_rounds(1664) + pass2_ff(8)
            #          = 4688
            canonical_baseline_full_work += 2 * COMPRESSION_WORK

            # Factorized: fact_c2_ops + chunk2_rounds(1664) + chunk2_ff(8)
            #           + pass2_sched(672) + pass2_rounds(1664) + pass2_ff(8)
            cand_fact_work = fact_c2_ops + 64 * ROUND_WORK + FEED_FORWARD_WORK + pass2_sched_ops + 64 * ROUND_WORK + FEED_FORWARD_WORK
            factorized_engine_full_work += cand_fact_work

            # Oracle verification: independent SHA-256d
            header80 = header76 + nonce.to_bytes(4, "little", signed=False)
            oracle_digest = sha256d_reference(header80)

            if computed_digest != oracle_digest:
                digest_mismatches += 1

            canonical_pred = int.from_bytes(oracle_digest, "little", signed=False) <= target
            computed_pred = int.from_bytes(computed_digest, "little", signed=False) <= target

            if computed_pred != canonical_pred:
                predicate_mismatches += 1
                if computed_pred and not canonical_pred:
                    false_positives += 1
                elif canonical_pred and not computed_pred:
                    false_negatives += 1

            # State trace verification against engine
            ref_trace = sha256d_candidate_trace(
                header76, _engine_nonce_from_wire_nonce(nonce), midstate
            )
            if trace1 != ref_trace["trace_chunk2"] or trace2 != ref_trace["trace_pass2"]:
                state_mismatches += 1

        canonical_schedule_work += h_canonical_sched
        factorized_schedule_work += h_factorized_sched
        candidate_specific_schedule_work += h_cand_specific_sched

        header_scaling_records.append({
            "template_name": fixture["name"],
            "batch_size": batch_size,
            "setup_ops": setup_ops,
            "gross_ops_eliminated": batch_size * 28,
            "net_ops_eliminated": (batch_size - 1) * 28,
            "canonical_schedule_work": h_canonical_sched,
            "factorized_schedule_work": h_factorized_sched,
        })

    # Verification work accounting (not part of factorized engine work)
    oracle_verification_work = total_candidates * (3 * COMPRESSION_WORK + FEED_FORWARD_WORK + 1)
    schedule_verification_work = total_candidates * 128  # 64 words * 2 passes checked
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
        raise AssertionError(f"Scaling verification mismatch for batch size {batch_size}!")

    return {
        "headers_tested": headers_count,
        "candidates_per_batch": batch_size,
        "total_candidates": total_candidates,
        "reusable_schedule_operations": reusable_sched_ops,
        "factorization_setup_operations": total_setup_overhead,
        "candidate_specific_schedule_operations": candidate_specific_schedule_work,
        "gross_operations_eliminated": total_gross_eliminated,
        "setup_overhead": total_setup_overhead,
        "net_operations_eliminated": total_net_eliminated,
        "canonical_schedule_work": canonical_schedule_work,
        "factorized_schedule_work": factorized_schedule_work,
        "full_sha256d_baseline_work": canonical_baseline_full_work,
        "full_sha256d_factorized_work": factorized_engine_full_work,
        "Factorized_Engine_CCF": ccf_factorized_engine,
        "Total_Experimental_CCF": ccf_total_experimental,
        "measured_alpha": alpha_measured,
        "schedule_reconstruction_mismatches": reconstruction_mismatches,
        "state_mismatches": state_mismatches,
        "digest_mismatches": digest_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exact": True,
        "header_scaling_records": header_scaling_records,
    }


def analyze_factorization_scaling() -> dict[str, Any]:
    """Run Stage 55 Part 2 scaling analysis across 6 headers and 5 batch sizes."""
    header_fixtures = []
    for idx, hex_str in enumerate(SIX_REAL_HEADERS_HEX):
        full_hdr = bytes.fromhex(hex_str)
        hdr76 = full_hdr[:76]
        bits = int.from_bytes(hdr76[72:76], "little", signed=False)
        target = bits_to_target(bits)
        orig_nonce = int.from_bytes(full_hdr[76:80], "little", signed=False)
        if idx == 0:
            name = "genesis"
        elif idx == 1:
            name = "block1"
        else:
            name = f"block{[2, 3, 4, 170][idx - 2]}"
        header_fixtures.append({
            "name": name,
            "header76_hex": hdr76.hex(),
            "compact_bits": bits,
            "target_int": target,
            "original_nonce": orig_nonce,
        })

    batch_results = [evaluate_batch_size(bs, header_fixtures) for bs in BATCH_SIZES]

    total_candidates_evaluated = sum(r["total_candidates"] for r in batch_results)
    total_net_eliminated = sum(r["net_operations_eliminated"] for r in batch_results)
    min_alpha = min(r["measured_alpha"] for r in batch_results)
    max_engine_ccf = max(r["Factorized_Engine_CCF"] for r in batch_results)

    aggregate = {
        "headers_tested": len(header_fixtures),
        "batch_sizes_tested": BATCH_SIZES,
        "total_candidate_evaluations": total_candidates_evaluated,
        "cumulative_net_operations_eliminated": total_net_eliminated,
        "scaling_alpha_by_batch_size": {
            str(r["candidates_per_batch"]): r["measured_alpha"] for r in batch_results
        },
        "engine_ccf_by_batch_size": {
            str(r["candidates_per_batch"]): r["Factorized_Engine_CCF"] for r in batch_results
        },
        "asymptotic_alpha": min_alpha,
        "max_engine_ccf": max_engine_ccf,
        "total_reconstruction_mismatches": sum(r["schedule_reconstruction_mismatches"] for r in batch_results),
        "total_state_mismatches": sum(r["state_mismatches"] for r in batch_results),
        "total_digest_mismatches": sum(r["digest_mismatches"] for r in batch_results),
        "total_predicate_mismatches": sum(
            r.get("FP", 0) + r.get("FN", 0) for r in batch_results
        ),
        "total_FP": sum(r["FP"] for r in batch_results),
        "total_FN": sum(r["FN"] for r in batch_results),
        "exact": all(r["exact"] for r in batch_results),
    }

    return {
        "stage": "STAGE 55 PART 2 — MESSAGE-SCHEDULE FACTORIZATION SCALING",
        "batch_results": batch_results,
        "aggregate": aggregate,
        "interpretation": (
            f"Evaluated W[16]/W[17] factorization scaling across {len(header_fixtures)} real Bitcoin headers "
            f"and {len(BATCH_SIZES)} batch sizes ({BATCH_SIZES[0]} to {BATCH_SIZES[-1]}). "
            f"Total candidate evaluations: {total_candidates_evaluated:,}. "
            f"Alpha scales from {batch_results[0]['measured_alpha']:.6f} at N={BATCH_SIZES[0]} "
            f"down to {min_alpha:.6f} at N={BATCH_SIZES[-1]}. "
            f"Factorized Engine CCF scales up to {max_engine_ccf:.6f} at N={BATCH_SIZES[-1]}. "
            f"Cumulative net ops eliminated: {total_net_eliminated:,}. "
            "Zero schedule reconstruction, state, digest, or predicate mismatches across all batch sizes."
        ),
    }


def run_stage55_part2() -> dict[str, Any]:
    return analyze_factorization_scaling()
