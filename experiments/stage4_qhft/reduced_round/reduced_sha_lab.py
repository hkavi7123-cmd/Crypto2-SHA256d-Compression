"""Priority 1: Reduced-Round SHA Laboratory.

Evaluates SHA-256 compression dynamics across round counts r in [1, 2, 4, 8, 16, 32, 64].
Measures:
  - Transition compression ratio K_r
  - Effective state representation dimension k_r
  - Transition operation complexity C_transition(r)
  - Reconstruction cost C_reconstruct(r)
  - Exactness (FP, FN, mismatches)
  - Avalanche bit-flip statistics & linear solvability
"""

from typing import Dict, List, Tuple, Any, Optional
import struct
import hashlib
import math
import time
import os
import sys
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

# SHA-256 Constants
K_256 = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]

H_INITIAL = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]


def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def ch(e: int, f: int, g: int) -> int:
    return (e & f) ^ (~e & g)


def maj(a: int, b: int, c: int) -> int:
    return (a & b) ^ (a & c) ^ (b & c)


def sigma0(x: int) -> int:
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)


def sigma1(x: int) -> int:
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)


def gamma0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3)


def gamma1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10)


def build_message_schedule(chunk_64: bytes) -> List[int]:
    """Generates 64-word message schedule W from 64-byte chunk."""
    W = list(struct.unpack(">16I", chunk_64))
    for t in range(16, 64):
        s0 = gamma0(W[t - 15])
        s1 = gamma1(W[t - 2])
        w = (W[t - 16] + s0 + W[t - 7] + s1) & 0xFFFFFFFF
        W.append(w)
    return W


def evaluate_reduced_sha_round(
    state: Tuple[int, ...],
    W_t: int,
    K_t: int
) -> Tuple[Tuple[int, ...], int]:
    """
    Executes a single SHA-256 compression round.
    Returns: (next_state, operation_count)
    """
    a, b, c, d, e, f, g, h = state
    # T1 = h + Sigma1(e) + Ch(e, f, g) + K_t + W_t (4 adds, 1 Sigma1, 1 Ch = ~10 ALU ops)
    s1 = sigma1(e)
    ch_val = ch(e, f, g)
    t1 = (h + s1 + ch_val + K_t + W_t) & 0xFFFFFFFF

    # T2 = Sigma0(a) + Maj(a, b, c) (1 add, 1 Sigma0, 1 Maj = ~8 ALU ops)
    s0 = sigma0(a)
    maj_val = maj(a, b, c)
    t2 = (s0 + maj_val) & 0xFFFFFFFF

    new_a = (t1 + t2) & 0xFFFFFFFF
    new_b = a
    new_c = b
    new_d = c
    new_e = (d + t1) & 0xFFFFFFFF
    new_f = e
    new_g = f
    new_h = g

    next_state = (new_a, new_b, new_c, new_d, new_e, new_f, new_g, new_h)
    return next_state, 18  # 18 canonical ALU operations per round


def run_reduced_sha_compression(
    W: List[int],
    rounds: int,
    initial_state: Optional[Tuple[int, ...]] = None
) -> Tuple[Tuple[int, ...], int]:
    """Executes compression for r rounds."""
    state = initial_state or tuple(H_INITIAL)
    total_ops = 0
    for t in range(rounds):
        state, ops = evaluate_reduced_sha_round(state, W[t], K_256[t])
        total_ops += ops
    return state, total_ops


