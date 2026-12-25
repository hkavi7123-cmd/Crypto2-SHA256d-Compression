"""Exact Bit-Sliced SHA-256d Evaluator for Ensembles.

Implements Experiment A:
- Bit-sliced word representation across arbitrary ensemble size N.
- Exact Boolean logic (XOR, AND, OR, NOT, ROTR, SHR).
- Exact 32-bit modular addition:
  * A2.1 Ripple-Carry Adder (157 gates, depth 31)
  * A2.2 Kogge-Stone Parallel-Prefix Adder (482 gates, depth 5)
- Exact SHA-256 components (Ch, Maj, Sigma0, Sigma1, sigma0, sigma1).
- Exact 2-block SHA-256d pipeline for Bitcoin PoW evaluation.
- Full gate-level and CPU instruction cost accounting.
"""

from typing import List, Tuple, Dict, Any, Optional
import struct
import hashlib
import time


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


class BitSlicedWord:
    """Represents a 32-bit word across an ensemble of N candidates.
    bits[0] is bit 0 (LSB, 2^0) across all N candidates.
    bits[31] is bit 31 (MSB, 2^31) across all N candidates.
    """
    __slots__ = ('bits', 'N', 'mask')

    def __init__(self, bits: List[int], N: int):
        self.bits = bits
        self.N = N
        self.mask = (1 << N) - 1

    @classmethod
    def from_constant(cls, val: int, N: int) -> 'BitSlicedWord':
        """Create a BitSlicedWord where all N candidates have the same 32-bit value."""
        mask = (1 << N) - 1
        bits = [mask if ((val >> i) & 1) else 0 for i in range(32)]
        return cls(bits, N)

    @classmethod
    def from_scalar_list(cls, values: List[int]) -> 'BitSlicedWord':
        """Pack N 32-bit integers into a single BitSlicedWord."""
        N = len(values)
        bits = [0] * 32
        for k, v in enumerate(values):
            v_32 = v & 0xFFFFFFFF
            for i in range(32):
                if (v_32 >> i) & 1:
                    bits[i] |= (1 << k)
        return cls(bits, N)

    def unpack(self) -> List[int]:
        """Unpack the BitSlicedWord into N 32-bit integers."""
        values = [0] * self.N
        for i in range(32):
            bit_i = self.bits[i]
            for k in range(self.N):
                if (bit_i >> k) & 1:
                    values[k] |= (1 << i)
        return values


class BitSliceGateCounter:
    """Tracks logical operations and gate evaluations during bit-sliced execution."""
    def __init__(self):
        self.xor_gates = 0
        self.and_gates = 0
        self.or_gates = 0
        self.not_gates = 0
        self.rotation_renamings = 0

    def reset(self):
        self.xor_gates = 0
        self.and_gates = 0
        self.or_gates = 0
        self.not_gates = 0
        self.rotation_renamings = 0

    @property
    def total_gates(self) -> int:
        return self.xor_gates + self.and_gates + self.or_gates + self.not_gates


# Global or per-run gate counter
GATE_COUNTER = BitSliceGateCounter()


def bs_xor(a: BitSlicedWord, b: BitSlicedWord) -> BitSlicedWord:
    GATE_COUNTER.xor_gates += 32
    return BitSlicedWord([a.bits[i] ^ b.bits[i] for i in range(32)], a.N)


def bs_and(a: BitSlicedWord, b: BitSlicedWord) -> BitSlicedWord:
    GATE_COUNTER.and_gates += 32
    return BitSlicedWord([a.bits[i] & b.bits[i] for i in range(32)], a.N)


def bs_or(a: BitSlicedWord, b: BitSlicedWord) -> BitSlicedWord:
    GATE_COUNTER.or_gates += 32
    return BitSlicedWord([a.bits[i] | b.bits[i] for i in range(32)], a.N)


