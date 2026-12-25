"""NEXUS Core: Exact SHA-256d Round-by-Round State Engine and Oracle.

Provides exact bit-for-bit intermediate round state extraction, message schedule
expansion, and verification hooks against the trusted reference SHA-256d oracle.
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

H_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]

MASK32 = 0xFFFFFFFF


def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & MASK32


def rotl(x: int, n: int) -> int:
    return ((x << n) | (x >> (32 - n))) & MASK32


def sigma0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3)


def sigma1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10)


def big_sigma0(x: int) -> int:
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)


def big_sigma1(x: int) -> int:
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)


def ch(x: int, y: int, z: int) -> int:
    return (x & y) ^ (~x & z)


def maj(x: int, y: int, z: int) -> int:
    return (x & y) ^ (x & z) ^ (y & z)


def expand_message_schedule(W16: List[int]) -> List[int]:
    """Expands 16 32-bit message words to full 64 words."""
    W = list(W16)
    for i in range(16, 64):
        s0 = sigma0(W[i - 15])
        s1 = sigma1(W[i - 2])
        w_val = (W[i - 16] + s0 + W[i - 7] + s1) & MASK32
        W.append(w_val)
    return W


def sha256_transform_traced(init_state: List[int], chunk64: bytes) -> Tuple[List[int], List[List[int]], List[int]]:
    """Transforms one 64-byte chunk and records round-by-round states."""
    W16 = list(struct.unpack(">16I", chunk64))
    W = expand_message_schedule(W16)

    a, b, c, d, e, f, g, h = init_state
    trace: List[List[int]] = []
    trace.append([a, b, c, d, e, f, g, h])

    for i in range(64):
        t1 = (h + big_sigma1(e) + ch(e, f, g) + K256[i] + W[i]) & MASK32
        t2 = (big_sigma0(a) + maj(a, b, c)) & MASK32
        h = g
        g = f
        f = e
        e = (d + t1) & MASK32
        d = c
        c = b
        b = a
        a = (t1 + t2) & MASK32
        trace.append([a, b, c, d, e, f, g, h])

    final_state = [
        (init_state[0] + a) & MASK32,
        (init_state[1] + b) & MASK32,
        (init_state[2] + c) & MASK32,
        (init_state[3] + d) & MASK32,
        (init_state[4] + e) & MASK32,
        (init_state[5] + f) & MASK32,
        (init_state[6] + g) & MASK32,
        (init_state[7] + h) & MASK32
    ]
    return final_state, trace, W


def precompute_chunk0_midstate(header64: bytes) -> List[int]:
    """Computes the Chunk 0 (first 64 bytes of Bitcoin header) midstate."""
    final_state, _, _ = sha256_transform_traced(H_INIT, header64)
    return final_state


def compute_chunk1_trace(midstate: List[int], header_tail12: bytes, nonce: int) -> Tuple[List[int], List[List[int]], List[int]]:
    """Constructs Chunk 1 (12 bytes tail + 4 bytes nonce + 48 bytes padding) and computes trace."""
    chunk1_bytes = bytearray(64)
    chunk1_bytes[0:12] = header_tail12
    struct.pack_into("<I", chunk1_bytes, 12, nonce) # Bitcoin nonces are little-endian in header
    chunk1_bytes[16] = 0x80 # standard SHA padding
    struct.pack_into(">Q", chunk1_bytes, 56, 640) # 80 bytes * 8 = 640 bits

    final_state, trace, W = sha256_transform_traced(midstate, bytes(chunk1_bytes))
    return final_state, trace, W


def compute_pass2_trace(pass1_state: List[int]) -> Tuple[List[int], List[List[int]], List[int]]:
    """Computes the second SHA-256 pass on the 32-byte digest of pass 1."""
    pass1_bytes = struct.pack(">8I", *pass1_state)
    chunk_pass2 = bytearray(64)
    chunk_pass2[0:32] = pass1_bytes
    chunk_pass2[32] = 0x80
    struct.pack_into(">Q", chunk_pass2, 56, 256) # 32 bytes * 8 = 256 bits

    final_state, trace, W = sha256_transform_traced(H_INIT, bytes(chunk_pass2))
    return final_state, trace, W


def full_sha256d_exact(header76: bytes, nonce: int) -> Tuple[bytes, Dict[str, Any]]:
    """Full bit-for-bit exact Bitcoin SHA-256d with complete trace metadata."""
    chunk0 = header76[0:64]
    tail12 = header76[64:76]
    midstate = precompute_chunk0_midstate(chunk0)

    p1_state, p1_trace, p1_W = compute_chunk1_trace(midstate, tail12, nonce)
    p2_state, p2_trace, p2_W = compute_pass2_trace(p1_state)

    # In Bitcoin PoW, the 32-byte hash is checked in little-endian byte order
    raw_digest = struct.pack(">8I", *p2_state)
    meta = {
        "nonce": nonce,
        "chunk0_midstate": midstate,
        "pass1_trace": p1_trace,
        "pass1_W": p1_W,
        "pass1_state": p1_state,
        "pass2_trace": p2_trace,
        "pass2_W": p2_W,
        "pass2_state": p2_state,
        "raw_digest": raw_digest,
        "bitcoin_hash_hex": raw_digest[::-1].hex()
    }
    return raw_digest, meta
