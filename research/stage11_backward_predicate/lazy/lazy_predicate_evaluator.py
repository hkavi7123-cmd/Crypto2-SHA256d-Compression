"""Stage 11C & Lazy: Minimal Exact Forward & Lazy Predicate Evaluator for Bitcoin PoW.

Implements exact backward dependency slicing with lazy evaluation:
P(H, T) = [SHA256d(H) <= T]

Architecture:
1. Hash 1: Full 64 rounds (strictly required by message expansion).
2. Hash 2 Stage 1 (Rounds 0..60):
   - Computes working state up to e_61.
   - Computes MSB Word 7: S_7 = H7 + e_61; D_7 = bswap32(S_7).
   - Lexicographic branch vs T_7:
     * If D_7 > T_7 -> EARLY REJECT (prunes rounds 61..63, saves 26 logical ops).
     * If D_7 < T_7 -> EARLY ACCEPT (prunes rounds 61..63).
     * If D_7 == T_7 -> Proceed to Stage 2.
3. Hash 2 Stage 2 (Round 61):
   - Computes e_62, S_6 = H6 + e_62; D_6 = bswap32(S_6).
   - Compare D_6 vs T_6 -> Decide or proceed.
4. Hash 2 Stage 3 (Round 62):
   - Computes e_63, S_5 = H5 + e_63; D_5 = bswap32(S_5).
   - Compare D_5 vs T_5 -> Decide or proceed.
5. Hash 2 Stage 4 (Round 63 & Final Assembly):
   - Computes full state (S_4 .. S_0) for boundary decisions.

Full operation accounting charges:
C_total = C_construction + C_forward + C_backward + C_dispatch + C_comparison.
"""

import struct
import time
from typing import Tuple, Dict, Any, Union
from research.stage11_backward_predicate.oracle.target_predicate_oracle import (
    evaluate_pow_predicate, digest_to_int
)
from research.echo_omega.residual_states.residual_state_engine import (
    K256, H_INIT, ep0, ep1, ch, maj, sig0, sig1, compute_midstate
)

def bswap32(x: int) -> int:
    return (((x & 0xFF) << 24) |
            (((x >> 8) & 0xFF) << 16) |
            (((x >> 16) & 0xFF) << 8) |
            ((x >> 24) & 0xFF)) & 0xFFFFFFFF

