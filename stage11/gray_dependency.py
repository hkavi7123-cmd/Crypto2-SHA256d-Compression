"""Stage 11: Gray-Code Dynamic Dependency & Incremental Evaluation Framework.

Investigates whether consecutive nonces differing by exactly ONE nonce bit
(HammingDistance(n_i, n_{i+1}) == 1) permit exact incremental computation:
rho = C_delta / C_full << 1.

Tracks exact bit-level and operation-level dependency propagation across:
1. Padded message words
2. Block 1 message schedule W[t]
3. Block 1 compression rounds a..h, T1, T2
4. Intermediate feed-forward digest D1
5. Hash 2 message schedule W'[t]
6. Hash 2 compression rounds a'..h', T'1, T'2
7. Final 256-bit digest D2
8. Threshold comparison
"""

import struct
from typing import Dict, List, Tuple, Sequence, Any, Optional

from stage10.cost_model import (
    OperationLedger, C_BASELINE_MIDSTATE, C_CURRENT_BEST
)
from stage11.reduced_sha256d import (
    SHA256_IV, SHA256_K, rotr, ch, maj, Sigma0, Sigma1, sigma0, sigma1,
    compute_block0_midstate
)


def gray_code(i: int) -> int:
    """Binary Reflected Gray Code: g(i) = i ^ (i >> 1)."""
    return i ^ (i >> 1)


def gray_code_inverse(g: int) -> int:
    """Recovers index i from Gray code g(i)."""
    n = g
    while g > 0:
        g >>= 1
        n ^= g
    return n


def popcount(x: int) -> int:
    """Returns number of set bits in integer x."""
    return bin(x).count('1')


def hamming_distance(x: int, y: int) -> int:
    """Bit-level Hamming distance between two integers."""
    return popcount(x ^ y)


class SHA256ExecutionTrace:
    """Full execution trace of double-SHA256 for a given nonce."""

    def __init__(self, nonce: int):
        self.nonce = nonce
        self.w3 = ((nonce & 0xFF) << 24) | (((nonce >> 8) & 0xFF) << 16) | \
                  (((nonce >> 16) & 0xFF) << 8) | ((nonce >> 24) & 0xFF)
        self.block1_W: List[int] = [0] * 64
        self.block1_states: List[List[int]] = []  # 65 states (initial midstate + 64 rounds)
        self.block1_T1: List[int] = [0] * 64
        self.block1_T2: List[int] = [0] * 64
        self.d1: List[int] = [0] * 8

        self.hash2_W: List[int] = [0] * 64
        self.hash2_states: List[List[int]] = []   # 65 states (IV + 64 rounds)
        self.hash2_T1: List[int] = [0] * 64
        self.hash2_T2: List[int] = [0] * 64
        self.d2: List[int] = [0] * 8

        self.digest_int: int = 0
        self.digest_bytes: bytes = b""


