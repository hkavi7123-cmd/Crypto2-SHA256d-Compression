"""Stage 11: Exact Parameterized Reduced-Round SHA-256d Engine.

Provides exact, bit-for-bit implementation of reduced-round Bitcoin Proof-of-Work:
- Block 0: Fixed 64-byte block midstate H_mid.
- Block 1: Compression truncated to r rounds (1 <= r <= 64).
- Hash 2: Padding and compression truncated to r rounds (1 <= r <= 64).
- Predicate: P_(T, r)(n) = [H_r(n) <= T] where H_r(n) is the 256-bit little-endian integer.

Guaranteed identity:
At r = 64, P_(T, 64)(n) == pow_predicate_reference(header_76 + n.to_bytes(4, 'little'), T)
with zero false positives and zero false negatives.
"""

import struct
from typing import List, Tuple, Sequence

# SHA-256 Standard Initial Hash Values
SHA256_IV = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]

# SHA-256 Standard Round Constants (K[0..63])
SHA256_K = [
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


def rotr(x: int, n: int) -> int:
    """32-bit right rotation."""
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def ch(x: int, y: int, z: int) -> int:
    """SHA-256 Choose function."""
    return (x & y) ^ (~x & z) & 0xFFFFFFFF


def maj(x: int, y: int, z: int) -> int:
    """SHA-256 Majority function."""
    return (x & y) ^ (x & z) ^ (y & z) & 0xFFFFFFFF


def Sigma0(x: int) -> int:
    """SHA-256 Upper Sigma 0."""
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)


def Sigma1(x: int) -> int:
    """SHA-256 Upper Sigma 1."""
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)


def sigma0(x: int) -> int:
    """SHA-256 Lower sigma 0."""
    return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3)


def sigma1(x: int) -> int:
    """SHA-256 Lower sigma 1."""
    return rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10)


def compute_block0_midstate(header_64: bytes) -> List[int]:
    """Computes the 8 32-bit state words after Block 0 (64 bytes)."""
    assert len(header_64) >= 64, "Header must be at least 64 bytes"
    W = list(struct.unpack('>16I', header_64[:64])) + [0] * 48
    for t in range(16, 64):
        W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

    a, b, c, d, e, f, g, hh = SHA256_IV
    for t in range(64):
        T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W[t]) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

    return [
        (SHA256_IV[0] + a) & 0xFFFFFFFF, (SHA256_IV[1] + b) & 0xFFFFFFFF,
        (SHA256_IV[2] + c) & 0xFFFFFFFF, (SHA256_IV[3] + d) & 0xFFFFFFFF,
        (SHA256_IV[4] + e) & 0xFFFFFFFF, (SHA256_IV[5] + f) & 0xFFFFFFFF,
        (SHA256_IV[6] + g) & 0xFFFFFFFF, (SHA256_IV[7] + hh) & 0xFFFFFFFF,
    ]


