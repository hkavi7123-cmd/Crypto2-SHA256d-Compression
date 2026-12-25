"""Route F: Second Hash Specialization.

Exploits fixed 32-byte input geometry of Hash 2 in Bitcoin double-SHA256:
1. Fixed padding words: W[8]=0x80000000, W[9..14]=0x00000000, W[15]=0x00000100.
2. Algebraic simplification of message schedule W[16..30] eliminating additions and sigmas.
3. Zero-word bypass in compression rounds 9..14.
4. Constant folding for K[8]+W[8] and K[15]+W[15].
5. Integration with Round-61 early exit.
"""

from typing import List, Tuple, Dict, Any, Optional
import struct
from verify_theory import sha256_compress, expand_message, H_INIT, K

# Precomputed constants for specialized message expansion
CONST_SIGMA1_W15 = ((0x100 >> 17) | (0x100 << 15)) ^ ((0x100 >> 19) | (0x100 << 13)) ^ (0x100 >> 10) & 0xFFFFFFFF
CONST_SIGMA0_W8  = ((0x80000000 >> 7) | (0x80000000 << 25)) ^ ((0x80000000 >> 18) | (0x80000000 << 14)) ^ (0x80000000 >> 3) & 0xFFFFFFFF
CONST_SIGMA0_W15 = ((0x100 >> 7) | (0x100 << 25)) ^ ((0x100 >> 18) | (0x100 << 14)) ^ (0x100 >> 3) & 0xFFFFFFFF
KW_8  = (K[8] + 0x80000000) & 0xFFFFFFFF
KW_15 = (K[15] + 0x00000100) & 0xFFFFFFFF