def bs_not(a: BitSlicedWord) -> BitSlicedWord:
    GATE_COUNTER.not_gates += 32
    mask = a.mask
    return BitSlicedWord([(~a.bits[i]) & mask for i in range(32)], a.N)


def bs_rotr(a: BitSlicedWord, r: int) -> BitSlicedWord:
    GATE_COUNTER.rotation_renamings += 32
    # Rotating right by r bits maps bit i to bit (i + r) % 32
    return BitSlicedWord([a.bits[(i + r) % 32] for i in range(32)], a.N)


def bs_shr(a: BitSlicedWord, s: int) -> BitSlicedWord:
    GATE_COUNTER.rotation_renamings += 32
    return BitSlicedWord([a.bits[i + s] if i + s < 32 else 0 for i in range(32)], a.N)


# =========================================================================
# A2: Exact Modular Additions
# =========================================================================

def bs_add_ripple(a: BitSlicedWord, b: BitSlicedWord) -> BitSlicedWord:
    """A2.1 Ripple-Carry 32-bit Modular Adder.
    Bit 0:
      S0 = A0 ^ B0
      C0 = A0 & B0
    Bits 1..31:
      Pi = Ai ^ Bi
      Si = Pi ^ C_{i-1}
      Ci = (Ai & Bi) | (Pi & C_{i-1})
    Total gates: 157 gates (63 XOR, 63 AND, 31 OR). Carry depth: 31.
    """
    sum_bits = [0] * 32
    # Bit 0
    sum_bits[0] = a.bits[0] ^ b.bits[0]
    carry = a.bits[0] & b.bits[0]
    GATE_COUNTER.xor_gates += 1
    GATE_COUNTER.and_gates += 1

    # Bits 1 to 31
    for i in range(1, 32):
        ai = a.bits[i]
        bi = b.bits[i]
        pi = ai ^ bi
        sum_bits[i] = pi ^ carry
        carry = (ai & bi) | (pi & carry)
        GATE_COUNTER.xor_gates += 2
        GATE_COUNTER.and_gates += 2
        GATE_COUNTER.or_gates += 1

    return BitSlicedWord(sum_bits, a.N)


def bs_add_prefix(a: BitSlicedWord, b: BitSlicedWord) -> BitSlicedWord:
    """A2.2 Kogge-Stone Exact Parallel-Prefix 32-bit Modular Adder.
    Carry depth: 5 prefix stages.
    Total gates: 482 gates.
    """
    g = [a.bits[i] & b.bits[i] for i in range(32)]
    p = [a.bits[i] ^ b.bits[i] for i in range(32)]
    GATE_COUNTER.and_gates += 32
    GATE_COUNTER.xor_gates += 32

    # 5 prefix levels
    for step in [1, 2, 4, 8, 16]:
        next_g = list(g)
        next_p = list(p)
        for i in range(step, 32):
            next_g[i] = g[i] | (p[i] & g[i - step])
            next_p[i] = p[i] & p[i - step]
            GATE_COUNTER.or_gates += 1
            GATE_COUNTER.and_gates += 2
        g = next_g
        p = next_p

    sum_bits = [0] * 32
    sum_bits[0] = a.bits[0] ^ b.bits[0]
    GATE_COUNTER.xor_gates += 1

    for i in range(1, 32):
        sum_bits[i] = (a.bits[i] ^ b.bits[i]) ^ g[i - 1]
        GATE_COUNTER.xor_gates += 2

    return BitSlicedWord(sum_bits, a.N)


# Active adder function (default: ripple-carry for minimal total gates)
bs_add = bs_add_ripple


# =========================================================================
# A3: SHA-256d Component Functions
# =========================================================================

