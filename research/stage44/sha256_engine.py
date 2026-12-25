"""STAGE 44 — SHA-256 Exact Engine (Self-Contained).

Provides a fully self-contained, bit-for-bit exact SHA-256 implementation
with round-by-round state tracing. Used as the ground-truth oracle for
all Stage 44 differential transition experiments.

This module is ISOLATED from all prior stage code to avoid import
dependency issues while preserving identical mathematical behavior.
"""

import struct
import hashlib
from typing import List, Tuple

MASK32 = 0xFFFFFFFF

IV = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
]

K = [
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
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]


def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & MASK32


def shr(x: int, n: int) -> int:
    return (x >> n) & MASK32


def Ch(x: int, y: int, z: int) -> int:
    return ((x & y) ^ (~x & z)) & MASK32


def Maj(x: int, y: int, z: int) -> int:
    return ((x & y) ^ (x & z) ^ (y & z)) & MASK32


def Sigma0(x: int) -> int:
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)


def Sigma1(x: int) -> int:
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)


def sigma0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ shr(x, 3)


def sigma1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ shr(x, 10)


def popcount32(x: int) -> int:
    """Count set bits in a 32-bit word."""
    return bin(x & MASK32).count("1")


def add32(a: int, b: int, carry_masks: List[int] = None) -> int:
    """Add two words modulo 2^32 and optionally capture the carry-out mask."""
    total = a + b
    result = total & MASK32
    if carry_masks is not None:
        carry_masks.append(((a ^ b ^ result) >> 1) & MASK32)
    return result


def sha256_compress_with_trace(
    initial_state: List[int], message_words: List[int],
    meter: dict = None, category: str = "transition",
    carry_trace: list = None,
) -> Tuple[List[int], List[List[int]], List[int]]:
    """Run SHA-256 compression with full round-by-round state trace.

    Returns:
        (final_state, trace, W)
        - final_state: 8 words after feed-forward
        - trace: list of 65 state snapshots (trace[0] = initial, trace[r] = after round r-1)
        - W: expanded 64-word message schedule
    """
    W = list(message_words[:16])
    schedule_carries = [] if carry_trace is not None else None
    for i in range(16, 64):
        scheduled = sigma1(W[i - 2])
        scheduled = add32(scheduled, W[i - 7], schedule_carries)
        scheduled = add32(scheduled, sigma0(W[i - 15]), schedule_carries)
        scheduled = add32(scheduled, W[i - 16], schedule_carries)
        W.append(scheduled)
        if meter is not None:
            meter[category] = meter.get(category, 0) + 14
    if carry_trace is not None:
        carry_trace.append({"schedule": schedule_carries, "rounds": []})

    state = list(initial_state)
    trace = [list(state)]

    for r in range(64):
        a, b, c, d, e, f, g, h = state
        round_carries = [] if carry_trace is not None else None
        t1 = add32(h, Sigma1(e), round_carries)
        t1 = add32(t1, Ch(e, f, g), round_carries)
        t1 = add32(t1, K[r], round_carries)
        t1 = add32(t1, W[r], round_carries)
        t2 = add32(Sigma0(a), Maj(a, b, c), round_carries)
        next_a = add32(t1, t2, round_carries)
        next_e = add32(d, t1, round_carries)
        state = [
            next_a, a, b, c,
            next_e, e, f, g,
        ]
        if meter is not None:
            meter[category] = meter.get(category, 0) + 26
        if carry_trace is not None:
            carry_trace[-1]["rounds"].append(round_carries)
        trace.append(list(state))

    # Feed-forward
    feedforward_carries = [] if carry_trace is not None else None
    final = [add32(initial_state[j], state[j], feedforward_carries) for j in range(8)]
    if meter is not None:
        meter[category] = meter.get(category, 0) + 8
    if carry_trace is not None:
        carry_trace[-1]["feedforward"] = feedforward_carries
    return final, trace, W


def prepare_midstate(header76: bytes, meter: dict = None) -> List[int]:
    """Compute the nonce-independent first-block state for a 76-byte header prefix."""
    if len(header76) != 76:
        raise ValueError("header prefix must be exactly 76 bytes")
    words = list(struct.unpack(">16I", header76[:64]))
    midstate, _, _ = sha256_compress_with_trace(IV, words, meter, "shared_computation")
    return midstate


