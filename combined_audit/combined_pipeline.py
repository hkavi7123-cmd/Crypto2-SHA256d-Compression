"""Combined Audit: Executable Integrated Reduction Pipeline (Stage 10 + 13 + 14).

Integrates:
1. Block 0 midstate precomputation (Stage 10).
2. Block 1 prefix precomputation for rounds 0..2 (Stage 10 & 13).
3. Round 3 constant folding & Round 4 operator specialization (Stage 10 & 13).
4. Block 1 schedule zero-padding pruning and constant folding (Stage 10 & 13).
5. Hash 2 schedule zero-padding pruning and zero-bypass (Stage 10).
6. Hash 2 Round-60 MSW Early Abort (Stage 14 provable invariant, advancing Round 61).
7. Zero False Positives / Zero False Negatives guaranteed.
"""

from typing import List, Tuple, Dict, Any, Optional
import struct
import hashlib

# Canonical SHA-256 Constants
K256 = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc,
    0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
    0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3,
    0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5,
    0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]

H_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]


def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def shr(x: int, n: int) -> int:
    return (x >> n) & 0xFFFFFFFF


def ch(x: int, y: int, z: int) -> int:
    return (x & y) ^ (~x & z) & 0xFFFFFFFF


def maj(x: int, y: int, z: int) -> int:
    return (x & y) ^ (x & z) ^ (y & z) & 0xFFFFFFFF


def Sigma0(x: int) -> int:
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)


def Sigma1(x: int) -> int:
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)


def sigma0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ shr(x, 3)


def sigma1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ shr(x, 10)


def compute_block0_midstate(header_64: bytes) -> List[int]:
    """Computes SHA-256 state after compressing first 64 bytes of Bitcoin header."""
    assert len(header_64) == 64
    W = list(struct.unpack('>16I', header_64)) + [0] * 48
    for t in range(16, 64):
        W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

    a, b, c, d, e, f, g, h = H_INIT
    for t in range(64):
        T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t] + W[t]) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

    return [
        (H_INIT[0] + a) & 0xFFFFFFFF, (H_INIT[1] + b) & 0xFFFFFFFF,
        (H_INIT[2] + c) & 0xFFFFFFFF, (H_INIT[3] + d) & 0xFFFFFFFF,
        (H_INIT[4] + e) & 0xFFFFFFFF, (H_INIT[5] + f) & 0xFFFFFFFF,
        (H_INIT[6] + g) & 0xFFFFFFFF, (H_INIT[7] + h) & 0xFFFFFFFF,
    ]


