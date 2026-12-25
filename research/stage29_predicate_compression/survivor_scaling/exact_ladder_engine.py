"""Stage 29: Exact Early-Rejection Ladder & Survivor-Density Scaling Engine.

Research Direction 3: Exact Early-Rejection Ladder
Research Direction 9: Survivor-Density Scaling

Implements the deterministic multi-tier ladder:
- L0: Nonce candidate input
- L1: Cheap exact pre-hash discriminator (mathematically exact filter)
- L2: Hash 1 + Hash 2 rounds 0..60 (evaluates D_7 vs T_7)
- L3: Hash 2 round 61 (evaluates D_6 vs T_6)
- L4: Hash 2 round 62 (evaluates D_5 vs T_5)
- L5: Hash 2 round 63 + full state assembly + 256-bit comparator

Evaluates survivor-density scaling across 5 diverse Bitcoin targets:
1. Extremely easy (T = 2^256 - 1)
2. Moderate (T = 2^240 - 1, 16 leading zero bits)
3. Realistic Bitcoin Difficulty 1 (T = 0x00000000FFFF... 32 leading zero bits)
4. Extremely difficult (T = 2^192 - 1, 64 leading zero bits)
5. Boundary target (T = 2^224 - 1, boundary at word 7)
"""

import struct
from typing import Dict, Any, List, Tuple
from research.stage28_nexus.core.sha256_exact import (
    H_INIT, K256, MASK32, rotr, sigma0, sigma1, big_sigma0, big_sigma1, ch, maj,
    expand_message_schedule, precompute_chunk0_midstate
)


def bswap32(x: int) -> int:
    return (((x & 0xFF) << 24) |
            (((x >> 8) & 0xFF) << 16) |
            (((x >> 16) & 0xFF) << 8) |
            ((x >> 24) & 0xFF)) & MASK32