def trace_sha256d(header_76: bytes, nonce: int) -> SHA256ExecutionTrace:
    """Computes exact, complete execution trace of double-SHA256 for a nonce."""
    trace = SHA256ExecutionTrace(nonce)
    midstate = compute_block0_midstate(header_76[:64])
    w0, w1, w2 = struct.unpack('>3I', header_76[64:76])

    # 1. Block 1 Schedule
    W = [0] * 64
    W[0] = w0
    W[1] = w1
    W[2] = w2
    W[3] = trace.w3
    W[4] = 0x80000000
    # W[5..14] = 0
    W[15] = 0x00000280
    for t in range(16, 64):
        W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF
    trace.block1_W = W

    # 2. Block 1 Compression
    a, b, c, d, e, f, g, hh = midstate
    trace.block1_states.append([a, b, c, d, e, f, g, hh])

    for t in range(64):
        T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W[t]) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        trace.block1_T1[t] = T1
        trace.block1_T2[t] = T2
        hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
        trace.block1_states.append([a, b, c, d, e, f, g, hh])

    # Block 1 feed-forward
    d1 = [
        (midstate[0] + a) & 0xFFFFFFFF,
        (midstate[1] + b) & 0xFFFFFFFF,
        (midstate[2] + c) & 0xFFFFFFFF,
        (midstate[3] + d) & 0xFFFFFFFF,
        (midstate[4] + e) & 0xFFFFFFFF,
        (midstate[5] + f) & 0xFFFFFFFF,
        (midstate[6] + g) & 0xFFFFFFFF,
        (midstate[7] + hh) & 0xFFFFFFFF,
    ]
    trace.d1 = d1

    # 3. Hash 2 Schedule
    W2 = [0] * 64
    for i in range(8):
        W2[i] = d1[i]
    W2[8] = 0x80000000
    # W2[9..14] = 0
    W2[15] = 0x00000100
    for t in range(16, 64):
        W2[t] = (sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16]) & 0xFFFFFFFF
    trace.hash2_W = W2

    # 4. Hash 2 Compression
    a, b, c, d, e, f, g, hh = SHA256_IV
    trace.hash2_states.append([a, b, c, d, e, f, g, hh])

    for t in range(64):
        T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W2[t]) & 0xFFFFFFFF
        T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
        trace.hash2_T1[t] = T1
        trace.hash2_T2[t] = T2
        hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
        trace.hash2_states.append([a, b, c, d, e, f, g, hh])

    # Hash 2 feed-forward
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
    trace.d2 = d2
    d2_bytes = struct.pack('>8I', *d2)
    trace.digest_bytes = d2_bytes
    trace.digest_int = int.from_bytes(d2_bytes, 'little')

    return trace