class CombinedReductionPipeline:
    """Master integrated pipeline implementing Stage 10 + Stage 13 + Stage 14 optimizations."""

    def __init__(self, header_76: bytes, target_int: int):
        assert len(header_76) == 76, "Header prefix must be 76 bytes"
        self.header_76 = header_76
        self.target_int = target_int
        # Target MSW in Bitcoin's little-endian interpretation
        self.target_msw = (target_int >> 224) & 0xFFFFFFFF

        # 1. Precompute Block 0 midstate (Stage 10)
        self.midstate = compute_block0_midstate(header_76[:64])

        # 2. Extract header tail words W0, W1, W2
        self.W0, self.W1, self.W2 = struct.unpack('>3I', header_76[64:76])

        # 3. Precompute Block 1 prefix: rounds 0..2 (Stage 10 & Stage 13)
        a, b, c, d, e, f, g, h = self.midstate

        # Round 0
        T1 = (h + Sigma1(e) + ch(e, f, g) + K256[0] + self.W0) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Round 1
        T1 = (h + Sigma1(e) + ch(e, f, g) + K256[1] + self.W1) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Round 2
        T1 = (h + Sigma1(e) + ch(e, f, g) + K256[2] + self.W2) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        self.state_r3 = (a, b, c, d, e, f, g, h)

        # 4. Round 3 folding constants
        self.C_round3 = (h + Sigma1(e) + ch(e, f, g) + K256[3]) & 0xFFFFFFFF
        self.C_T2_round3 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        self.d3 = d

        # 5. Round 4 specialization masks
        self.b4 = a
        self.c4 = b
        self.d4 = c
        self.f4 = e
        self.g4 = f
        self.h4 = g
        self.C_round4 = (g + K256[4] + 0x80000000) & 0xFFFFFFFF
        self.M1_round4 = (a ^ b)
        self.M0_round4 = (a & b)
        self.Ch1_round4 = (e ^ f)
        self.Ch0_round4 = f

        # 6. Schedule precomputed constants (Stage 10 & 13)
        self.W16_const = (sigma0(self.W1) + self.W0) & 0xFFFFFFFF
        self.W17_const = (sigma1(0x00000280) + sigma0(self.W2) + self.W1) & 0xFFFFFFFF
        self.C_w18 = (sigma1(self.W16_const) + self.W2) & 0xFFFFFFFF
        self.C_w19 = (sigma1(self.W17_const) + sigma0(0x80000000)) & 0xFFFFFFFF

    def evaluate_candidate(self, nonce: int) -> Tuple[bool, bool, Optional[bytes]]:
        """Evaluates single candidate nonce through the integrated pipeline.
        
        Returns:
            (survived_early_abort, is_valid_pow, digest_bytes_if_computed)
        """
        # Bitcoin header nonce is serialized as little-endian bytes, which SHA unpacks as big-endian word W3
        nonce_bytes = nonce.to_bytes(4, 'little')
        W3 = int.from_bytes(nonce_bytes, 'big')

        # 1. Specialized Block 1 Schedule (Stage 10 & Stage 13)
        W = [0] * 64
        W[0] = self.W0
        W[1] = self.W1
        W[2] = self.W2
        W[3] = W3
        W[4] = 0x80000000
        # W5..W14 are 0
        W[15] = 0x00000280
        W[16] = self.W16_const
        W[17] = self.W17_const
        W[18] = (self.C_w18 + sigma0(W3)) & 0xFFFFFFFF
        W[19] = (self.C_w19 + W3) & 0xFFFFFFFF

        for t in range(20, 64):
            W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

        # 2. Specialized Block 1 Compression
        # Round 3 (folded: 3 additions)
        T1_3 = (self.C_round3 + W3) & 0xFFFFFFFF
        e4 = (self.d3 + T1_3) & 0xFFFFFFFF
        a4 = (T1_3 + self.C_T2_round3) & 0xFFFFFFFF

        # Round 4 (specialized operator masks)
        ch4 = (self.Ch0_round4 ^ (e4 & self.Ch1_round4)) & 0xFFFFFFFF
        T1_4 = (Sigma1(e4) + ch4 + self.C_round4) & 0xFFFFFFFF
        maj4 = (self.M0_round4 ^ (a4 & self.M1_round4)) & 0xFFFFFFFF
        T2_4 = (Sigma0(a4) + maj4) & 0xFFFFFFFF
        e5 = (self.d4 + T1_4) & 0xFFFFFFFF
        a5 = (T1_4 + T2_4) & 0xFFFFFFFF
        b5, c5, d5 = a4, self.b4, self.c4
        f5, g5, h5 = e4, self.f4, self.g4

        # Rounds 5..14 (zero-word bypass: W_t = 0)
        a, b, c, d = a5, b5, c5, d5
        e, f, g, h = e5, f5, g5, h5
        for t in range(5, 15):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Rounds 15..63
        for t in range(15, 64):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t] + W[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Block 1 feedforward
        hash1_words = [
            (self.midstate[0] + a) & 0xFFFFFFFF,
            (self.midstate[1] + b) & 0xFFFFFFFF,
            (self.midstate[2] + c) & 0xFFFFFFFF,
            (self.midstate[3] + d) & 0xFFFFFFFF,
            (self.midstate[4] + e) & 0xFFFFFFFF,
            (self.midstate[5] + f) & 0xFFFFFFFF,
            (self.midstate[6] + g) & 0xFFFFFFFF,
            (self.midstate[7] + h) & 0xFFFFFFFF,
        ]

        # 3. Hash 2 Specialized Schedule (Stage 10)
        W2 = [0] * 64
        for i in range(8):
            W2[i] = hash1_words[i]
        W2[8] = 0x80000000
        # W2[9..14] = 0
        W2[15] = 0x00000100

        for t in range(16, 64):
            W2[t] = (sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16]) & 0xFFFFFFFF

        # 4. Hash 2 Compression with Stage 14 Round-60 Early Abort
        a, b, c, d, e, f, g, h = H_INIT

        # Rounds 0..8
        for t in range(9):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t] + W2[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Rounds 9..14 (zero-word bypass: W2[t] = 0)
        for t in range(9, 15):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Rounds 15..60 (46 rounds)
        for t in range(15, 61):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t] + W2[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Round 60 has just finished! Working variable 'e' is e_60.
        # STAGE 14 EXACT THEOREM:
        # Final output word 7: d2[7] = (H_INIT[7] + e_60) mod 2^32.
        # In Bitcoin little-endian format, MSW(H) = ByteSwap32(d2[7]).
        d2_7 = (H_INIT[7] + e) & 0xFFFFFFFF
        b_d2_7 = struct.pack('>I', d2_7)
        cand_msw = struct.unpack('<I', b_d2_7)[0]

        # STAGE 14 PROVABLE EARLY ABORT CHECK
        if cand_msw > self.target_msw:
            # Candidate is MATHEMATICALLY GUARANTEED not to satisfy PoW!
            # Abort rounds 61, 62, 63 and final comparison.
            return False, False, None

        # Candidate survived early abort: finish rounds 61, 62, 63
        for t in range(61, 64):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t] + W2[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        final_words = [
            (H_INIT[0] + a) & 0xFFFFFFFF, (H_INIT[1] + b) & 0xFFFFFFFF,
            (H_INIT[2] + c) & 0xFFFFFFFF, (H_INIT[3] + d) & 0xFFFFFFFF,
            (H_INIT[4] + e) & 0xFFFFFFFF, (H_INIT[5] + f) & 0xFFFFFFFF,
            (H_INIT[6] + g) & 0xFFFFFFFF, (H_INIT[7] + h) & 0xFFFFFFFF,
        ]
        digest = struct.pack('>8I', *final_words)
        digest_int = int.from_bytes(digest, 'little')
        is_valid = (digest_int <= self.target_int)

        return True, is_valid, digest

    def scan_range(self, start_nonce: int, count: int) -> Tuple[List[int], int, int]:
        """Scans candidate range [start_nonce, start_nonce + count).
        Returns:
            (valid_nonces, total_survived_early_abort, total_candidates)
        """
        valid_nonces = []
        survived_count = 0
        for i in range(count):
            n = (start_nonce + i) & 0xFFFFFFFF
            survived, is_valid, _ = self.evaluate_candidate(n)
            if survived:
                survived_count += 1
                if is_valid:
                    valid_nonces.append(n)
        return valid_nonces, survived_count, count
