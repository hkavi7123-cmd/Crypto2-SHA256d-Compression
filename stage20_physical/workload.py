"""
Stage 20: Controlled General Computational Workloads (A through J)
Defines exact mathematical specifications and test vectors for all 10 workloads.
"""

from typing import List, Tuple, Dict, Any
import struct

MASK32 = 0xFFFFFFFF

def rotr32(x: int, n: int) -> int:
    return ((x >> n) | ((x << (32 - n)) & MASK32)) & MASK32

def rotl32(x: int, n: int) -> int:
    return (((x << n) & MASK32) | (x >> (32 - n))) & MASK32

# Workload A: Integer Arithmetic (Cubic Polynomial)
# y = (3x^3 + 5x^2 - 7x + 11) mod 2^32
def compute_workload_a_scalar(x: int) -> int:
    x &= MASK32
    term3 = (3 * ((x * ((x * x) & MASK32)) & MASK32)) & MASK32
    term2 = (5 * ((x * x) & MASK32)) & MASK32
    term1 = (7 * x) & MASK32
    y = (term3 + term2 - term1 + 11) & MASK32
    return y

# Workload B: Boolean Logic (Mixed logic gate network)
# y = ((x ^ 0x55555555) & 0xAAAAAAAA) | (~(x & 0x0F0F0F0F) ^ 0x33333333) mod 2^32
def compute_workload_b_scalar(x: int) -> int:
    x &= MASK32
    p1 = (x ^ 0x55555555) & 0xAAAAAAAA
    p2 = (~(x & 0x0F0F0F0F) & MASK32) ^ 0x33333333
    return (p1 | p2) & MASK32

# Workload C: Vector Arithmetic (4D Vector Affine Transform)
# Y = A * X + B mod 2^32
MATRIX_C = [
    [1, 2, 3, 4],
    [5, 6, 7, 8],
    [9, 10, 11, 12],
    [13, 14, 15, 16]
]
VECTOR_B_C = [17, 19, 23, 29]

def compute_workload_c_scalar(vec_x: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
    out = [0, 0, 0, 0]
    for r in range(4):
        acc = VECTOR_B_C[r]
        for c in range(4):
            acc = (acc + MATRIX_C[r][c] * (vec_x[c] & MASK32)) & MASK32
        out[r] = acc
    return (out[0], out[1], out[2], out[3])

# Workload D: Matrix Operations (4x4 Hadamard Transform)
HADAMARD_4 = [
    [1,  1,  1,  1],
    [1, -1,  1, -1],
    [1,  1, -1, -1],
    [1, -1, -1,  1]
]

def compute_workload_d_scalar(vec_x: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
    out = [0, 0, 0, 0]
    for r in range(4):
        acc = 0
        for c in range(4):
            val = vec_x[c] & MASK32
            if HADAMARD_4[r][c] == 1:
                acc = (acc + val) & MASK32
            else:
                acc = (acc - val) & MASK32
        out[r] = acc
    return (out[0], out[1], out[2], out[3])

# Workload E: Polynomial Evaluation (6th Degree Polynomial)
# P(x) = c0 + c1*x + c2*x^2 + ... + c6*x^6 mod 2^32
POLY_COEFFS_E = [41, 103, 239, 461, 787, 1109, 1453]

def compute_workload_e_scalar(x: int) -> int:
    x &= MASK32
    acc = 0
    cur_pow = 1
    for c in POLY_COEFFS_E:
        acc = (acc + c * cur_pow) & MASK32
        cur_pow = (cur_pow * x) & MASK32
    return acc

# Workload F: ARX Computation
# y = ((x + 0x9E3779B9) <<< 7) ^ 0x85EBCA6B mod 2^32
def compute_workload_f_scalar(x: int) -> int:
    x &= MASK32
    added = (x + 0x9E3779B9) & MASK32
    rotated = rotl32(added, 7)
    return (rotated ^ 0x85EBCA6B) & MASK32

# Workload G: Stateful Computation (16-bit Galois LFSR)
# Polynomial: x^16 + x^14 + x^13 + x^11 + 1 (Taps: 0xB400)
def compute_workload_g_trajectory(seed: int, steps: int) -> List[int]:
    state = seed & 0xFFFF
    if state == 0:
        state = 0xACE1
    traj = []
    for _ in range(steps):
        lsb = state & 1
        state >>= 1
        if lsb:
            state ^= 0xB400
        traj.append(state)
    return traj

# Workload H: Large Batch Transformations (Bit Reversal + Byte Shuffle)
def bit_reverse32(x: int) -> int:
    x = ((x & 0x55555555) << 1) | ((x >> 1) & 0x55555555)
    x = ((x & 0x33333333) << 2) | ((x >> 2) & 0x33333333)
    x = ((x & 0x0F0F0F0F) << 4) | ((x >> 4) & 0x0F0F0F0F)
    x = ((x & 0x00FF00FF) << 8) | ((x >> 8) & 0x00FF00FF)
    x = ((x & 0x0000FFFF) << 16) | ((x >> 16) & 0x0000FFFF)
    return x & MASK32

def compute_workload_h_scalar(x: int) -> int:
    rev = bit_reverse32(x)
    # Byte shuffle: B0 B1 B2 B3 -> B3 B1 B2 B0
    b0 = (rev >> 24) & 0xFF
    b1 = (rev >> 16) & 0xFF
    b2 = (rev >> 8) & 0xFF
    b3 = rev & 0xFF
    return ((b3 << 24) | (b1 << 16) | (b2 << 8) | b0) & MASK32

# Workload I: Reduced SHA-256 (Block 1 Rounds 0..15)
K256 = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
]

MIDSTATE_GENESIS = (
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
)

def compute_workload_i_reduced_sha(nonce: int) -> Tuple[int, ...]:
    """Execute rounds 0..15 of Block 1 for candidate nonce."""
    a, b, c, d, e, f, g, h = MIDSTATE_GENESIS
    W = [0] * 16
    W[0] = 0x00000001
    W[1] = 0x4a5e1e4b
    W[2] = 0x1d00ffff
    W[3] = nonce & MASK32
    
    for t in range(16):
        w = W[t] if t < 4 else (0x80000000 if t == 4 else 0)
        s1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25)
        ch = (e & f) ^ ((~e) & g)
        temp1 = (h + s1 + ch + K256[t] + w) & MASK32
        s0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22)
        maj = (a & b) ^ (a & c) ^ (b & c)
        temp2 = (s0 + maj) & MASK32
        
        h = g
        g = f
        f = e
        e = (d + temp1) & MASK32
        d = c
        c = b
        b = a
        a = (temp1 + temp2) & MASK32
        
    return (a, b, c, d, e, f, g, h)

# Workload J: Full SHA-256d PoW (Bitcoin Genesis Header)
GENESIS_HEADER_BYTES = bytes.fromhex(
    "01000000"
    "0000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
    "29ab5f49"
    "ffff001d"
    "1dac2b7c"
)
GENESIS_TARGET = 0x00000000FFFF0000000000000000000000000000000000000000000000000000

def compute_workload_j_sha256d(nonce: int) -> Tuple[bytes, bool]:
    """Execute full canonical SHA-256d and return (hash_bytes, meets_target)."""
    from stage10.pipeline_constructive import sha256d_reference, pow_predicate_reference
    header_prefix = GENESIS_HEADER_BYTES[:76]
    candidate_header = header_prefix + struct.pack("<I", nonce & MASK32)
    h_bytes = sha256d_reference(candidate_header)
    is_valid = pow_predicate_reference(candidate_header, GENESIS_TARGET)
    return (h_bytes, is_valid)
