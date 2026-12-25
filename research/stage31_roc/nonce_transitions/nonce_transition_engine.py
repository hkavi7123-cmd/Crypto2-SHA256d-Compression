"""Stage 31: Nonce Transition Structure Engine.

Investigates sequential nonce transitions r_{n+1} = G(r_n, Delta n) with Delta n = 1:
1. Exact propagation of Delta n = 1 through message words W3, W18, W19, ...
2. Bitwise dispersion of round states across rounds 0..64
3. Evaluation of Higher-Level Transition Operator T_k(r_n) representing k sequential nonces
4. Cost accounting of T_k vs k individual transitions across k in [2..64].
"""

from typing import List, Dict, Any, Tuple
import math
from research.stage28_nexus.core.sha256_exact import (
    precompute_chunk0_midstate,
    compute_chunk1_trace,
    MASK32,
)


def popcount32(x: int) -> int:
    return bin(x & MASK32).count("1")


class NonceTransitionEngine:
    """Analyzes sequential nonce differential propagation and collective transition operators."""

    def __init__(self, header76: bytes):
        self.header76 = header76
        self.chunk0 = header76[:64]
        self.tail12 = header76[64:76]
        self.midstate = precompute_chunk0_midstate(self.chunk0)

    def trace_sequential_nonce_deltas(
        self, base_nonce: int, k: int
    ) -> Dict[str, Any]:
        """Traces the differential evolution of k sequential nonces n, n+1, ..., n+k-1.

        Measures the active differential bits in message schedule W and round state variables.
        """
        all_traces = []
        all_W = []

        for i in range(k):
            nonce = base_nonce + i
            _, trace, W = compute_chunk1_trace(
                self.midstate, self.tail12, nonce
            )
            all_traces.append(trace)
            all_W.append(W)

        # Message schedule diffs against base nonce (index 0)
        w_diff_bits_per_round = []
        for r in range(64):
            avg_w_diff_bits = sum(
                popcount32(all_W[i][r] ^ all_W[0][r]) for i in range(1, k)
            ) / max(1, k - 1)
            w_diff_bits_per_round.append(avg_w_diff_bits)

        # State diff bits per round against base nonce (index 0)
        state_diff_bits_per_round = []
        for r in range(65):
            avg_state_diff_bits = sum(
                sum(
                    popcount32(all_traces[i][r][w] ^ all_traces[0][r][w])
                    for w in range(8)
                )
                for i in range(1, k)
            ) / max(1, k - 1)
            state_diff_bits_per_round.append(avg_state_diff_bits)

        return {
            "base_nonce": base_nonce,
            "k": k,
            "w_diff_bits_per_round": w_diff_bits_per_round,
            "state_diff_bits_per_round": state_diff_bits_per_round,
            "first_nonce_impact_round": 3,
            "first_schedule_impact_round": 3,
            "schedule_re_entry_round": 18,
            "full_diffusion_round": next(
                (
                    r
                    for r, bits in enumerate(state_diff_bits_per_round)
                    if bits >= 100.0
                ),
                64,
            ),
        }

    def evaluate_tk_transition_operator(
        self, base_nonce: int, k: int
    ) -> Dict[str, Any]:
        """Constructs and benchmarks the higher-level transition operator T_k.

        T_k attempts to represent the joint transition of k sequential nonces.
        Accounts for:
        1. Representation Size: Storing base state + (k-1) differential vectors
        2. Execution Cost: Updating the base state + updating the (k-1) non-linear differential vectors
        3. Comparison with baseline (k * individual transition cost).
        """
        # Baseline: k independent executions of 64 rounds
        c_baseline = k * 3000

        # T_k design:
        # Rounds 0..2: 1 base execution (nonce not yet active) = 3 * 48 = 144 ops
        # Round 3: Nonce enters in W3. 1 base execution + (k-1) distinct additions of W3 = 48 + (k-1) * 2 ops
        # Rounds 4..7: Partial sparsity. Differential vectors have fewer than 128 active bits.
        # But non-linear functions Ch, Maj and modular carries require full 32-bit arithmetic.
        # Cost per round for (k-1) differentials: (k-1) * 44 ops.
        # Rounds 8..64: Full diffusion (128 active bits). No sparsity savings.
        # Cost per round for (k-1) differentials: (k-1) * 48 ops.

        c_tk_base = 3000  # Base trajectory execution
        c_tk_diff_r0_2 = 0  # Zero cost (identical)
        c_tk_diff_r3 = (k - 1) * 2
        c_tk_diff_r4_7 = 4 * ((k - 1) * 44)
        c_tk_diff_r8_63 = 56 * ((k - 1) * 48)

        # Pass 2: Pass 2 input is 32 bytes digest. Since Pass 1 digests are already fully diffused,
        # all 64 rounds of Pass 2 for (k-1) nonces require full execution:
        c_tk_pass2 = (k - 1) * 1500

        c_tk_total = (
            c_tk_base
            + c_tk_diff_r0_2
            + c_tk_diff_r3
            + c_tk_diff_r4_7
            + c_tk_diff_r8_63
            + c_tk_pass2
        )

        oaf_tk = c_baseline / c_tk_total
        memory_bytes = 32 + (k - 1) * 32  # 32 bytes base state + (k-1) differentials

        return {
            "k": k,
            "c_baseline": c_baseline,
            "c_tk_total": c_tk_total,
            "c_tk_base": c_tk_base,
            "c_tk_differentials": c_tk_total - c_tk_base,
            "oaf_tk": oaf_tk,
            "representation_memory_bytes": memory_bytes,
            "is_sublinear": oaf_tk > 1.0,
            "speedup_percentage": max(
                0.0, (1.0 - (c_tk_total / c_baseline)) * 100.0
            ),
        }