def sha256d_candidate_trace(
    header76: bytes, nonce: int, midstate: List[int], meter: dict = None
) -> dict:
    """Trace the nonce-dependent SHA-256d path from a supplied shared midstate."""
    header80 = build_header(header76, nonce)
    carry_trace = [] if meter is not None else None
    chunk2 = bytearray(64)
    chunk2[:16] = header80[64:80]
    chunk2[16] = 0x80
    struct.pack_into(">Q", chunk2, 56, 640)
    words2 = list(struct.unpack(">16I", bytes(chunk2)))
    pass1_final, trace1, schedule1 = sha256_compress_with_trace(
        midstate, words2, meter, "transition_processing", carry_trace
    )
    pass1_digest = b"".join(struct.pack(">I", word) for word in pass1_final)

    second = bytearray(64)
    second[:32] = pass1_digest
    second[32] = 0x80
    struct.pack_into(">Q", second, 56, 256)
    words3 = list(struct.unpack(">16I", bytes(second)))
    pass2_final, trace2, schedule2 = sha256_compress_with_trace(
        IV, words3, meter, "transition_processing", carry_trace
    )
    digest = b"".join(struct.pack(">I", word) for word in pass2_final)
    return {
        "digest": digest,
        "pass1_digest": pass1_digest,
        "trace_chunk2": trace1,
        "schedule_chunk2": schedule1,
        "trace_pass2": trace2,
        "schedule_pass2": schedule2,
        "carry_trace": carry_trace,
    }


def sha256d_with_traces(
    header80: bytes,
) -> Tuple[bytes, List[List[int]], List[List[int]], List[List[int]], List[List[int]]]:
    """Compute SHA-256d(header80) with full round traces for both passes.

    Returns:
        (digest, pass1_chunk1_trace, pass1_chunk2_trace, pass2_trace, pass2_final_trace)
    """
    assert len(header80) == 80

    # Pass 1, Chunk 1 (bytes 0..63)
    words1 = list(struct.unpack(">16I", header80[:64]))
    mid1, trace1_c1, W1_c1 = sha256_compress_with_trace(IV, words1)

    # Pass 1, Chunk 2 (bytes 64..79 + padding)
    # Build 64-byte padded block for chunk 2 of the 80-byte message
    chunk2_data = bytearray(64)
    chunk2_data[0:16] = header80[64:80]
    chunk2_data[16] = 0x80  # padding bit
    # Length in bits = 80 * 8 = 640 = 0x0280
    struct.pack_into(">Q", chunk2_data, 56, 640)
    words2 = list(struct.unpack(">16I", bytes(chunk2_data)))
    pass1_hash, trace1_c2, W1_c2 = sha256_compress_with_trace(mid1, words2)

    # Pass 1 result as bytes
    pass1_bytes = b"".join(struct.pack(">I", w) for w in pass1_hash)

    # Pass 2: SHA-256 of the 32-byte pass1 hash
    p2_data = bytearray(64)
    p2_data[0:32] = pass1_bytes
    p2_data[32] = 0x80
    struct.pack_into(">Q", p2_data, 56, 256)
    words_p2 = list(struct.unpack(">16I", bytes(p2_data)))
    pass2_hash, trace2, W2 = sha256_compress_with_trace(IV, words_p2)

    digest = b"".join(struct.pack(">I", w) for w in pass2_hash)
    return digest, trace1_c1, trace1_c2, trace2, []


def sha256d(header80: bytes) -> bytes:
    """Compute SHA-256d(header80) — canonical oracle."""
    return hashlib.sha256(hashlib.sha256(header80).digest()).digest()


def build_header(header76: bytes, nonce: int) -> bytes:
    """Construct an 80-byte header using the repository's nonce word convention."""
    if len(header76) != 76:
        raise ValueError("header prefix must be exactly 76 bytes")
    return header76 + struct.pack(">I", nonce & MASK32)


# ---------- Convenience: get chunk-2 trace only (nonce-dependent part) ----------

def get_chunk2_trace(header76: bytes, nonce: int) -> Tuple[List[List[int]], List[int]]:
    """Compute Pass 1, Chunk 2 round trace for a specific nonce.

    Returns (trace, W) where:
        trace[0] = state entering chunk 2 (= midstate)
        trace[r] = state after round r-1 of chunk 2
        W = 64-word expanded message schedule for chunk 2
    """
    header80 = build_header(header76, nonce)

    # Chunk 1 midstate
    words1 = list(struct.unpack(">16I", header80[:64]))
    mid1, _, _ = sha256_compress_with_trace(IV, words1)

    # Chunk 2
    chunk2_data = bytearray(64)
    chunk2_data[0:16] = header80[64:80]
    chunk2_data[16] = 0x80
    struct.pack_into(">Q", chunk2_data, 56, 640)
    words2 = list(struct.unpack(">16I", bytes(chunk2_data)))
    _, trace, W = sha256_compress_with_trace(mid1, words2)
    return trace, W