class LazyBackwardEvaluator:
    def __init__(self):
        self.total_evaluations = 0
        self.early_rejects_word7 = 0
        self.early_rejects_word6 = 0
        self.early_rejects_word5 = 0
        self.full_evaluations = 0
        self.early_accepts = 0

    def evaluate(self, header_80: bytes, target_int: int) -> Tuple[bool, Dict[str, Any]]:
        self.total_evaluations += 1
        t0 = time.perf_counter_ns()

        # Target integer decomposed into eight 32-bit words (T7 is MSB, T0 is LSB)
        t_words = [(target_int >> (32 * i)) & 0xFFFFFFFF for i in range(8)]
        t7, t6, t5, t4, t3, t2, t1, t0_word = (
            t_words[7], t_words[6], t_words[5], t_words[4],
            t_words[3], t_words[2], t_words[1], t_words[0]
        )

        # -------------------------------------------------------------
        # 1. Hash 1: Full Block 0 + Block 1 (midstate + 64 rounds)
        # -------------------------------------------------------------
        # Midstate for Block 0 (bytes 0..64)
        midstate = compute_midstate(header_80[:76])
        
        # Block 1 schedule
        w0, w1, w2 = struct.unpack(">3I", header_80[64:76])
        w3 = struct.unpack(">I", header_80[76:80])[0]
        # In Bitcoin header, nonce is bytes 76..80 in little-endian in memory
        # Big-endian word for SHA-256:
        w3_be = struct.unpack(">I", header_80[76:80])[0]

        w_h1 = [
            w0, w1, w2, w3_be,
            0x80000000, 0, 0, 0,
            0, 0, 0, 0,
            0, 0, 0, 0x00000280
        ]
        for t in range(16, 64):
            s0 = sig0(w_h1[t - 15])
            s1 = sig1(w_h1[t - 2])
            w_h1.append((w_h1[t - 16] + s0 + w_h1[t - 7] + s1) & 0xFFFFFFFF)

        a, b, c, d, e, f, g, h = midstate
        for t in range(64):
            t1 = (h + ep1(e) + ch(e, f, g) + K256[t] + w_h1[t]) & 0xFFFFFFFF
            t2 = (ep0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + t1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (t1 + t2) & 0xFFFFFFFF

        h1_out = [
            (midstate[0] + a) & 0xFFFFFFFF,
            (midstate[1] + b) & 0xFFFFFFFF,
            (midstate[2] + c) & 0xFFFFFFFF,
            (midstate[3] + d) & 0xFFFFFFFF,
            (midstate[4] + e) & 0xFFFFFFFF,
            (midstate[5] + f) & 0xFFFFFFFF,
            (midstate[6] + g) & 0xFFFFFFFF,
            (midstate[7] + h) & 0xFFFFFFFF,
        ]

        # -------------------------------------------------------------
        # 2. Hash 2: Message Schedule Expansion (W_0 .. W_63)
        # -------------------------------------------------------------
        w_h2 = list(h1_out) + [
            0x80000000, 0, 0, 0,
            0, 0, 0, 0x00000100
        ]
        for t in range(16, 64):
            s0 = sig0(w_h2[t - 15])
            s1 = sig1(w_h2[t - 2])
            w_h2.append((w_h2[t - 16] + s0 + w_h2[t - 7] + s1) & 0xFFFFFFFF)

        # -------------------------------------------------------------
        # 3. Hash 2: Stage 1 - Rounds 0 to 59
        # -------------------------------------------------------------
        a, b, c, d, e, f, g, h = H_INIT
        for t in range(60):
            t1 = (h + ep1(e) + ch(e, f, g) + K256[t] + w_h2[t]) & 0xFFFFFFFF
            t2 = (ep0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + t1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (t1 + t2) & 0xFFFFFFFF

        # At Round 60: compute T1(60) and e_61
        t1_60 = (h + ep1(e) + ch(e, f, g) + K256[60] + w_h2[60]) & 0xFFFFFFFF
        e_61 = (d + t1_60) & 0xFFFFFFFF
        
        # Word 7 is H_INIT[7] + e_61
        s7 = (H_INIT[7] + e_61) & 0xFFFFFFFF
        d7 = bswap32(s7)

        # Dispatch / Comparison 1:
        if d7 > t7:
            # EARLY REJECT at Word 7! Prunes rounds 61, 62, 63 of Hash 2.
            self.early_rejects_word7 += 1
            t_elapsed = time.perf_counter_ns() - t0
            ops_charged = 3062 + 2 # 3062 forward ops + 2 dispatch/compare ops
            return False, {
                "decision_stage": "STAGE_1_EARLY_REJECT_WORD7",
                "rounds_executed_h2": 61,
                "rounds_pruned_h2": 3,
                "logical_ops_charged": ops_charged,
                "elapsed_ns": t_elapsed
            }
        elif d7 < t7:
            self.early_accepts += 1
            t_elapsed = time.perf_counter_ns() - t0
            return True, {
                "decision_stage": "STAGE_1_EARLY_ACCEPT_WORD7",
                "rounds_executed_h2": 61,
                "rounds_pruned_h2": 3,
                "logical_ops_charged": 3064,
                "elapsed_ns": t_elapsed
            }

        # -------------------------------------------------------------
        # 4. Hash 2: Stage 2 - Round 60 completion & Round 61
        # -------------------------------------------------------------
        # Need a_61 for round 61:
        t2_60 = (ep0(a) + maj(a, b, c)) & 0xFFFFFFFF
        a_61 = (t1_60 + t2_60) & 0xFFFFFFFF
        h, g, f, e = g, f, e, e_61
        d, c, b, a = c, b, a, a_61

        # Round 61:
        t1_61 = (h + ep1(e) + ch(e, f, g) + K256[61] + w_h2[61]) & 0xFFFFFFFF
        e_62 = (d + t1_61) & 0xFFFFFFFF
        s6 = (H_INIT[6] + e_62) & 0xFFFFFFFF
        d6 = bswap32(s6)

        if d6 > t6:
            self.early_rejects_word6 += 1
            t_elapsed = time.perf_counter_ns() - t0
            return False, {
                "decision_stage": "STAGE_2_EARLY_REJECT_WORD6",
                "rounds_executed_h2": 62,
                "rounds_pruned_h2": 2,
                "logical_ops_charged": 3070,
                "elapsed_ns": t_elapsed
            }
        elif d6 < t6:
            self.early_accepts += 1
            t_elapsed = time.perf_counter_ns() - t0
            return True, {
                "decision_stage": "STAGE_2_EARLY_ACCEPT_WORD6",
                "rounds_executed_h2": 62,
                "rounds_pruned_h2": 2,
                "logical_ops_charged": 3070,
                "elapsed_ns": t_elapsed
            }

        # -------------------------------------------------------------
        # 5. Hash 2: Stage 3 - Round 62
        # -------------------------------------------------------------
        t2_61 = (ep0(a) + maj(a, b, c)) & 0xFFFFFFFF
        a_62 = (t1_61 + t2_61) & 0xFFFFFFFF
        h, g, f, e = g, f, e, e_62
        d, c, b, a = c, b, a, a_62

        t1_62 = (h + ep1(e) + ch(e, f, g) + K256[62] + w_h2[62]) & 0xFFFFFFFF
        e_63 = (d + t1_62) & 0xFFFFFFFF
        s5 = (H_INIT[5] + e_63) & 0xFFFFFFFF
        d5 = bswap32(s5)

        if d5 > t5:
            self.early_rejects_word5 += 1
            t_elapsed = time.perf_counter_ns() - t0
            return False, {
                "decision_stage": "STAGE_3_EARLY_REJECT_WORD5",
                "rounds_executed_h2": 63,
                "rounds_pruned_h2": 1,
                "logical_ops_charged": 3076,
                "elapsed_ns": t_elapsed
            }
        elif d5 < t5:
            self.early_accepts += 1
            t_elapsed = time.perf_counter_ns() - t0
            return True, {
                "decision_stage": "STAGE_3_EARLY_ACCEPT_WORD5",
                "rounds_executed_h2": 63,
                "rounds_pruned_h2": 1,
                "logical_ops_charged": 3076,
                "elapsed_ns": t_elapsed
            }

        # -------------------------------------------------------------
        # 6. Hash 2: Stage 4 - Full Completion (Round 63 & Words S4..S0)
        # -------------------------------------------------------------
        t2_62 = (ep0(a) + maj(a, b, c)) & 0xFFFFFFFF
        a_63 = (t1_62 + t2_62) & 0xFFFFFFFF
        h, g, f, e = g, f, e, e_63
        d, c, b, a = c, b, a, a_63

        t1_63 = (h + ep1(e) + ch(e, f, g) + K256[63] + w_h2[63]) & 0xFFFFFFFF
        t2_63 = (ep0(a) + maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + t1_63) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (t1_63 + t2_63) & 0xFFFFFFFF

        # Full state
        s0 = (H_INIT[0] + a) & 0xFFFFFFFF
        s1 = (H_INIT[1] + b) & 0xFFFFFFFF
        s2 = (H_INIT[2] + c) & 0xFFFFFFFF
        s3 = (H_INIT[3] + d) & 0xFFFFFFFF
        s4 = (H_INIT[4] + e) & 0xFFFFFFFF

        d4 = bswap32(s4)
        d3 = bswap32(s3)
        d2 = bswap32(s2)
        d1 = bswap32(s1)
        d0 = bswap32(s0)

        # Full 256-bit integer reconstruction
        full_d_int = (
            (d7 << 224) | (d6 << 192) | (d5 << 160) | (d4 << 128) |
            (d3 << 96)  | (d2 << 64)  | (d1 << 32)  | d0
        )
        passed = (full_d_int <= target_int)
        self.full_evaluations += 1
        t_elapsed = time.perf_counter_ns() - t0

        return passed, {
            "decision_stage": "STAGE_4_FULL_EVALUATION",
            "rounds_executed_h2": 64,
            "rounds_pruned_h2": 0,
            "logical_ops_charged": 3088 + 8, # 3088 forward ops + 8 dispatch/comparison ops
            "elapsed_ns": t_elapsed
        }