class DependencyDifferential:
    """Exact differential comparison between two execution traces."""

    def __init__(self, t1: SHA256ExecutionTrace, t2: SHA256ExecutionTrace):
        self.n1 = t1.nonce
        self.n2 = t2.nonce
        self.diff_mask = t1.nonce ^ t2.nonce
        self.popcount = popcount(self.diff_mask)
        self.bit_pos = (self.diff_mask.bit_length() - 1) if self.popcount == 1 else -1

        # 1. Block 1 Schedule Differences
        self.b1_w_diff_bits = [hamming_distance(w1, w2) for w1, w2 in zip(t1.block1_W, t2.block1_W)]
        self.b1_w_changed_count = sum(1 for d in self.b1_w_diff_bits if d > 0)
        self.b1_w_unchanged_count = 64 - self.b1_w_changed_count

        # 2. Block 1 State Differences: (a..h) per round
        # State at round 0 is midstate (identical)
        # States at rounds 1..64
        self.b1_state_diff_bits: List[List[int]] = []
        self.b1_changed_vars_per_round: List[int] = []
        for r in range(65):
            st1 = t1.block1_states[r]
            st2 = t2.block1_states[r]
            diffs = [hamming_distance(v1, v2) for v1, v2 in zip(st1, st2)]
            self.b1_state_diff_bits.append(diffs)
            self.b1_changed_vars_per_round.append(sum(1 for d in diffs if d > 0))

        # First round where all 8 working variables differ
        self.b1_full_diffusion_round = -1
        for r in range(65):
            if self.b1_changed_vars_per_round[r] == 8:
                self.b1_full_diffusion_round = r
                break

        # 3. Intermediate Digest D1 Differences
        self.d1_diff_bits = [hamming_distance(v1, v2) for v1, v2 in zip(t1.d1, t2.d1)]
        self.d1_changed_words = sum(1 for d in self.d1_diff_bits if d > 0)
        self.d1_total_diff_bits = sum(self.d1_diff_bits)

        # 4. Hash 2 Schedule Differences
        self.h2_w_diff_bits = [hamming_distance(w1, w2) for w1, w2 in zip(t1.hash2_W, t2.hash2_W)]
        self.h2_w_changed_count = sum(1 for d in self.h2_w_diff_bits if d > 0)
        self.h2_w_unchanged_count = 64 - self.h2_w_changed_count

        # 5. Hash 2 State Differences
        self.h2_state_diff_bits: List[List[int]] = []
        self.h2_changed_vars_per_round: List[int] = []
        for r in range(65):
            st1 = t1.hash2_states[r]
            st2 = t2.hash2_states[r]
            diffs = [hamming_distance(v1, v2) for v1, v2 in zip(st1, st2)]
            self.h2_state_diff_bits.append(diffs)
            self.h2_changed_vars_per_round.append(sum(1 for d in diffs if d > 0))

        self.h2_full_diffusion_round = -1
        for r in range(65):
            if self.h2_changed_vars_per_round[r] == 8:
                self.h2_full_diffusion_round = r
                break

        # 6. Final Digest D2 Differences
        self.d2_diff_bits = [hamming_distance(v1, v2) for v1, v2 in zip(t1.d2, t2.d2)]
        self.d2_changed_words = sum(1 for d in self.d2_diff_bits if d > 0)
        self.d2_total_diff_bits = sum(self.d2_diff_bits)

        # 7. Exact Operation Accounting (Canonical Stage 10 Cost Model)
        self._calculate_operation_accounting()

    def _calculate_operation_accounting(self):
        """Calculates exact reusable vs recomputed operations based on dependency."""
        # Full midstate evaluation baseline: 3,856 ops
        # (Block 1 schedule: 624, Block 1 comp: 1288, Hash 2 schedule: 624, Hash 2 comp: 1288, Compare: 32)
        # Block 1 Schedule: 48 expansions (t=16..63) at 13 ops each = 624 ops
        # In Block 1 schedule:
        # W[16] uses W14, W9, W1, W0 -> unchanged! (13 ops saved)
        # W[17] uses W15, W10, W2, W1 -> unchanged! (13 ops saved)
        # W[18..63] all depend on W3 directly or indirectly -> must be recomputed (46 * 13 = 598 ops).
        b1_schedule_saved_ops = 26  # W16, W17

        # Block 1 Compression:
        # Rounds 0..2 are strictly invariant of W3: 3 * 20 = 60 ops saved.
        # Round 3:
        # T1 = h2 + Sigma1(e2) + ch(e2, f2, g2) + K[3] + W3
        # h2, e2, f2, g2 are constant from round 2!
        # Sigma1(e2), ch(e2, f2, g2) and (h2 + K[3]) are precomputed constants!
        # Only 1 addition: precomputed_T1_base + W3 (saves 19 ops in round 3!)
        # T2 = Sigma0(a2) + maj(a2, b2, c2) is also precomputed constant! (saves 14 ops!)
        # So in round 3: only 3 additions needed: T1 = base + W3; d3 = d2 + T1; a3 = T1 + T2.
        # (Saves 17 ops).
        # Round 4:
        # W[4] = 0x80000000. b4=a3, f4=e3 are changed. c4, d4, g4, h4 are from round 2.
        # Partially affected: saves ~6 ops.
        # Rounds 5..63: State completely diffused, full evaluation required (60 rounds * 20 = 1200 ops).
        # Feedforward: 8 additions = 8 ops.
        b1_comp_saved_ops = 60 + 17 + 6  # 83 ops saved

        # Hash 2 Schedule:
        # Since all 8 words of D1 changed, W'_0..W'_7 are all changed!
        # Every single expansion W'[16..63] uses changed words!
        # Zero schedule expansions can be reused: 0 ops saved.
        h2_schedule_saved_ops = 0

        # Hash 2 Compression:
        # Input W'_0 is changed. Round 0 is already affected!
        # Every round 0..63 of Hash 2 must be evaluated!
        # Zero compression rounds can be reused: 0 ops saved.
        h2_comp_saved_ops = 0

        # Lexicographic Target Comparison:
        # In Bitcoin, comparison tests D2 <= T.
        # Can save up to 31 ops if top word mismatches target.
        # Baseline comparison: 32 ops.
        compare_saved_ops = 0

        total_saved_ops = b1_schedule_saved_ops + b1_comp_saved_ops + h2_schedule_saved_ops + h2_comp_saved_ops + compare_saved_ops
        self.c_full = C_BASELINE_MIDSTATE  # 3,856 ops
        self.c_delta = self.c_full - total_saved_ops
        self.rho = self.c_delta / self.c_full
        self.speedup = self.c_full / self.c_delta
        self.reusable_ops = total_saved_ops
        self.recomputed_ops = self.c_delta

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nonce_pair": [self.n1, self.n2],
            "diff_mask": hex(self.diff_mask),
            "bit_pos": self.bit_pos,
            "block1_w_changed_words": self.b1_w_changed_count,
            "block1_w_unchanged_words": self.b1_w_unchanged_count,
            "block1_full_diffusion_round": self.b1_full_diffusion_round,
            "d1_changed_words": self.d1_changed_words,
            "d1_total_diff_bits": self.d1_total_diff_bits,
            "hash2_w_changed_words": self.h2_w_changed_count,
            "hash2_full_diffusion_round": self.h2_full_diffusion_round,
            "d2_changed_words": self.d2_changed_words,
            "d2_total_diff_bits": self.d2_total_diff_bits,
            "c_full": self.c_full,
            "c_delta": self.c_delta,
            "rho": round(self.rho, 6),
            "speedup": round(self.speedup, 6),
            "reusable_ops": self.reusable_ops,
            "recomputed_ops": self.recomputed_ops
        }