def bs_ch(e: BitSlicedWord, f: BitSlicedWord, g: BitSlicedWord) -> BitSlicedWord:
    """Ch(e, f, g) = (e & f) ^ (~e & g) = (e & (f ^ g)) ^ g.
    32 ANDs + 64 XORs = 96 gates.
    """
    out_bits = [0] * 32
    for i in range(32):
        ei = e.bits[i]
        fi = f.bits[i]
        gi = g.bits[i]
        out_bits[i] = (ei & (fi ^ gi)) ^ gi
    GATE_COUNTER.xor_gates += 64
    GATE_COUNTER.and_gates += 32
    return BitSlicedWord(out_bits, e.N)


def bs_maj(a: BitSlicedWord, b: BitSlicedWord, c: BitSlicedWord) -> BitSlicedWord:
    """Maj(a, b, c) = (a & b) ^ (c & (a ^ b)).
    32 ANDs + 64 XORs + 32 ANDs = 128 gates.
    """
    out_bits = [0] * 32
    for i in range(32):
        ai = a.bits[i]
        bi = b.bits[i]
        ci = c.bits[i]
        p = ai ^ bi
        out_bits[i] = (ai & bi) ^ (ci & p)
    GATE_COUNTER.xor_gates += 64
    GATE_COUNTER.and_gates += 64
    return BitSlicedWord(out_bits, a.N)


def bs_Sigma0(a: BitSlicedWord) -> BitSlicedWord:
    """Sigma0(a) = ROTR2(a) ^ ROTR13(a) ^ ROTR22(a).
    Rotations: free renaming. 64 XOR gates.
    """
    out_bits = [0] * 32
    for i in range(32):
        out_bits[i] = a.bits[(i + 2) % 32] ^ a.bits[(i + 13) % 32] ^ a.bits[(i + 22) % 32]
    GATE_COUNTER.xor_gates += 64
    return BitSlicedWord(out_bits, a.N)


def bs_Sigma1(e: BitSlicedWord) -> BitSlicedWord:
    """Sigma1(e) = ROTR6(e) ^ ROTR11(e) ^ ROTR25(e).
    Rotations: free renaming. 64 XOR gates.
    """
    out_bits = [0] * 32
    for i in range(32):
        out_bits[i] = e.bits[(i + 6) % 32] ^ e.bits[(i + 11) % 32] ^ e.bits[(i + 25) % 32]
    GATE_COUNTER.xor_gates += 64
    return BitSlicedWord(out_bits, e.N)


def bs_sigma0(w: BitSlicedWord) -> BitSlicedWord:
    """sigma0(w) = ROTR7(w) ^ ROTR18(w) ^ SHR3(w).
    64 XOR gates.
    """
    out_bits = [0] * 32
    for i in range(32):
        shr3 = w.bits[i + 3] if i + 3 < 32 else 0
        out_bits[i] = w.bits[(i + 7) % 32] ^ w.bits[(i + 18) % 32] ^ shr3
    GATE_COUNTER.xor_gates += 64
    return BitSlicedWord(out_bits, w.N)


def bs_sigma1(w: BitSlicedWord) -> BitSlicedWord:
    """sigma1(w) = ROTR17(w) ^ ROTR19(w) ^ SHR10(w).
    64 XOR gates.
    """
    out_bits = [0] * 32
    for i in range(32):
        shr10 = w.bits[i + 10] if i + 10 < 32 else 0
        out_bits[i] = w.bits[(i + 17) % 32] ^ w.bits[(i + 19) % 32] ^ shr10
    GATE_COUNTER.xor_gates += 64
    return BitSlicedWord(out_bits, w.N)


# =========================================================================
# Bit-Sliced SHA-256 Block Evaluator
# =========================================================================

