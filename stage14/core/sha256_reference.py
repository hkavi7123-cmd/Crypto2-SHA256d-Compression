"""Stage 14 Core: Bit-Exact Reference Implementation of SHA-256.

Provides step-by-step state tracking and exact mathematical operations for cryptanalysis.
"""

from typing import List, Tuple, Dict, Any, Optional
import struct

# Standard SHA-256 constants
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

SHA256_IV = [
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


def pad_sha256_message(msg: bytes) -> bytes:
    """Standard Merkle-Damgard padding for SHA-256."""
    bit_len = len(msg) * 8
    msg_padded = msg + b'\x80'
    while (len(msg_padded) % 64) != 56:
        msg_padded += b'\x00'
    msg_padded += struct.pack('>Q', bit_len)
    return msg_padded


def sha256_block_compression(
    block_64: bytes,
    iv: List[int],
    record_trace: bool = False
) -> Tuple[List[int], Optional[List[Dict[str, Any]]]]:
    """Executes compression of a single 64-byte block from an 8-word IV."""
    assert len(block_64) == 64
    W = list(struct.unpack('>16I', block_64)) + [0] * 48

    for t in range(16, 64):
        W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

    a, b, c, d, e, f, g, h = iv
    trace = [] if record_trace else None

    for t in range(64):
        T1 = (h + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W[t]) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        if record_trace:
            trace.append({
                "round": t,
                "a": a, "b": b, "c": c, "d": d,
                "e": e, "f": f, "g": g, "h": h,
                "W_t": W[t], "T1": T1, "T2": T2
            })

    out_state = [
        (iv[0] + a) & 0xFFFFFFFF, (iv[1] + b) & 0xFFFFFFFF,
        (iv[2] + c) & 0xFFFFFFFF, (iv[3] + d) & 0xFFFFFFFF,
        (iv[4] + e) & 0xFFFFFFFF, (iv[5] + f) & 0xFFFFFFFF,
        (iv[6] + g) & 0xFFFFFFFF, (iv[7] + h) & 0xFFFFFFFF,
    ]
    return out_state, trace
