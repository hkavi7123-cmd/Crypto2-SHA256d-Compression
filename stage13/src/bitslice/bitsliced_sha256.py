"""Stage 13: Exact Multi-Nonce Bitsliced SHA-256d Engine.

Processes W nonces simultaneously across 32 bit-planes of width W.
Rotations are 0-cost wire renamings; additions use exact 32-bit ripple-carry logic.
Accurately separates algorithmic operation count from vector parallelism.
"""

from typing import List, Tuple, Dict, Any, Optional
import struct
from ..baseline.baseline_sha256d import (
    K_CONSTANTS, H_INIT, GENESIS_HEADER_76,
    compute_midstate, sha256d_reference, pow_predicate_reference, C_STAGE10_VALIDATED, nonce_to_w3
)

# 32 bit-planes: list of 32 integers, each with W active bits
BitWord = List[int]


class BitslicedSHA256d:
    """Exact W-way bitsliced double SHA-256 processor."""

    def __init__(self, width: int = 64, header_76: bytes = GENESIS_HEADER_76):
        assert width > 0, "Width W must be positive"
        self.width = width
        self.mask_w = (1 << width) - 1
        self.header_76 = header_76
        self.midstate = compute_midstate(header_76[:64])
        self.tail_words = struct.unpack('>3I', header_76[64:76])
        self.gate_op_count = 0

    def reset_op_counter(self):
        self.gate_op_count = 0

    # ─── Bit-Plane Operations ─────────────────────────────────────────────────

    def const_word(self, val: int) -> BitWord:
        """Returns 32 bit-planes where each bit-plane is all-0s or all-1s of width W."""
        planes = []
        for i in range(32):
            bit = (val >> i) & 1
            planes.append(self.mask_w if bit else 0)
        return planes

    def transpose_nonces(self, nonces: List[int]) -> BitWord:
        """Transposes a list of W 32-bit integers into 32 bit-planes of width W."""
        assert len(nonces) == self.width, f"Expected {self.width} nonces, got {len(nonces)}"
        planes = [0] * 32
        for lane_idx, nonce in enumerate(nonces):
            for bit_idx in range(32):
                if (nonce >> bit_idx) & 1:
                    planes[bit_idx] |= (1 << lane_idx)
        return planes

    def untranspose_digests(self, digest_words: List[BitWord]) -> List[bytes]:
        """Converts 8 BitWords (each 32 bit-planes) back into W 32-byte binary digests."""
        assert len(digest_words) == 8
        results = []
        for lane_idx in range(self.width):
            words = []
            for w in digest_words:
                val = 0
                for bit_idx in range(32):
                    if (w[bit_idx] >> lane_idx) & 1:
                        val |= (1 << bit_idx)
                words.append(val)
            results.append(struct.pack('>8I', *words))
        return results

    def b_xor(self, a: BitWord, b: BitWord) -> BitWord:
        self.gate_op_count += 32
        return [(a[i] ^ b[i]) & self.mask_w for i in range(32)]

    def b_and(self, a: BitWord, b: BitWord) -> BitWord:
        self.gate_op_count += 32
        return [(a[i] & b[i]) & self.mask_w for i in range(32)]

    def b_or(self, a: BitWord, b: BitWord) -> BitWord:
        self.gate_op_count += 32
        return [(a[i] | b[i]) & self.mask_w for i in range(32)]

    def b_not(self, a: BitWord) -> BitWord:
        self.gate_op_count += 32
        return [(~a[i]) & self.mask_w for i in range(32)]

    def b_rotr(self, a: BitWord, n: int) -> BitWord:
        """Right rotation in bitslicing is ZERO bit-plane operations (wire routing)."""
        # Rotates indices: new bit i comes from old bit (i + n) % 32
        return [a[(i + n) % 32] for i in range(32)]

    def b_shr(self, a: BitWord, n: int) -> BitWord:
        """Right shift: higher bits filled with 0 (wire routing, 0 cost)."""
        res = []
        for i in range(32):
            if i + n < 32:
                res.append(a[i + n])
            else:
                res.append(0)
        return res

    def b_add(self, a: BitWord, b: BitWord) -> BitWord:
        """32-bit Ripple-Carry Adder across W lanes.
        Bit 0: S0 = A0 ^ B0, C1 = A0 & B0 (2 gate ops)
        Bit i: Xi = Ai ^ Bi, Si = Xi ^ Ci, Ci+1 = (Ai & Bi) | (Ci & Xi) (5 gate ops)
        Total gate ops = 2 + 31 * 5 = 157 ops.
        """
        res = [0] * 32

        # Bit 0
        s0 = (a[0] ^ b[0]) & self.mask_w
        c = (a[0] & b[0]) & self.mask_w
        res[0] = s0
        self.gate_op_count += 2

        # Bits 1..31
        for i in range(1, 32):
            xi = a[i] ^ b[i]
            si = xi ^ c
            res[i] = si & self.mask_w
            # Carry lookahead/ripple
            c = ((a[i] & b[i]) | (c & xi)) & self.mask_w
            self.gate_op_count += 5

        return res

    def b_ch(self, x: BitWord, y: BitWord, z: BitWord) -> BitWord:
        # Ch(x, y, z) = (x & y) ^ (~x & z)
        # 3 gate operations per bit = 96 gate ops
        res = []
        for i in range(32):
            term1 = x[i] & y[i]
            term2 = (~x[i]) & z[i]
            res.append((term1 ^ term2) & self.mask_w)
        self.gate_op_count += 96
        return res

    def b_maj(self, x: BitWord, y: BitWord, z: BitWord) -> BitWord:
        # Maj(x, y, z) = (x & y) ^ (x & z) ^ (y & z)
        # 5 gate operations per bit = 160 gate ops
        res = []
        for i in range(32):
            xy = x[i] & y[i]
            xz = x[i] & z[i]
            yz = y[i] & z[i]
            res.append((xy ^ xz ^ yz) & self.mask_w)
        self.gate_op_count += 160
        return res

    def b_sigma0(self, x: BitWord) -> BitWord:
        # rotr(7) ^ rotr(18) ^ shr(3)
        # Rotations are free; 2 XORs across 32 bits = 64 gate ops
        r7 = self.b_rotr(x, 7)
        r18 = self.b_rotr(x, 18)
        s3 = self.b_shr(x, 3)
        return self.b_xor(self.b_xor(r7, r18), s3)

    def b_sigma1(self, x: BitWord) -> BitWord:
        # rotr(17) ^ rotr(19) ^ shr(10)
        r17 = self.b_rotr(x, 17)
        r19 = self.b_rotr(x, 19)
        s10 = self.b_shr(x, 10)
        return self.b_xor(self.b_xor(r17, r19), s10)

    def b_Sigma0(self, x: BitWord) -> BitWord:
        # rotr(2) ^ rotr(13) ^ rotr(22)
        r2 = self.b_rotr(x, 2)
        r13 = self.b_rotr(x, 13)
        r22 = self.b_rotr(x, 22)
        return self.b_xor(self.b_xor(r2, r13), r22)

    def b_Sigma1(self, x: BitWord) -> BitWord:
        # rotr(6) ^ rotr(11) ^ rotr(25)
        r6 = self.b_rotr(x, 6)
        r11 = self.b_rotr(x, 11)
        r25 = self.b_rotr(x, 25)
        return self.b_xor(self.b_xor(r6, r11), r25)

    # ─── Full Bitsliced Double-SHA256 Execution ───────────────────────────────

    def process_batch(self, nonces: List[int]) -> Tuple[List[bytes], Dict[str, Any]]:
        """Processes a batch of W nonces and returns (digests, metrics)."""
        assert len(nonces) == self.width
        self.reset_op_counter()

        nonce_bword = self.transpose_nonces([nonce_to_w3(n) for n in nonces])

        # Block 1 Schedule
        W1: List[BitWord] = [
            self.const_word(self.tail_words[0]),
            self.const_word(self.tail_words[1]),
            self.const_word(self.tail_words[2]),
            nonce_bword,
            self.const_word(0x80000000),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0x00000280),
        ] + [self.const_word(0) for _ in range(48)]

        for t in range(16, 64):
            s1 = self.b_sigma1(W1[t - 2])
            s0 = self.b_sigma0(W1[t - 15])
            add1 = self.b_add(s1, W1[t - 7])
            add2 = self.b_add(add1, s0)
            W1[t] = self.b_add(add2, W1[t - 16])

        # Block 1 Compression starting from midstate
        state1 = [self.const_word(v) for v in self.midstate]
        a, b, c, d, e, f, g, h = state1

        for t in range(64):
            kt = self.const_word(K_CONSTANTS[t])
            s1_e = self.b_Sigma1(e)
            ch_efg = self.b_ch(e, f, g)
            t1_a = self.b_add(h, s1_e)
            t1_b = self.b_add(t1_a, ch_efg)
            t1_c = self.b_add(t1_b, kt)
            T1 = self.b_add(t1_c, W1[t])

            s0_a = self.b_Sigma0(a)
            maj_abc = self.b_maj(a, b, c)
            T2 = self.b_add(s0_a, maj_abc)

            h, g, f = g, f, e
            e = self.b_add(d, T1)
            d, c, b = c, b, a
            a = self.b_add(T1, T2)

        # Feedforward Block 1
        h1 = [
            self.b_add(state1[0], a),
            self.b_add(state1[1], b),
            self.b_add(state1[2], c),
            self.b_add(state1[3], d),
            self.b_add(state1[4], e),
            self.b_add(state1[5], f),
            self.b_add(state1[6], g),
            self.b_add(state1[7], h),
        ]

        # Hash 2 Schedule
        W2: List[BitWord] = list(h1) + [
            self.const_word(0x80000000),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0),
            self.const_word(0x00000100),
        ] + [self.const_word(0) for _ in range(48)]

        for t in range(16, 64):
            s1 = self.b_sigma1(W2[t - 2])
            s0 = self.b_sigma0(W2[t - 15])
            add1 = self.b_add(s1, W2[t - 7])
            add2 = self.b_add(add1, s0)
            W2[t] = self.b_add(add2, W2[t - 16])

        # Hash 2 Compression
        state2 = [self.const_word(v) for v in H_INIT]
        a, b, c, d, e, f, g, h = state2

        for t in range(64):
            kt = self.const_word(K_CONSTANTS[t])
            s1_e = self.b_Sigma1(e)
            ch_efg = self.b_ch(e, f, g)
            t1_a = self.b_add(h, s1_e)
            t1_b = self.b_add(t1_a, ch_efg)
            t1_c = self.b_add(t1_b, kt)
            T1 = self.b_add(t1_c, W2[t])

            s0_a = self.b_Sigma0(a)
            maj_abc = self.b_maj(a, b, c)
            T2 = self.b_add(s0_a, maj_abc)

            h, g, f = g, f, e
            e = self.b_add(d, T1)
            d, c, b = c, b, a
            a = self.b_add(T1, T2)

        # Feedforward Hash 2
        h2 = [
            self.b_add(state2[0], a),
            self.b_add(state2[1], b),
            self.b_add(state2[2], c),
            self.b_add(state2[3], d),
            self.b_add(state2[4], e),
            self.b_add(state2[5], f),
            self.b_add(state2[6], g),
            self.b_add(state2[7], h),
        ]

        digests = self.untranspose_digests(h2)

        # Metrics accounting
        total_gate_ops = self.gate_op_count
        # Gate ops per candidate:
        gate_ops_per_cand = total_gate_ops / self.width
        # Baseline ops for W candidates:
        baseline_scalar_ops = C_STAGE10_VALIDATED * self.width

        # Distinct metrics required by Stage 13:
        # 1. Algorithmic Gate Cost Ratio = Baseline / Total Gate Ops
        # 2. Vector Gate Speedup = Baseline / (Total Gate Ops / W)
        metrics = {
            "width_W": self.width,
            "total_gate_ops": total_gate_ops,
            "gate_ops_per_candidate": gate_ops_per_cand,
            "baseline_scalar_ops_total": baseline_scalar_ops,
            "baseline_ops_per_cand": C_STAGE10_VALIDATED,
            "algorithmic_gate_expansion_factor": total_gate_ops / baseline_scalar_ops,
            "amortized_gate_ops_per_cand": gate_ops_per_cand,
            "vector_parallelism_factor": self.width,
        }

        return digests, metrics