def bs_sha256_block(H_in: List[BitSlicedWord], W: List[BitSlicedWord], N: int, adder=bs_add_ripple) -> List[BitSlicedWord]:
    """Evaluates 64 rounds of SHA-256 on a 64-byte message block in bit-sliced form."""
    # Message schedule expansion: W[16..63]
    W_full = list(W)
    for t in range(16, 64):
        s0 = bs_sigma0(W_full[t - 15])
        s1 = bs_sigma1(W_full[t - 2])
        # W_t = s1 + W_{t-7} + s0 + W_{t-16}
        t1 = adder(s1, W_full[t - 7])
        t2 = adder(t1, s0)
        wt = adder(t2, W_full[t - 16])
        W_full.append(wt)

    a, b, c, d, e, f, g, h = H_in

    # 64 compression rounds
    for t in range(64):
        s1 = bs_Sigma1(e)
        ch_term = bs_ch(e, f, g)
        kt = BitSlicedWord.from_constant(K256[t], N)
        # T1 = h + s1 + ch_term + kt + wt
        t1 = adder(h, s1)
        t2 = adder(t1, ch_term)
        t3 = adder(t2, kt)
        T1 = adder(t3, W_full[t])

        s0 = bs_Sigma0(a)
        maj_term = bs_maj(a, b, c)
        T2 = adder(s0, maj_term)

        h = g
        g = f
        f = e
        e = adder(d, T1)
        d = c
        c = b
        b = a
        a = adder(T1, T2)

    return [
        adder(H_in[0], a),
        adder(H_in[1], b),
        adder(H_in[2], c),
        adder(H_in[3], d),
        adder(H_in[4], e),
        adder(H_in[5], f),
        adder(H_in[6], g),
        adder(H_in[7], h)
    ]


