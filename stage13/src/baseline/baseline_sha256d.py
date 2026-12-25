"""Stage 13: Baseline SHA-256d Specification and Exact Accounting.

Preserves the validated Stage 10 baseline of 3,472 operations/candidate.
Provides exact, itemized operation models and reference execution.
"""

from typing import List, Tuple, Dict, Any, Optional
import struct
import hashlib

# Canonical constants from Stage 10
C_BASELINE_NAIVE = 5144
C_BASELINE_MIDSTATE = 3856
C_STAGE8_BEST = 3540
C_STAGE10_VALIDATED = 3472
TARGET_GAIN = 1000000000  # 10^9x

K_CONSTANTS = [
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

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d"
    "1dac2b7c"
)
GENESIS_HEADER_76 = bytes.fromhex(GENESIS_HEX)[:76]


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


def nonce_to_w3(nonce: int) -> int:
    """Converts a 32-bit integer nonce in little-endian wire format to SHA-256 big-endian word W3."""
    return ((nonce & 0xFF) << 24) | (((nonce >> 8) & 0xFF) << 16) | \
           (((nonce >> 16) & 0xFF) << 8) | ((nonce >> 24) & 0xFF)


def sha256d_reference(header: bytes) -> bytes:
    """Ground truth double SHA-256."""
    return hashlib.sha256(hashlib.sha256(header).digest()).digest()


def pow_predicate_reference(header: bytes, target_int: int) -> bool:
    """Ground truth Bitcoin PoW predicate: SHA256d(header) <= target (little-endian)."""
    digest = sha256d_reference(header)
    digest_int = int.from_bytes(digest, 'little')
    return digest_int <= target_int


def compute_midstate(header_64: bytes) -> List[int]:
    """Computes the 8 32-bit state words after Block 0 (first 64 bytes)."""
    h = list(H_INIT)
    W = list(struct.unpack('>16I', header_64)) + [0] * 48
    for t in range(16, 64):
        W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

    a, b, c, d, e, f, g, hh = h
    for t in range(64):
        T1 = (hh + Sigma1(e) + ch(e, f, g) + K_CONSTANTS[t] + W[t]) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

    return [
        (h[0] + a) & 0xFFFFFFFF, (h[1] + b) & 0xFFFFFFFF,
        (h[2] + c) & 0xFFFFFFFF, (h[3] + d) & 0xFFFFFFFF,
        (h[4] + e) & 0xFFFFFFFF, (h[5] + f) & 0xFFFFFFFF,
        (h[6] + g) & 0xFFFFFFFF, (h[7] + hh) & 0xFFFFFFFF,
    ]


class BaselineCostAccountant:
    """Tracks exact operation accounting matching Stage 10 specifications."""

    @staticmethod
    def get_baseline_ops(num_candidates: int) -> int:
        """Returns the canonical independent baseline cost for N candidates."""
        return C_STAGE10_VALIDATED * num_candidates

    @staticmethod
    def compute_speedup(optimized_ops: float, num_candidates: int) -> float:
        """Computes fundamental speedup ratio G = (3472 * N) / optimized_ops."""
        baseline = C_STAGE10_VALIDATED * num_candidates
        return baseline / max(1e-9, optimized_ops)

    @staticmethod
    def compute_amortized_ops(total_ops: float, num_candidates: int) -> float:
        """Computes amortized ops per candidate A = total_ops / N."""
        return total_ops / max(1, num_candidates)