class ReducedSHA256dEngine:
    """Exact engine for reduced-round SHA-256d evaluations."""

    def __init__(self, header_76: bytes):
        assert len(header_76) == 76, "Header prefix must be exactly 76 bytes"
        self.header_76 = header_76
        self.midstate = compute_block0_midstate(header_76[:64])
        self.w0, self.w1, self.w2 = struct.unpack('>3I', header_76[64:76])

        # Precompute Block 1 rounds 0..2 (which are strictly invariant of nonce W3)
        self.pre_round2_state, self.pre_round2_t1_w3_base = self._precompute_block1_r0_2()

    def _precompute_block1_r0_2(self) -> Tuple[List[int], int]:
        """Precomputes Block 1 state through round 2 and the invariant part of T1 in round 3."""
        a, b, c, d, e, f, g, hh = self.midstate
        w_early = [self.w0, self.w1, self.w2]

        for t in range(3):
            T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + w_early[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        state_after_r2 = [a, b, c, d, e, f, g, hh]
        # In round 3: T1 = hh + Sigma1(e) + ch(e, f, g) + K[3] + W3
        t1_w3_base = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[3]) & 0xFFFFFFFF
        return state_after_r2, t1_w3_base

    def evaluate_reduced_hash(self, nonce: int, rounds: int) -> int:
        """Evaluates reduced double-SHA256 H_r(n) returning the 256-bit little-endian integer.
        
        Args:
            nonce: 32-bit unsigned integer.
            rounds: round count r (1 <= r <= 64).
        """
        assert 1 <= rounds <= 64, f"rounds must be in [1, 64], got {rounds}"

        # 1. Nonce word in Bitcoin big-endian message order:
        # Nonce is serialized as 4 little-endian bytes, then read by SHA-256 as big-endian word.
        # Equivalent to: struct.unpack('>I', struct.pack('<I', nonce))[0]
        w3 = ((nonce & 0xFF) << 24) | (((nonce >> 8) & 0xFF) << 16) | \
             (((nonce >> 16) & 0xFF) << 8) | ((nonce >> 24) & 0xFF)

        # 2. Block 1 Message Schedule
        # W0..W2 from header, W3 from nonce, W4=0x80000000, W5..W14=0, W15=640
        W = [0] * 64
        W[0] = self.w0
        W[1] = self.w1
        W[2] = self.w2
        W[3] = w3
        W[4] = 0x80000000
        # W[5..14] = 0
        W[15] = 0x00000280

        # Only expand schedule as far as needed for Block 1 compression
        if rounds > 16:
            for t in range(16, rounds):
                W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

        # 3. Block 1 Compression
        if rounds <= 2:
            # W3 is not used at all in rounds 0..2
            a, b, c, d, e, f, g, hh = self.midstate
            w_early = [self.w0, self.w1, self.w2]
            for t in range(rounds):
                T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + w_early[t]) & 0xFFFFFFFF
                T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
                hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
                d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
        else:
            # Fast-forward past rounds 0..2 using precomputed state
            a, b, c, d, e, f, g, hh = self.pre_round2_state
            # Round 3:
            T1 = (self.pre_round2_t1_w3_base + w3) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

            for t in range(4, rounds):
                T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W[t]) & 0xFFFFFFFF
                T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
                hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
                d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Block 1 output digest words (feedforward)
        d1 = [
            (self.midstate[0] + a) & 0xFFFFFFFF,
            (self.midstate[1] + b) & 0xFFFFFFFF,
            (self.midstate[2] + c) & 0xFFFFFFFF,
            (self.midstate[3] + d) & 0xFFFFFFFF,
            (self.midstate[4] + e) & 0xFFFFFFFF,
            (self.midstate[5] + f) & 0xFFFFFFFF,
            (self.midstate[6] + g) & 0xFFFFFFFF,
            (self.midstate[7] + hh) & 0xFFFFFFFF,
        ]

        # 4. Hash 2 Message Schedule
        # 32 bytes message = d1[0..7], W'_8=0x80000000, W'_9..14=0, W'_15=256
        W2 = [0] * 64
        for i in range(8):
            W2[i] = d1[i]
        W2[8] = 0x80000000
        # W2[9..14] = 0
        W2[15] = 0x00000100

        if rounds > 16:
            for t in range(16, rounds):
                W2[t] = (sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16]) & 0xFFFFFFFF

        # 5. Hash 2 Compression from Standard IV
        a, b, c, d, e, f, g, hh = SHA256_IV
        for t in range(rounds):
            T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W2[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Hash 2 output digest words (feedforward)
        d2 = [
            (SHA256_IV[0] + a) & 0xFFFFFFFF,
            (SHA256_IV[1] + b) & 0xFFFFFFFF,
            (SHA256_IV[2] + c) & 0xFFFFFFFF,
            (SHA256_IV[3] + d) & 0xFFFFFFFF,
            (SHA256_IV[4] + e) & 0xFFFFFFFF,
            (SHA256_IV[5] + f) & 0xFFFFFFFF,
            (SHA256_IV[6] + g) & 0xFFFFFFFF,
            (SHA256_IV[7] + hh) & 0xFFFFFFFF,
        ]

        # Convert to 256-bit little-endian integer
        d2_bytes = struct.pack('>8I', *d2)
        return int.from_bytes(d2_bytes, 'little')

    def evaluate_predicate(self, nonce: int, rounds: int, target_int: int) -> int:
        """Returns 1 if H_r(n) <= target_int, else 0."""
        h_val = self.evaluate_reduced_hash(nonce, rounds)
        return 1 if h_val <= target_int else 0

    def evaluate_batch_predicates(self, nonces: Sequence[int], rounds: int, target_int: int) -> List[int]:
        """Evaluates predicate for an iterable of nonces."""
        return [self.evaluate_predicate(n, rounds, target_int) for n in nonces]
