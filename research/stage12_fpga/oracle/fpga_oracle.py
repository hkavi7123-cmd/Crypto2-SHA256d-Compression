"""Stage 12 FPGA Hardware Reference Oracle.

Provides:
1. Exact Bitcoin SHA-256d computation matching NIST FIPS 180-4 and Bitcoin Core.
2. Step-by-step intermediate decompositions:
   - Block 0 (64 bytes) -> midstate H^(1)
   - Block 1 (64 bytes) with nonce at W_3 -> Hash 1
   - Hash 2 block (64 bytes) with Hash 1 as W_0..W_7 -> final 256-bit digest
3. Cycle-by-cycle round state vectors (a, b, c, d, e, f, g, h) and message words (W_0..W_63)
   for exact hardware RTL verification.
4. PoW target verification predicate.
"""

import hashlib
import struct
from typing import Tuple, List, Optional

# NIST FIPS 180-4 Initial Hash Values (H_0 .. H_7)
SHA256_H_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]

# NIST FIPS 180-4 Round Constants (K_0 .. K_63)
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

MASK32 = 0xFFFFFFFF

def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & MASK32

def shr(x: int, n: int) -> int:
    return (x >> n) & MASK32

def sig0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ shr(x, 3)

def sig1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ shr(x, 10)

def sigma0(x: int) -> int:
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)

def sigma1(x: int) -> int:
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)

def ch(x: int, y: int, z: int) -> int:
    return (x & y) ^ (~x & z)

def maj(x: int, y: int, z: int) -> int:
    return (x & y) ^ (x & z) ^ (y & z)

def sha256_message_schedule(w16: List[int]) -> List[int]:
    """Generates full 64-word message schedule from first 16 words."""
    w = list(w16)
    for i in range(16, 64):
        s0 = sig0(w[i - 15])
        s1 = sig1(w[i - 2])
        w_val = (w[i - 16] + s0 + w[i - 7] + s1) & MASK32
        w.append(w_val)
    return w

def sha256_compress_block(h_in: List[int], w16: List[int]) -> Tuple[List[int], List[Tuple[int, ...]]]:
    """Compresses a single 512-bit block. Returns (h_out, round_history)."""
    w = sha256_message_schedule(w16)
    a, b, c, d, e, f, g, h = h_in
    history = [(a, b, c, d, e, f, g, h)]
    
    for t in range(64):
        t1 = (h + sigma1(e) + ch(e, f, g) + SHA256_K[t] + w[t]) & MASK32
        t2 = (sigma0(a) + maj(a, b, c)) & MASK32
        h = g
        g = f
        f = e
        e = (d + t1) & MASK32
        d = c
        c = b
        b = a
        a = (t1 + t2) & MASK32
        history.append((a, b, c, d, e, f, g, h))

    h_out = [
        (h_in[0] + a) & MASK32,
        (h_in[1] + b) & MASK32,
        (h_in[2] + c) & MASK32,
        (h_in[3] + d) & MASK32,
        (h_in[4] + e) & MASK32,
        (h_in[5] + f) & MASK32,
        (h_in[6] + g) & MASK32,
        (h_in[7] + h) & MASK32,
    ]
    return h_out, history

def bytes_to_words_be(b: bytes) -> List[int]:
    """Unpacks big-endian 32-bit words from byte stream."""
    assert len(b) % 4 == 0
    return list(struct.unpack(f">{len(b)//4}I", b))

def words_be_to_bytes(words: List[int]) -> bytes:
    """Packs 32-bit words into big-endian byte stream."""
    return struct.pack(f">{len(words)}I", *words)

def sha256d_oracle(data: bytes) -> bytes:
    """Canonical SHA-256d using Python hashlib (trusted oracle)."""
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()

def nbits_to_target(nbits: int) -> int:
    """Converts Bitcoin compact nBits format to full 256-bit integer target."""
    exponent = nbits >> 24
    mantissa = nbits & 0xFFFFFF
    if exponent <= 3:
        target = mantissa >> (8 * (3 - exponent))
    else:
        target = mantissa << (8 * (exponent - 3))
    return target

def digest_to_int(digest: bytes) -> int:
    """Converts 32-byte digest to integer matching Bitcoin little-endian interpretation."""
    return int.from_bytes(digest, "little")

def compute_bitcoin_midstate(header_80: bytes) -> List[int]:
    """Computes the 256-bit midstate for the first 64-byte block of an 80-byte Bitcoin header."""
    assert len(header_80) >= 64
    block0 = header_80[:64]
    w16 = bytes_to_words_be(block0)
    midstate, _ = sha256_compress_block(SHA256_H_INIT, w16)
    return midstate

def decompose_bitcoin_sha256d(header_80: bytes) -> dict:
    """Complete cycle-level decomposition of Bitcoin SHA-256d for hardware RTL matching.
    
    Returns a dictionary with all intermediate words, midstate, Hash 1, Hash 2,
    and final digest.
    """
    assert len(header_80) == 80
    
    # Block 0: bytes 0..63
    block0 = header_80[:64]
    w_block0 = bytes_to_words_be(block0)
    midstate, hist0 = sha256_compress_block(SHA256_H_INIT, w_block0)
    
    # Block 1: bytes 64..79 (16 bytes) + padding (48 bytes) = 64 bytes
    # Length of Bitcoin header = 80 bytes = 640 bits = 0x280 bits
    # Padding: 0x80 byte followed by zeros, followed by 64-bit big-endian length (640 = 0x0000000000000280)
    tail = header_80[64:80]
    tail_words = bytes_to_words_be(tail) # 4 words: W_0, W_1, W_2, W_3 (nonce is in W_3)
    w_block1 = tail_words + [0x80000000] + [0]*10 + [0x00000280]
    hash1_state, hist1 = sha256_compress_block(midstate, w_block1)
    hash1_bytes = words_be_to_bytes(hash1_state)
    
    # Hash 2 Block: 32 bytes of Hash 1 output + padding (32 bytes) = 64 bytes
    # Length of Hash 1 = 32 bytes = 256 bits = 0x100 bits
    # Padding: 0x80 byte followed by zeros, followed by 64-bit big-endian length (256 = 0x0000000000000100)
    w_hash2 = hash1_state + [0x80000000] + [0]*6 + [0x00000100]
    hash2_state, hist2 = sha256_compress_block(SHA256_H_INIT, w_hash2)
    hash2_bytes = words_be_to_bytes(hash2_state)
    
    # Compare with hashlib trusted oracle
    trusted_digest = sha256d_oracle(header_80)
    assert hash2_bytes == trusted_digest, f"Internal decomposition mismatch! {hash2_bytes.hex()} != {trusted_digest.hex()}"
    
    return {
        "header": header_80,
        "block0_words": w_block0,
        "midstate": midstate,
        "block1_words": w_block1,
        "hash1_words": hash1_state,
        "hash1_bytes": hash1_bytes,
        "hash2_words": w_hash2,
        "final_state": hash2_state,
        "final_digest": hash2_bytes,
        "final_int": digest_to_int(hash2_bytes)
    }