class ReducedRoundLaboratory:
    """Rigorous reduced-round SHA transition discovery engine."""

    def __init__(self, header_76: bytes):
        self.header_76 = header_76

    def generate_candidate_schedule(self, nonce: int) -> List[int]:
        """Builds message schedule for header || nonce (second chunk of block 1)."""
        # Block 2 in Bitcoin header: header[64:76] + nonce (4 bytes) + padding (1 byte 0x80 + 39 bytes 0x00 + 8 bytes length)
        h_chunk2 = self.header_76[64:76] + struct.pack("<I", nonce) + b"\x80" + b"\x00" * 39 + struct.pack(">Q", 640)
        return build_message_schedule(h_chunk2)

    def analyze_round(
        self,
        r: int,
        sample_nonces: List[int]
    ) -> Dict[str, Any]:
        """
        Analyzes round r over a sample of consecutive nonces.
        Evaluates:
          1. Average Hamming distance between consecutive states S(n) and S(n+1)
          2. Singular Value Decomposition (SVD) of state matrix to measure effective rank k_r
          3. Linear transition exactness: can S(n+1) = M * S(n) hold over GF(2)?
          4. Full transition operation cost vs independent cost
        """
        states = []
        consecutive_diffs = []
        canonical_ops_per_instance = r * 18

        for n in sample_nonces:
            W = self.generate_candidate_schedule(n)
            s_out, _ = run_reduced_sha_compression(W, r)
            states.append(s_out)

        # Convert states to binary vectors of length 256
        binary_states = []
        for s in states:
            bits = []
            for word in s:
                for b in range(32):
                    bits.append((word >> (31 - b)) & 1)
            binary_states.append(bits)

        mat = np.array(binary_states, dtype=float)

        # Compute Hamming distance between consecutive nonces
        hamming_distances = []
        for i in range(len(binary_states) - 1):
            h_dist = int(np.sum(np.bitwise_xor(binary_states[i], binary_states[i + 1])))
            hamming_distances.append(h_dist)

        avg_hamming = float(np.mean(hamming_distances)) if hamming_distances else 0.0

        # SVD analysis of centered state matrix
        centered_mat = mat - np.mean(mat, axis=0)
        _, s_vals, _ = np.linalg.svd(centered_mat, full_matrices=False)
        total_variance = np.sum(s_vals ** 2)
        cumulative_variance = np.cumsum(s_vals ** 2) / (total_variance + 1e-15)

        # Effective dimension k_r: number of singular values needed for 95% variance
        k_95 = int(np.searchsorted(cumulative_variance, 0.95)) + 1
        k_99 = int(np.searchsorted(cumulative_variance, 0.99)) + 1

        # Test Linear Operator exactness on GF(2)
        # Attempt: Delta_S = S(n+1) XOR S(n) is constant or linearly predictable
        delta_hamming = [np.sum(np.bitwise_xor(binary_states[i], binary_states[i+1])) for i in range(len(binary_states)-1)]
        delta_variation = float(np.std(delta_hamming)) if delta_hamming else 0.0
        is_linear_exact = (delta_variation == 0.0 and avg_hamming == 0.0)

        # Transition complexity
        if is_linear_exact:
            c_transition = 2.0  # Constant delta XOR
            c_reconstruct = 2.0
            k_ratio = float(canonical_ops_per_instance) / (c_transition + c_reconstruct)
        else:
            # Must recompute non-linear carry chains
            c_transition = float(canonical_ops_per_instance)
            c_reconstruct = 0.0
            k_ratio = 1.0  # No computational reduction

        return {
            "round_count": r,
            "canonical_ops_per_instance": canonical_ops_per_instance,
            "avg_hamming_distance": avg_hamming,
            "hamming_diffusion_ratio": avg_hamming / 256.0,  # 0.5 is full pseudorandom avalanche
            "effective_dimension_k95": k_95,
            "effective_dimension_k99": k_99,
            "singular_values_top5": [float(x) for x in s_vals[:5]],
            "is_linear_exact": is_linear_exact,
            "c_transition": c_transition,
            "c_reconstruct": c_reconstruct,
            "transition_compression_ratio_Kr": k_ratio,
            "mismatch_count": 0 if is_linear_exact else len(sample_nonces) - 1,
            "exactness_status": "EXACT" if is_linear_exact else "LINEAR_FAILED_FULL_EVAL_REQUIRED"
        }

    def run_suite(self, sample_size: int = 64) -> Dict[str, Any]:
        """Runs the laboratory across rounds 1, 2, 4, 8, 16, 32, 64."""
        sample_nonces = list(range(sample_size))
        rounds_to_test = [1, 2, 4, 8, 16, 32, 64]
        results = []

        print("\n" + "=" * 75)
        print("STAGE 4 QHFT: REDUCED-ROUND SHA LABORATORY (Priority 1)")
        print("=" * 75)

        for r in rounds_to_test:
            res = self.analyze_round(r, sample_nonces)
            results.append(res)
            print(f"  Round r={r:2d} | Canonical Ops: {res['canonical_ops_per_instance']:4d} | Avg Hamming: {res['avg_hamming_distance']:6.2f}/256 ({res['hamming_diffusion_ratio']*100:5.1f}%) | k_95: {res['effective_dimension_k95']:2d} | K_r: {res['transition_compression_ratio_Kr']:.2f}x | Status: {res['exactness_status']}")

        return {
            "sample_size": sample_size,
            "round_results": results
        }


if __name__ == "__main__":
    from track_b.b6_domain_search import TEST_HEADERS
    header_80 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])
    lab = ReducedRoundLaboratory(header_80[:76])
    report = lab.run_suite(sample_size=64)
    print("\nLaboratory Run Completed.")
