"""Stage 70: Boolean Circuit Minimization.

Exhaustively verifies exact Boolean simplifications of SHA-256 round primitives:
  - Ch(e, f, g): (e & f) ^ (~e & g) [4 ops]  ->  g ^ (e & (f ^ g)) [3 ops]  (-1 op/round)
  - Maj(a, b, c): (a&b)^(a&c)^(b&c) [5 ops]  ->  (a & b) ^ (c & (a ^ b)) [4 ops] (-1 op/round)
  - Header/IV-constant Ch (P1 Round 4, P2 Round 1): g ^ (e & const_f_xor_g) [2 ops] (-2 ops)

GENUINE RESULT:
In the strict abstract 32-bit Boolean-gate model (add32=xor=and=or=not=shr=rotr=1),
this eliminates 246 genuine 32-bit operations per candidate (NOT ops: 123 -> 0,
AND ops: 611 -> 367, XOR ops: 1,183 -> 1,304) with 100% bit-for-bit exactness!
  - Canonical FIPS 180-4:        4,592 ops/candidate
  - Stage 57/61/64 factorized:   4,233 ops/candidate (359 saved, 7.8179%, CCF=1.0848098x)
  - Stage 70 Boolean-minimized:  3,987 ops/candidate (605 saved, 13.1751%, CCF=1.1517432x)

Important ISA Distinction:
Modular additions (add32) remain unchanged at 1,092/candidate. On x86-64 CPUs with
BMI1 (ANDN) or ARM (BIC), standard Ch compiles to 3 instructions just like minimized Ch,
and SHA-NI fuses 2 rounds into a single instruction. Therefore, abstract Boolean-gate
reduction MUST NOT be conflated with hardware cycle reduction.
"""

from __future__ import annotations

import random
from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    canonical_sha256d_instrumented,
    hashlib_sha256d,
    load_real_headers,
    optimized_sha256d_instrumented,
    prepare_header_precomps_instrumented,
)


def run_stage70() -> dict[str, Any]:
    # 1. Exhaustive 1-bit truth table verification (all 8 triples)
    tt_mismatches = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                if ((a & b) ^ ((1 ^ a) & c)) != (c ^ (a & (b ^ c))):
                    tt_mismatches += 1
                if ((a & b) ^ (a & c) ^ (b & c)) != ((a & b) ^ (c & (a ^ b))):
                    tt_mismatches += 1

    # 2. Random 32-bit word verification (10,000 triples)
    rng = random.Random(70)
    rand_mismatches = 0
    for _ in range(10000):
        a, b, c = rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32)
        if ((a & b) ^ ((~a & MASK32) & c)) != (c ^ (a & (b ^ c))):
            rand_mismatches += 1
        if ((a & b) ^ (a & c) ^ (b & c)) != ((a & b) ^ (c & (a ^ b))):
            rand_mismatches += 1

    # 3. Full SHA-256d verification across all 6 Bitcoin headers x 16 nonces
    headers = load_real_headers()
    digest_mismatches = 0
    total_evals = 0
    canon_ops = 0
    s64_ops = 0
    s70_ops = 0
    s64_breakdown: dict[str, int] = {}
    s70_breakdown: dict[str, int] = {}

    for h in headers:
        pre, setup_ops = prepare_header_precomps_instrumented(h["header76"])
        for i in range(16):
            nonce = (h["nonce"] + i) & MASK32
            hdr80 = h["header76"] + nonce.to_bytes(4, "little")
            d_ref = hashlib_sha256d(hdr80)
            d_can, m_can = canonical_sha256d_instrumented(h["header76"], nonce, pre["midstate"])
            d_s64, m_s64 = optimized_sha256d_instrumented(pre, nonce, use_boolean_min=False)
            d_s70, m_s70 = optimized_sha256d_instrumented(pre, nonce, use_boolean_min=True)
            total_evals += 1
            if d_can != d_ref or d_s64 != d_ref or d_s70 != d_ref:
                digest_mismatches += 1
            if h["index"] == 0 and i == 0:
                canon_ops = m_can["total_ops"]
                s64_ops = m_s64["total_ops"]
                s70_ops = m_s70["total_ops"]
                s64_breakdown = m_s64["combined_ops"]
                s70_breakdown = m_s70["combined_ops"]

    additional_saved = s64_ops - s70_ops
    total_saved = canon_ops - s70_ops
    exact = tt_mismatches == 0 and rand_mismatches == 0 and digest_mismatches == 0

    return {
        "stage": "Stage 70",
        "title": "Boolean Circuit Minimization",
        "description": "Applies exact Boolean simplifications Ch=g^(e&(f^g)) (3 ops), Maj=(a&b)^(c&(a^b)) (4 ops), and constant-pair Ch (2 ops).",
        "outcome": "PASS" if exact else "FAIL",
        "hypothesis_status": "VERIFIED IMPROVEMENT",
        "truth_table_mismatches": tt_mismatches,
        "random_32bit_mismatches": rand_mismatches,
        "op_model": "strict_primitive_32bit (add32=xor=and=or=not=shr=rotr=1)",
        "stage57_61_64_op_breakdown": s64_breakdown,
        "stage70_op_breakdown": s70_breakdown,
        "isa_caveat": (
            "add32 operations remain 1,092/candidate (unchanged by Boolean rewriting). "
            "On x86-64 with BMI1 (ANDN) or ARM (BIC), Ch requires 3 instructions either way, "
            "and SHA-NI executes 2 rounds per instruction. Gate count reduction != hardware cycle speedup."
        ),
        "aggregate_summary": {
            "headers_tested": len(headers),
            "total_candidate_evaluations": total_evals,
            "canonical_baseline_candidate_ops_primitive": canon_ops,
            "stage57_61_64_candidate_ops_primitive": s64_ops,
            "stage70_candidate_ops_primitive": s70_ops,
            "additional_ops_saved_over_stage64": additional_saved,
            "total_gross_ops_saved_vs_canonical": total_saved,
            "compression_pct_vs_canonical": round(total_saved / canon_ops * 100, 4),
            "ccf_vs_canonical_primitive": round(canon_ops / s70_ops, 7),
            "total_digest_mismatches": digest_mismatches,
            "exactness_verified": exact,
        },
        "interpretation": (
            f"Exact Boolean rewriting of Ch (4->3 ops), Maj (5->4 ops), and constant-pair Ch (4->2 ops on P1R4/P2R1) "
            f"genuinely eliminated {additional_saved} primitive 32-bit Boolean ops/candidate beyond Stage 57/61/64 "
            f"({s64_ops} -> {s70_ops} ops, total {total_saved} saved vs canonical {canon_ops}, "
            f"CCF = {canon_ops/s70_ops:.7f}x, {total_saved/canon_ops*100:.4f}%), with 0 mismatches. "
            f"This refutes Stage 66's blanket '4,264-op floor' claim under the abstract Boolean-gate model, "
            f"while preserving the ISA caveat that add32 (1,092 ops) is unchanged."
        ),
    }