class SpecializedSecondHash:
    """Specialized evaluation of the 32-byte second SHA-256 compression."""

    @staticmethod
    def expand_message_specialized(h1_words: List[int]) -> List[int]:
        """Specialized message expansion exploiting zero words and constants."""
        W = [0] * 64
        # W[0..7] are directly Hash 1 output
        W[0:8] = h1_words
        W[8]  = 0x80000000
        W[9]  = 0
        W[10] = 0
        W[11] = 0
        W[12] = 0
        W[13] = 0
        W[14] = 0
        W[15] = 0x00000100

        def s0(x):
            return (((x >> 7) | (x << 25)) ^ ((x >> 18) | (x << 14)) ^ (x >> 3)) & 0xFFFFFFFF
        def s1(x):
            return (((x >> 17) | (x << 15)) ^ ((x >> 19) | (x << 13)) ^ (x >> 10)) & 0xFFFFFFFF

        # W[16]: W[14]=0 => s1(0)=0; W[9]=0 => W[16] = W[0] + s0(W[1])
        W[16] = (W[0] + s0(W[1])) & 0xFFFFFFFF
        
        # W[17]: W[15]=0x100 => const; W[10]=0 => W[17] = W[1] + s0(W[2]) + CONST_SIGMA1_W15
        W[17] = (W[1] + s0(W[2]) + CONST_SIGMA1_W15) & 0xFFFFFFFF
        
        # W[18]: W[11]=0 => W[18] = W[2] + s0(W[3]) + s1(W[16])
        W[18] = (W[2] + s0(W[3]) + s1(W[16])) & 0xFFFFFFFF
        
        # W[19]: W[12]=0 => W[19] = W[3] + s0(W[4]) + s1(W[17])
        W[19] = (W[3] + s0(W[4]) + s1(W[17])) & 0xFFFFFFFF
        
        # W[20]: W[13]=0 => W[20] = W[4] + s0(W[5]) + s1(W[18])
        W[20] = (W[4] + s0(W[5]) + s1(W[18])) & 0xFFFFFFFF
        
        # W[21]: W[14]=0 => W[21] = W[5] + s0(W[6]) + s1(W[19])
        W[21] = (W[5] + s0(W[6]) + s1(W[19])) & 0xFFFFFFFF
        
        # W[22]: W[15]=0x100 => W[22] = W[6] + s0(W[7]) + 0x100 + s1(W[20])
        W[22] = (W[6] + s0(W[7]) + 0x100 + s1(W[20])) & 0xFFFFFFFF
        
        # W[23]: W[8]=0x80000000 => W[23] = W[7] + CONST_SIGMA0_W8 + W[16] + s1(W[21])
        W[23] = (W[7] + CONST_SIGMA0_W8 + W[16] + s1(W[21])) & 0xFFFFFFFF
        
        # W[24..29]: W[9..14]=0 => s0(0)=0; saves one sigma per word
        W[24] = (0x80000000 + W[17] + s1(W[22])) & 0xFFFFFFFF
        W[25] = (W[18] + s1(W[23])) & 0xFFFFFFFF
        W[26] = (W[19] + s1(W[24])) & 0xFFFFFFFF
        W[27] = (W[20] + s1(W[25])) & 0xFFFFFFFF
        W[28] = (W[21] + s1(W[26])) & 0xFFFFFFFF
        W[29] = (W[22] + s1(W[27])) & 0xFFFFFFFF
        
        # W[30]: W[15]=0x100 => CONST_SIGMA0_W15
        W[30] = (CONST_SIGMA0_W15 + W[23] + s1(W[28])) & 0xFFFFFFFF
        
        # Remaining words 31..63 use standard recurrence
        for t in range(31, 64):
            W[t] = (W[t-16] + s0(W[t-15]) + W[t-7] + s1(W[t-2])) & 0xFFFFFFFF
            
        return W

    @staticmethod
    def compress_specialized(h1_words: List[int], target_msw: int = 0) -> Tuple[bool, Optional[List[int]], int]:
        """Compresses second block with specialized constants and early exit.
        
        Returns:
            (certified_rejection, full_state_if_needed, ops_executed)
        """
        W = SpecializedSecondHash.expand_message_specialized(h1_words)
        
        a, b, c, d, e, f, g, h = list(H_INIT)
        ops = 0
        
        # Rounds 0..7 (full W[t])
        for t in range(8):
            s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
            ch = (e & f) ^ (~e & g)
            t1 = (h + s1 + ch + K[t] + W[t]) & 0xFFFFFFFF
            s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
            maj = (a & b) ^ (a & c) ^ (b & c)
            t2 = (s0 + maj) & 0xFFFFFFFF
            h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
            ops += 20

        # Round 8: folded KW_8
        s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
        ch = (e & f) ^ (~e & g)
        t1 = (h + s1 + ch + KW_8) & 0xFFFFFFFF
        s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
        maj = (a & b) ^ (a & c) ^ (b & c)
        t2 = (s0 + maj) & 0xFFFFFFFF
        h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
        ops += 19 # 1 add saved

        # Rounds 9..14: W[t] == 0, skip adding W[t]
        for t in range(9, 15):
            s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
            ch = (e & f) ^ (~e & g)
            t1 = (h + s1 + ch + K[t]) & 0xFFFFFFFF # No W[t] add
            s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
            maj = (a & b) ^ (a & c) ^ (b & c)
            t2 = (s0 + maj) & 0xFFFFFFFF
            h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
            ops += 19 # 1 add saved per round

        # Round 15: folded KW_15
        s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
        ch = (e & f) ^ (~e & g)
        t1 = (h + s1 + ch + KW_15) & 0xFFFFFFFF
        s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
        maj = (a & b) ^ (a & c) ^ (b & c)
        t2 = (s0 + maj) & 0xFFFFFFFF
        h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
        ops += 19 # 1 add saved

        # Rounds 16..60
        for t in range(16, 61):
            s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
            ch = (e & f) ^ (~e & g)
            t1 = (h + s1 + ch + K[t] + W[t]) & 0xFFFFFFFF
            s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
            maj = (a & b) ^ (a & c) ^ (b & c)
            t2 = (s0 + maj) & 0xFFFFFFFF
            h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
            ops += 20

        # Round 61 Early Exit Check
        # e contains e_61
        if target_msw == 0 and e != 0xA41F32E7:
            # Rejection certified!
            return (True, None, ops)

        # Otherwise complete rounds 61..63
        for t in range(61, 64):
            s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
            ch = (e & f) ^ (~e & g)
            t1 = (h + s1 + ch + K[t] + W[t]) & 0xFFFFFFFF
            s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
            maj = (a & b) ^ (a & c) ^ (b & c)
            t2 = (s0 + maj) & 0xFFFFFFFF
            h, g, f, e, d, c, b, a = g, f, e, (d + t1) & 0xFFFFFFFF, c, b, a, (t1 + t2) & 0xFFFFFFFF
            ops += 20

        final_st = [
            (H_INIT[0] + a) & 0xFFFFFFFF,
            (H_INIT[1] + b) & 0xFFFFFFFF,
            (H_INIT[2] + c) & 0xFFFFFFFF,
            (H_INIT[3] + d) & 0xFFFFFFFF,
            (H_INIT[4] + e) & 0xFFFFFFFF,
            (H_INIT[5] + f) & 0xFFFFFFFF,
            (H_INIT[6] + g) & 0xFFFFFFFF,
            (H_INIT[7] + h) & 0xFFFFFFFF,
        ]
        ops += 8
        return (False, final_st, ops)