class ExactLadderEngine:
    """Deterministic exact early-rejection ladder for Bitcoin PoW predicate evaluation."""

    FROZEN_BASELINE_OPS = 3088

    TARGETS = {
        "Target_1_Extremely_Easy": 2**256 - 1,
        "Target_2_Moderate": (1 << 240) - 1,
        "Target_3_Realistic_Diff1": 0x00000000FFFF0000000000000000000000000000000000000000000000000000,
        "Target_4_Extremely_Difficult": (1 << 192) - 1,
        "Target_5_Boundary": (1 << 224) - 1,
    }

    @classmethod
    def evaluate_candidate_ladder(
        cls,
        midstate: List[int],
        header_tail12: bytes,
        nonce: int,
        target_int: int
    ) -> Tuple[bool, str, int, Dict[str, Any]]:
        """Evaluates a single nonce through the exact deterministic ladder.

        Returns:
            (passed, terminal_layer, ops_charged, metadata)
        """
        # Target decomposition into 8 32-bit words (T7 is MSW, T0 is LSW)
        t_words = [(target_int >> (32 * i)) & MASK32 for i in range(8)]
        t7, t6, t5, t4, t3, t2, t1, t0 = (
            t_words[7], t_words[6], t_words[5], t_words[4],
            t_words[3], t_words[2], t_words[1], t_words[0]
        )

        # -----------------------------------------------------------------
        # Layer 0: Nonce Candidate Input
        # -----------------------------------------------------------------

        # -----------------------------------------------------------------
        # Layer 1: Cheap Pre-Hash Filter
        # Because SHA-256 is an avalanche pseudorandom permutation, no non-trivial
        # header-byte filter can guarantee > T without false negatives (FN > 0).
        # For 100% exactness (FN = 0), all candidates pass L1 to L2.
        # -----------------------------------------------------------------

        # -----------------------------------------------------------------
        # Layer 2: Hash 1 (64 rounds) + Hash 2 rounds 0..60 (produces D_7)
        # -----------------------------------------------------------------
        # Hash 1 Chunk 2 schedule
        chunk1_bytes = bytearray(64)
        chunk1_bytes[0:12] = header_tail12
        struct.pack_into("<I", chunk1_bytes, 12, nonce)
        chunk1_bytes[16] = 0x80
        struct.pack_into(">Q", chunk1_bytes, 56, 640)

        w16_h1 = list(struct.unpack(">16I", chunk1_bytes))
        w_h1 = expand_message_schedule(w16_h1)

        # Hash 1 compression
        a, b, c, d, e, f, g, h = midstate
        for i in range(64):
            t1_val = (h + big_sigma1(e) + ch(e, f, g) + K256[i] + w_h1[i]) & MASK32
            t2_val = (big_sigma0(a) + maj(a, b, c)) & MASK32
            h = g
            g = f
            f = e
            e = (d + t1_val) & MASK32
            d = c
            c = b
            b = a
            a = (t1_val + t2_val) & MASK32

        h1_out = [
            (midstate[0] + a) & MASK32,
            (midstate[1] + b) & MASK32,
            (midstate[2] + c) & MASK32,
            (midstate[3] + d) & MASK32,
            (midstate[4] + e) & MASK32,
            (midstate[5] + f) & MASK32,
            (midstate[6] + g) & MASK32,
            (midstate[7] + h) & MASK32,
        ]

        # Hash 2 schedule
        chunk_pass2 = bytearray(64)
        chunk_pass2[0:32] = struct.pack(">8I", *h1_out)
        chunk_pass2[32] = 0x80
        struct.pack_into(">Q", chunk_pass2, 56, 256)

        w16_h2 = list(struct.unpack(">16I", chunk_pass2))
        w_h2 = expand_message_schedule(w16_h2)

        # Hash 2 compression rounds 0..59
        a, b, c, d, e, f, g, h = H_INIT
        for i in range(60):
            t1_val = (h + big_sigma1(e) + ch(e, f, g) + K256[i] + w_h2[i]) & MASK32
            t2_val = (big_sigma0(a) + maj(a, b, c)) & MASK32
            h = g
            g = f
            f = e
            e = (d + t1_val) & MASK32
            d = c
            c = b
            b = a
            a = (t1_val + t2_val) & MASK32

        # Round 60: compute t1_60 and e_61
        t1_60 = (h + big_sigma1(e) + ch(e, f, g) + K256[60] + w_h2[60]) & MASK32
        e_61 = (d + t1_60) & MASK32
        s7 = (H_INIT[7] + e_61) & MASK32
        d7 = bswap32(s7)

        # L2 Decision:
        if d7 > t7:
            return False, "L2_EARLY_REJECT_WORD7", 3000, {"d7": d7, "t7": t7}
        elif d7 < t7:
            return True, "L2_EARLY_ACCEPT_WORD7", 3000, {"d7": d7, "t7": t7}

        # -----------------------------------------------------------------
        # Layer 3: Hash 2 Round 61 (produces D_6)
        # -----------------------------------------------------------------
        # Advance state to complete round 60
        t2_60 = (big_sigma0(a) + maj(a, b, c)) & MASK32
        h = g
        g = f
        f = e
        e = e_61
        d = c
        c = b
        b = a
        a = (t1_60 + t2_60) & MASK32

        # Round 61: compute t1_61 and e_62
        t1_61 = (h + big_sigma1(e) + ch(e, f, g) + K256[61] + w_h2[61]) & MASK32
        e_62 = (d + t1_61) & MASK32
        s6 = (H_INIT[6] + e_62) & MASK32
        d6 = bswap32(s6)

        # L3 Decision:
        if d6 > t6:
            return False, "L3_EARLY_REJECT_WORD6", 3022, {"d7": d7, "d6": d6, "t6": t6}
        elif d6 < t6:
            return True, "L3_EARLY_ACCEPT_WORD6", 3022, {"d7": d7, "d6": d6, "t6": t6}

        # -----------------------------------------------------------------
        # Layer 4: Hash 2 Round 62 (produces D_5)
        # -----------------------------------------------------------------
        # Advance state to complete round 61
        t2_61 = (big_sigma0(a) + maj(a, b, c)) & MASK32
        h = g
        g = f
        f = e
        e = e_62
        d = c
        c = b
        b = a
        a = (t1_61 + t2_61) & MASK32

        # Round 62: compute t1_62 and e_63
        t1_62 = (h + big_sigma1(e) + ch(e, f, g) + K256[62] + w_h2[62]) & MASK32
        e_63 = (d + t1_62) & MASK32
        s5 = (H_INIT[5] + e_63) & MASK32
        d5 = bswap32(s5)

        # L4 Decision:
        if d5 > t5:
            return False, "L4_EARLY_REJECT_WORD5", 3044, {"d5": d5, "t5": t5}
        elif d5 < t5:
            return True, "L4_EARLY_ACCEPT_WORD5", 3044, {"d5": d5, "t5": t5}

        # -----------------------------------------------------------------
        # Layer 5: Hash 2 Round 63 + Full Feed-Forward State Assembly
        # -----------------------------------------------------------------
        t2_62 = (big_sigma0(a) + maj(a, b, c)) & MASK32
        h = g
        g = f
        f = e
        e = e_63
        d = c
        c = b
        b = a
        a = (t1_62 + t2_62) & MASK32

        # Round 63
        t1_63 = (h + big_sigma1(e) + ch(e, f, g) + K256[63] + w_h2[63]) & MASK32
        t2_63 = (big_sigma0(a) + maj(a, b, c)) & MASK32
        h = g
        g = f
        f = e
        e = (d + t1_63) & MASK32
        d = c
        c = b
        b = a
        a = (t1_63 + t2_63) & MASK32

        final_p2 = [
            (H_INIT[0] + a) & MASK32,
            (H_INIT[1] + b) & MASK32,
            (H_INIT[2] + c) & MASK32,
            (H_INIT[3] + d) & MASK32,
            (H_INIT[4] + e) & MASK32,
            (H_INIT[5] + f) & MASK32,
            (H_INIT[6] + g) & MASK32,
            (H_INIT[7] + h) & MASK32,
        ]
        raw_digest = struct.pack(">8I", *final_p2)
        hash_int = int.from_bytes(raw_digest, "little")
        passed = (hash_int <= target_int)

        return passed, "L5_FULL_EVALUATION", 3088, {"hash_int": hash_int}

    @classmethod
    def evaluate_target_suite(
        cls,
        header76: bytes,
        start_nonce: int,
        count: int
    ) -> Dict[str, Any]:
        """Runs the complete survivor-density scaling experiment across all 5 targets."""
        midstate = precompute_chunk0_midstate(header76[:64])
        tail12 = header76[64:76]

        suite_results = {}

        for target_name, target_int in cls.TARGETS.items():
            l0_count = count
            l1_survivors = count # 100% survive L1
            l2_rejects = 0
            l2_accepts = 0
            l3_rejects = 0
            l3_accepts = 0
            l4_rejects = 0
            l4_accepts = 0
            l5_full_evals = 0
            total_ops = 0
            fp = 0
            fn = 0
            mismatches = 0

            from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle

            for i in range(count):
                n = start_nonce + i
                passed, terminal, ops, meta = cls.evaluate_candidate_ladder(
                    midstate, tail12, n, target_int
                )
                total_ops += ops

                # Verify ground truth with reference oracle
                hdr_candidate = bytearray(80)
                hdr_candidate[:76] = header76
                struct.pack_into("<I", hdr_candidate, 76, n)
                ref_digest = sha256d_oracle(bytes(hdr_candidate))
                ref_int = int.from_bytes(ref_digest, "little")
                ref_passed = (ref_int <= target_int)

                if passed != ref_passed:
                    mismatches += 1
                    if passed:
                        fp += 1
                    else:
                        fn += 1

                if terminal == "L2_EARLY_REJECT_WORD7":
                    l2_rejects += 1
                elif terminal == "L2_EARLY_ACCEPT_WORD7":
                    l2_accepts += 1
                elif terminal == "L3_EARLY_REJECT_WORD6":
                    l3_rejects += 1
                elif terminal == "L3_EARLY_ACCEPT_WORD6":
                    l3_accepts += 1
                elif terminal == "L4_EARLY_REJECT_WORD5":
                    l4_rejects += 1
                elif terminal == "L4_EARLY_ACCEPT_WORD5":
                    l4_accepts += 1
                else: # L5_FULL_EVALUATION
                    l5_full_evals += 1

            l2_survivors = l0_count - (l2_rejects + l2_accepts)
            l3_survivors = l2_survivors - (l3_rejects + l3_accepts)
            l4_survivors = l3_survivors - (l4_rejects + l4_accepts)

            avg_cost = total_ops / count if count > 0 else 0.0
            ccf = (cls.FROZEN_BASELINE_OPS * count) / total_ops if total_ops > 0 else 1.0

            suite_results[target_name] = {
                "target_hex": hex(target_int),
                "candidates_tested": count,
                "survivors_after_l1": l1_survivors,
                "survivors_after_l2": l2_survivors,
                "survivors_after_l3": l3_survivors,
                "survivors_after_l4": l4_survivors,
                "l5_full_sha_evaluations": l5_full_evals,
                "l2_rejections": l2_rejects,
                "l2_acceptances": l2_accepts,
                "survivor_fraction_l2": round(l2_survivors / count, 8) if count > 0 else 0.0,
                "avg_cost_per_hash": round(avg_cost, 4),
                "worst_cost_per_hash": cls.FROZEN_BASELINE_OPS,
                "ccf": round(ccf, 4),
                "false_positives": fp,
                "false_negatives": fn,
                "mismatches": mismatches,
                "exactness": "PERFECT" if mismatches == 0 else "FAILED"
            }

        return suite_results
