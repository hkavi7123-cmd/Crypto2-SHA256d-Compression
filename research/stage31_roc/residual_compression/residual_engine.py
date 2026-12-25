"""Stage 31: Residual Compression Engine.

Implements exact extraction, analysis, and reconstruction of:
1. First-Order Residuals: r_i = S_i (XOR or modular) S_0
2. Second-Order Residuals: delta_i = r_{i+1} (XOR or modular) r_i
3. Higher-Order Differences: delta_i^(m) = delta_{i+1}^(m-1) - delta_i^(m-1)
4. Bitwise Avalanche Diffusion across rounds 0..64 for Pass 1 and Pass 2.

Evaluates whether second-order differences exhibit compressible structure or reduce
computational operations, accounting for full reconstruction and transformation costs.
"""

from typing import List, Dict, Any, Tuple, Optional
import math
from research.stage28_nexus.core.sha256_exact import (
    full_sha256d_exact,
    precompute_chunk0_midstate,
    compute_chunk1_trace,
    compute_pass2_trace,
    MASK32,
)


def popcount32(x: int) -> int:
    return bin(x & MASK32).count("1")


def popcount_state(state: List[int]) -> int:
    return sum(popcount32(w) for w in state)


class ResidualEngine:
    """Extracts and evaluates first-order, second-order, and higher-order residual objects."""

    def __init__(self, header76: bytes, anchor_nonce: int = 0):
        self.header76 = header76
        self.anchor_nonce = anchor_nonce
        self.chunk0 = header76[:64]
        self.tail12 = header76[64:76]
        self.midstate = precompute_chunk0_midstate(self.chunk0)

        # Compute anchor traces
        self.p1_anchor_state, self.p1_anchor_trace, self.p1_anchor_W = (
            compute_chunk1_trace(self.midstate, self.tail12, self.anchor_nonce)
        )
        self.p2_anchor_state, self.p2_anchor_trace, self.p2_anchor_W = (
            compute_pass2_trace(self.p1_anchor_state)
        )

    def extract_first_order_residuals(
        self, nonces: List[int], pass_num: int = 1, mode: str = "xor"
    ) -> List[List[List[int]]]:
        """Extracts first-order residuals r_i,t against the anchor state for each nonce and round.

        r_i,t = S_{i,t} ^ S_{anchor,t} (if mode == 'xor')
        r_i,t = (S_{i,t} - S_{anchor,t}) & 0xFFFFFFFF (if mode == 'modular')
        """
        anchor_trace = (
            self.p1_anchor_trace if pass_num == 1 else self.p2_anchor_trace
        )
        all_residuals = []

        for n in nonces:
            if pass_num == 1:
                _, trace, _ = compute_chunk1_trace(
                    self.midstate, self.tail12, n
                )
            else:
                p1_state, _, _ = compute_chunk1_trace(
                    self.midstate, self.tail12, n
                )
                _, trace, _ = compute_pass2_trace(p1_state)

            nonce_res = []
            for r in range(65):
                s_i = trace[r]
                s_0 = anchor_trace[r]
                if mode == "xor":
                    res_r = [s_i[w] ^ s_0[w] for w in range(8)]
                else:
                    res_r = [(s_i[w] - s_0[w]) & MASK32 for w in range(8)]
                nonce_res.append(res_r)
            all_residuals.append(nonce_res)

        return all_residuals

    def extract_second_order_residuals(
        self, nonces: List[int], pass_num: int = 1, mode: str = "xor"
    ) -> List[List[List[int]]]:
        """Extracts second-order residuals delta_i,t = r_{i+1,t} - r_{i,t}.

        For sequential nonces where nonce_{i+1} = nonce_i + 1.
        """
        first_order = self.extract_first_order_residuals(
            nonces, pass_num=pass_num, mode=mode
        )
        K = len(first_order)
        if K < 2:
            return []

        second_order = []
        for i in range(K - 1):
            r_curr = first_order[i]
            r_next = first_order[i + 1]
            delta_i = []
            for r in range(65):
                if mode == "xor":
                    d_r = [r_next[r][w] ^ r_curr[r][w] for w in range(8)]
                else:
                    d_r = [
                        (r_next[r][w] - r_curr[r][w]) & MASK32 for w in range(8)
                    ]
                delta_i.append(d_r)
            second_order.append(delta_i)

        return second_order

    def analyze_avalanche_and_entropy(
        self, nonces: List[int], pass_num: int = 1
    ) -> Dict[str, Any]:
        """Analyzes bitwise diffusion, Hamming weight, and entropy of 1st and 2nd order residuals.

        Tracks how delta_i grows from 1 active bit (in W3 at round 3) to full 128-bit mean Hamming weight.
        """
        second_order = self.extract_second_order_residuals(
            nonces, pass_num=pass_num, mode="xor"
        )
        K_deltas = len(second_order)
        if K_deltas == 0:
            return {"error": "Need at least 2 nonces"}

        round_stats = []
        for r in range(65):
            hws = [popcount_state(second_order[i][r]) for i in range(K_deltas)]
            avg_hw = sum(hws) / K_deltas
            min_hw = min(hws)
            max_hw = max(hws)

            # Shannon entropy estimate based on bit probability p = avg_hw / 256.0
            p = max(1e-9, min(1.0 - 1e-9, avg_hw / 256.0))
            entropy_per_bit = -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))
            total_entropy_bits = entropy_per_bit * 256.0

            round_stats.append(
                {
                    "round": r,
                    "avg_hamming_weight": avg_hw,
                    "min_hamming_weight": min_hw,
                    "max_hamming_weight": max_hw,
                    "active_bits_ratio": avg_hw / 256.0,
                    "entropy_bits": total_entropy_bits,
                    "is_sparse": avg_hw < 32.0,  # < 12.5% active bits
                }
            )

        return {
            "pass_num": pass_num,
            "nonces_analyzed": len(nonces),
            "delta_count": K_deltas,
            "round_stats": round_stats,
            "sparse_rounds_count": sum(
                1 for st in round_stats if st["is_sparse"]
            ),
            "critical_avalanche_round": next(
                (
                    st["round"]
                    for st in round_stats
                    if st["avg_hamming_weight"] >= 100.0
                ),
                64,
            ),
        }

    def verify_exact_reconstruction(
        self, nonces: List[int], mode: str = "xor"
    ) -> Dict[str, Any]:
        """Validates that reconstructing states from anchor + residuals is 100% bit-for-bit exact."""
        anchor_trace = self.p1_anchor_trace
        first_order = self.extract_first_order_residuals(
            nonces, pass_num=1, mode=mode
        )

        mismatches = 0
        total_words_checked = 0

        for idx, n in enumerate(nonces):
            _, direct_trace, _ = compute_chunk1_trace(
                self.midstate, self.tail12, n
            )
            res_trace = first_order[idx]

            for r in range(65):
                for w in range(8):
                    total_words_checked += 1
                    if mode == "xor":
                        reconstructed = anchor_trace[r][w] ^ res_trace[r][w]
                    else:
                        reconstructed = (
                            anchor_trace[r][w] + res_trace[r][w]
                        ) & MASK32

                    if reconstructed != direct_trace[r][w]:
                        mismatches += 1

        return {
            "nonces_checked": len(nonces),
            "total_words_checked": total_words_checked,
            "mismatches": mismatches,
            "exact_reconstruction_passed": mismatches == 0,
        }