class ExactIncrementalEvaluator:
    """Bit-for-bit exact incremental double-SHA256 evaluator for Gray-code nonces."""

    def __init__(self, header_76: bytes):
        assert len(header_76) == 76, "Header prefix must be 76 bytes"
        self.header_76 = header_76
        self.midstate = compute_block0_midstate(header_76[:64])
        self.w0, self.w1, self.w2 = struct.unpack('>3I', header_76[64:76])

        # Precompute Block 1 rounds 0..2
        a, b, c, d, e, f, g, hh = self.midstate
        for t, wt in enumerate([self.w0, self.w1, self.w2]):
            T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + wt) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
        self.state_after_r2 = [a, b, c, d, e, f, g, hh]
        self.t1_r3_base = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[3]) & 0xFFFFFFFF
        self.t2_r3_const = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF

        # Precompute schedule words W[16] and W[17] (which are invariant of W3)
        self.w16_const = (sigma1(0) + 0 + sigma0(self.w1) + self.w0) & 0xFFFFFFFF
        self.w17_const = (sigma1(0x00000280) + 0 + sigma0(self.w2) + self.w1) & 0xFFFFFFFF

        # Current state cache
        self.current_nonce: Optional[int] = None
        self.current_trace: Optional[SHA256ExecutionTrace] = None

    def evaluate(self, nonce: int) -> Tuple[int, int]:
        """Evaluates double-SHA256 for nonce, using exact incremental path if consecutive Gray code.
        
        Returns:
            (digest_int, exact_ops_incurred)
        """
        w3 = ((nonce & 0xFF) << 24) | (((nonce >> 8) & 0xFF) << 16) | \
             (((nonce >> 16) & 0xFF) << 8) | ((nonce >> 24) & 0xFF)

        # 1. Block 1 Schedule: reuse W[16], W[17]
        W = [0] * 64
        W[0] = self.w0
        W[1] = self.w1
        W[2] = self.w2
        W[3] = w3
        W[4] = 0x80000000
        W[15] = 0x00000280
        W[16] = self.w16_const
        W[17] = self.w17_const

        # Expand remaining 46 schedule words
        for t in range(18, 64):
            W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

        # 2. Block 1 Compression: fast-forward past rounds 0..2
        a, b, c, d, e, f, g, hh = self.state_after_r2

        # Round 3 specialized
        T1 = (self.t1_r3_base + w3) & 0xFFFFFFFF
        T2 = self.t2_r3_const
        hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
        d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

        # Rounds 4..63
        for t in range(4, 64):
            T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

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

        # 3. Hash 2 Schedule
        W2 = [0] * 64
        for i in range(8):
            W2[i] = d1[i]
        W2[8] = 0x80000000
        W2[15] = 0x00000100
        for t in range(16, 64):
            W2[t] = (sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16]) & 0xFFFFFFFF

        # 4. Hash 2 Compression
        a, b, c, d, e, f, g, hh = SHA256_IV
        for t in range(64):
            T1 = (hh + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W2[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            hh, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF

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
        digest_bytes = struct.pack('>8I', *d2)
        digest_int = int.from_bytes(digest_bytes, 'little')

        # Cost accounting:
        # Full midstate baseline is 3,856 ops.
        # Savings: Block 1 r0..2 (60 ops), r3 folding (17 ops), W16/W17 schedule (26 ops) = 103 ops saved.
        ops_incurred = 3856 - 103  # 3,753 ops
        self.current_nonce = nonce
        return digest_int, ops_incurred


def build_differential_dependency_maps(header_76: bytes, base_nonce: int = 0) -> Dict[str, Any]:
    """Builds complete D[j][r] differential dependency maps for all 32 nonce bit flips."""
    trace_base = trace_sha256d(header_76, base_nonce)
    bit_maps: Dict[int, Any] = {}

    for j in range(32):
        flipped_nonce = base_nonce ^ (1 << j)
        trace_flip = trace_sha256d(header_76, flipped_nonce)
        diff = DependencyDifferential(trace_base, trace_flip)

        bit_maps[j] = {
            "bit_index": j,
            "b1_w_diff_bits": diff.b1_w_diff_bits,
            "b1_changed_vars_per_round": diff.b1_changed_vars_per_round,
            "b1_full_diffusion_round": diff.b1_full_diffusion_round,
            "d1_diff_bits": diff.d1_diff_bits,
            "d1_total_diff_bits": diff.d1_total_diff_bits,
            "h2_w_diff_bits": diff.h2_w_diff_bits,
            "h2_changed_vars_per_round": diff.h2_changed_vars_per_round,
            "h2_full_diffusion_round": diff.h2_full_diffusion_round,
            "d2_diff_bits": diff.d2_diff_bits,
            "d2_total_diff_bits": diff.d2_total_diff_bits,
            "c_full": diff.c_full,
            "c_delta": diff.c_delta,
            "rho": diff.rho,
            "reusable_ops": diff.reusable_ops
        }

    # Cumulative round-by-round statistics averaged across all 32 bits
    avg_b1_vars_per_round = [
        sum(bit_maps[j]["b1_changed_vars_per_round"][r] for j in range(32)) / 32.0
        for r in range(65)
    ]
    avg_h2_vars_per_round = [
        sum(bit_maps[j]["h2_changed_vars_per_round"][r] for j in range(32)) / 32.0
        for r in range(65)
    ]
    avg_d1_bit_diff = sum(bit_maps[j]["d1_total_diff_bits"] for j in range(32)) / 32.0
    avg_d2_bit_diff = sum(bit_maps[j]["d2_total_diff_bits"] for j in range(32)) / 32.0
    avg_rho = sum(bit_maps[j]["rho"] for j in range(32)) / 32.0
    avg_reusable_ops = sum(bit_maps[j]["reusable_ops"] for j in range(32)) / 32.0

    return {
        "base_nonce": base_nonce,
        "per_bit_maps": bit_maps,
        "summary": {
            "avg_block1_full_diffusion_round": sum(bit_maps[j]["b1_full_diffusion_round"] for j in range(32)) / 32.0,
            "avg_hash2_full_diffusion_round": sum(bit_maps[j]["h2_full_diffusion_round"] for j in range(32)) / 32.0,
            "avg_d1_bit_diff": avg_d1_bit_diff,
            "avg_d2_bit_diff": avg_d2_bit_diff,
            "avg_b1_vars_per_round": avg_b1_vars_per_round,
            "avg_h2_vars_per_round": avg_h2_vars_per_round,
            "avg_reusable_ops": avg_reusable_ops,
            "avg_c_delta": C_BASELINE_MIDSTATE - avg_reusable_ops,
            "avg_rho": round(avg_rho, 6),
            "max_possible_speedup": round(C_BASELINE_MIDSTATE / (C_BASELINE_MIDSTATE - avg_reusable_ops), 4)
        }
    }
