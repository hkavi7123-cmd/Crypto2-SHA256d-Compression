"""
Physical Compute Compressor: State Reuse Machinery
Extracts, precomputes, and caches invariant state structures across candidate nonces.
Shared prefix (Block 0 midstate, rounds 0..2) and shared suffix (padding/length).
"""

import struct
from typing import List, Tuple, Dict, Any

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

H256_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]

def rotr32(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def Ch(x: int, y: int, z: int) -> int:
    return ((x & y) ^ (~x & z)) & 0xFFFFFFFF

def Maj(x: int, y: int, z: int) -> int:
    return ((x & y) ^ (x & z) ^ (y & z)) & 0xFFFFFFFF

def Sigma0(x: int) -> int:
    return (rotr32(x, 2) ^ rotr32(x, 13) ^ rotr32(x, 22)) & 0xFFFFFFFF

def Sigma1(x: int) -> int:
    return (rotr32(x, 6) ^ rotr32(x, 11) ^ rotr32(x, 25)) & 0xFFFFFFFF

def sigma0(x: int) -> int:
    return (rotr32(x, 7) ^ rotr32(x, 18) ^ (x >> 3)) & 0xFFFFFFFF

def sigma1(x: int) -> int:
    return (rotr32(x, 17) ^ rotr32(x, 19) ^ (x >> 10)) & 0xFFFFFFFF

class SharedStateGraph:
    """Precomputes and holds invariant state shared across all candidates in a batch."""

    def __init__(self, header76: bytes):
        assert len(header76) == 76, "Header prefix must be exactly 76 bytes"
        self.header76 = header76
        self.midstate = [0] * 8
        self.state_after_r2 = [0] * 8
        self.W16 = 0
        self.W17 = 0
        self.C18 = 0
        self.C19 = 0
        self.construction_ops = 0
        self._build_graph()

    def _build_graph(self):
        # 1. Block 0 midstate (64 bytes)
        blk0 = self.header76[0:64]
        W = list(struct.unpack('>16I', blk0)) + [0]*48
        for t in range(16, 64):
            W[t] = (sigma1(W[t-2]) + W[t-7] + sigma0(W[t-15]) + W[t-16]) & 0xFFFFFFFF

        a, b, c, d, e, f, g, h = H256_INIT
        for t in range(64):
            T1 = (h + Sigma1(e) + Ch(e, f, g) + K256[t] + W[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + Maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        self.midstate = [
            (H256_INIT[0] + a) & 0xFFFFFFFF, (H256_INIT[1] + b) & 0xFFFFFFFF,
            (H256_INIT[2] + c) & 0xFFFFFFFF, (H256_INIT[3] + d) & 0xFFFFFFFF,
            (H256_INIT[4] + e) & 0xFFFFFFFF, (H256_INIT[5] + f) & 0xFFFFFFFF,
            (H256_INIT[6] + g) & 0xFFFFFFFF, (H256_INIT[7] + h) & 0xFFFFFFFF
        ]
        self.construction_ops += 1760 # Block 0 operations

        # 2. Block 1 rounds 0, 1, 2
        W0 = int.from_bytes(self.header76[64:68], 'big')
        W1 = int.from_bytes(self.header76[68:72], 'big')
        W2 = int.from_bytes(self.header76[72:76], 'big')

        a, b, c, d, e, f, g, h = self.midstate
        # Round 0
        T1 = (h + Sigma1(e) + Ch(e, f, g) + K256[0] + W0) & 0xFFFFFFFF
        T2 = (Sigma0(a) + Maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF; d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
        # Round 1
        T1 = (h + Sigma1(e) + Ch(e, f, g) + K256[1] + W1) & 0xFFFFFFFF
        T2 = (Sigma0(a) + Maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF; d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
        # Round 2
        T1 = (h + Sigma1(e) + Ch(e, f, g) + K256[2] + W2) & 0xFFFFFFFF
        T2 = (Sigma0(a) + Maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF; d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        self.state_after_r2 = [a, b, c, d, e, f, g, h]
        self.construction_ops += 60 # 3 rounds * 20 ops

        # 3. Schedule invariant terms
        self.W16 = (sigma0(W1) + W0) & 0xFFFFFFFF
        self.W17 = (sigma1(0x00000280) + sigma0(W2) + W1) & 0xFFFFFFFF
        self.C18 = (sigma1(self.W16) + W2) & 0xFFFFFFFF
        self.C19 = (sigma1(self.W17) + sigma0(0x80000000)) & 0xFFFFFFFF
        self.construction_ops += 24