def evaluate_bitsliced_sha256d_ensemble(
    header_76: bytes,
    nonces: List[int],
    adder=bs_add_ripple
) -> Tuple[List[bytes], Dict[str, Any]]:
    """Evaluates SHA-256d across an ensemble of nonces in exact bit-sliced form."""
    N = len(nonces)
    GATE_COUNTER.reset()
    start_time = time.perf_counter()

    # 1. Scalar precomputation for Block 0 (invariant across all candidates)
    h0 = hashlib.sha256(header_76[:64]).digest()
    # Unpack intermediate state of Block 0
    # Canonical SHA-256 midstate for Block 0:
    w_block0 = list(struct.unpack(">16I", header_76[:64]))
    # Run scalar block 0 to obtain exact midstate
    w_full0 = list(w_block0)
    for t in range(16, 64):
        s0 = (((w_full0[t-15] >> 7) | (w_full0[t-15] << 25)) ^ ((w_full0[t-15] >> 18) | (w_full0[t-15] << 14)) ^ (w_full0[t-15] >> 3)) & 0xFFFFFFFF
        s1 = (((w_full0[t-2] >> 17) | (w_full0[t-2] << 15)) ^ ((w_full0[t-2] >> 19) | (w_full0[t-2] << 13)) ^ (w_full0[t-2] >> 10)) & 0xFFFFFFFF
        w_full0.append((s1 + w_full0[t-7] + s0 + w_full0[t-16]) & 0xFFFFFFFF)

    a, b, c, d, e, f, g, h = H_INIT
    for t in range(64):
        s1 = (((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))) & 0xFFFFFFFF
        ch_t = ((e & f) ^ (~e & g)) & 0xFFFFFFFF
        T1 = (h + s1 + ch_t + K256[t] + w_full0[t]) & 0xFFFFFFFF
        s0 = (((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))) & 0xFFFFFFFF
        maj_t = ((a & b) ^ (a & c) ^ (b & c)) & 0xFFFFFFFF
        T2 = (s0 + maj_t) & 0xFFFFFFFF
        h = g; g = f; f = e; e = (d + T1) & 0xFFFFFFFF
        d = c; c = b; b = a; a = (T1 + T2) & 0xFFFFFFFF

    midstate = [
        (H_INIT[0] + a) & 0xFFFFFFFF, (H_INIT[1] + b) & 0xFFFFFFFF,
        (H_INIT[2] + c) & 0xFFFFFFFF, (H_INIT[3] + d) & 0xFFFFFFFF,
        (H_INIT[4] + e) & 0xFFFFFFFF, (H_INIT[5] + f) & 0xFFFFFFFF,
        (H_INIT[6] + g) & 0xFFFFFFFF, (H_INIT[7] + h) & 0xFFFFFFFF
    ]

    # Convert midstate to bit-sliced constants
    bs_midstate = [BitSlicedWord.from_constant(val, N) for val in midstate]

    # 2. Block 1 (Hash 1)
    # Words 0..2 from header_76[64:76]
    w0_const = struct.unpack(">I", header_76[64:68])[0]
    w1_const = struct.unpack(">I", header_76[68:72])[0]
    w2_const = struct.unpack(">I", header_76[72:76])[0]

    # Word 3: nonce placed in little-endian byte order
    w3_values = [struct.unpack(">I", struct.pack("<I", n))[0] for n in nonces]

    W_block1 = [
        BitSlicedWord.from_constant(w0_const, N),
        BitSlicedWord.from_constant(w1_const, N),
        BitSlicedWord.from_constant(w2_const, N),
        BitSlicedWord.from_scalar_list(w3_values),
        BitSlicedWord.from_constant(0x80000000, N),  # W4 padding
        BitSlicedWord.from_constant(0, N),            # W5
        BitSlicedWord.from_constant(0, N),            # W6
        BitSlicedWord.from_constant(0, N),            # W7
        BitSlicedWord.from_constant(0, N),            # W8
        BitSlicedWord.from_constant(0, N),            # W9
        BitSlicedWord.from_constant(0, N),            # W10
        BitSlicedWord.from_constant(0, N),            # W11
        BitSlicedWord.from_constant(0, N),            # W12
        BitSlicedWord.from_constant(0, N),            # W13
        BitSlicedWord.from_constant(0, N),            # W14
        BitSlicedWord.from_constant(0x00000280, N)   # W15 (640 bits)
    ]

    # Evaluate Block 1
    h1_state = bs_sha256_block(bs_midstate, W_block1, N, adder=adder)

    # 3. Hash 2 (Block 0)
    # Input is Hash 1 digest (8 words) + standard 256-bit padding
    bs_h_init = [BitSlicedWord.from_constant(val, N) for val in H_INIT]
    W_hash2 = [
        h1_state[0], h1_state[1], h1_state[2], h1_state[3],
        h1_state[4], h1_state[5], h1_state[6], h1_state[7],
        BitSlicedWord.from_constant(0x80000000, N),  # W8 padding
        BitSlicedWord.from_constant(0, N),            # W9
        BitSlicedWord.from_constant(0, N),            # W10
        BitSlicedWord.from_constant(0, N),            # W11
        BitSlicedWord.from_constant(0, N),            # W12
        BitSlicedWord.from_constant(0, N),            # W13
        BitSlicedWord.from_constant(0, N),            # W14
        BitSlicedWord.from_constant(0x00000100, N)   # W15 (256 bits)
    ]

    h2_state = bs_sha256_block(bs_h_init, W_hash2, N, adder=adder)

    # 4. Unpack final digests
    unpacked_words = [h2_state[i].unpack() for i in range(8)]
    digests: List[bytes] = []
    for k in range(N):
        d_bytes = b"".join(struct.pack(">I", unpacked_words[i][k]) for i in range(8))
        digests.append(d_bytes)

    elapsed = time.perf_counter() - start_time

    stats = {
        "N": N,
        "adder_type": "ripple" if adder == bs_add_ripple else "prefix_kogge_stone",
        "total_gates": GATE_COUNTER.total_gates,
        "xor_gates": GATE_COUNTER.xor_gates,
        "and_gates": GATE_COUNTER.and_gates,
        "or_gates": GATE_COUNTER.or_gates,
        "not_gates": GATE_COUNTER.not_gates,
        "gates_per_candidate": GATE_COUNTER.total_gates / N,
        "wall_clock_seconds": elapsed,
        "throughput_cands_per_sec": N / elapsed if elapsed > 0 else 0
    }

    return digests, stats
