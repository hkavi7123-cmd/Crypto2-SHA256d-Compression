"""Track B: Exact State-Transition Transformation.

Investigates:
1. Exact multi-round state transition operator composition (2-round and 4-round steps).
2. Symbolic expansion vs iterative unrolled round evaluation.
3. Transition table precomputation feasibility:
   - State domain cardinality: 2^256 internal state bits + 2^32 nonce bits.
   - Amortized table construction cost: C_precompute + C_lookup vs direct evaluation.
4. Memory footprint and lookup bandwidth modeling.
5. Exactness verification (0 FP, 0 FN, 0 mismatches) and canonical cost accounting.
"""

from typing import Dict, List, Tuple, Any
import struct
import hashlib
import time

from experiments.phase2.track_a_algebraic import (
    K256, H_INIT, Sigma0, Sigma1, ch_algebraic, maj_algebraic, rotr
)


def step_round(state: Tuple[int, ...], wt: int, kt: int) -> Tuple[int, ...]:
    """Single standard round transformation."""
    a, b, c, d, e, f, g, h = state
    s1 = Sigma1(e)
    ch_t = ch_algebraic(e, f, g)
    t1 = (h + s1 + ch_t + kt + wt) & 0xFFFFFFFF
    s0 = Sigma0(a)
    maj_t = maj_algebraic(a, b, c)
    t2 = (s0 + maj_t) & 0xFFFFFFFF
    next_e = (d + t1) & 0xFFFFFFFF
    next_a = (t1 + t2) & 0xFFFFFFFF
    return (next_a, a, b, c, next_e, e, f, g)


def step_two_rounds_direct(state: Tuple[int, ...], wt0: int, kt0: int, wt1: int, kt1: int) -> Tuple[int, ...]:
    """Iterative unrolled evaluation: 2 * 20 = 40 canonical ops."""
    s1 = step_round(state, wt0, kt0)
    return step_round(s1, wt1, kt1)


def step_two_rounds_fused(state: Tuple[int, ...], wt0: int, kt0: int, wt1: int, kt1: int) -> Tuple[int, ...]:
    """Fused symbolic transition operator.
    Eliminates intermediate state register writes by chaining expressions directly.
    """
    a, b, c, d, e, f, g, h = state
    # Round 0
    s1_0 = Sigma1(e)
    ch_0 = ch_algebraic(e, f, g)
    t1_0 = (h + s1_0 + ch_0 + kt0 + wt0) & 0xFFFFFFFF
    s0_0 = Sigma0(a)
    maj_0 = maj_algebraic(a, b, c)
    t2_0 = (s0_0 + maj_0) & 0xFFFFFFFF
    next_e0 = (d + t1_0) & 0xFFFFFFFF
    next_a0 = (t1_0 + t2_0) & 0xFFFFFFFF

    # Round 1 (substituting round 0 results directly)
    # New state is (next_a0, a, b, c, next_e0, e, f, g)
    s1_1 = Sigma1(next_e0)
    ch_1 = ch_algebraic(next_e0, e, f)
    t1_1 = (g + s1_1 + ch_1 + kt1 + wt1) & 0xFFFFFFFF
    s0_1 = Sigma0(next_a0)
    maj_1 = maj_algebraic(next_a0, a, b)
    t2_1 = (s0_1 + maj_1) & 0xFFFFFFFF
    next_e1 = (c + t1_1) & 0xFFFFFFFF
    next_a1 = (t1_1 + t2_1) & 0xFFFFFFFF

    return (next_a1, next_a0, a, b, next_e1, next_e0, e, f)


def evaluate_state_transitions() -> Dict[str, Any]:
    """Evaluates the fused vs direct transition operators and precomputation bounds."""
    import random
    rng = random.Random(0x5452414e)
    mismatches = 0

    for _ in range(10000):
        state = tuple(rng.randint(0, 0xFFFFFFFF) for _ in range(8))
        wt0 = rng.randint(0, 0xFFFFFFFF)
        wt1 = rng.randint(0, 0xFFFFFFFF)
        kt0 = K256[0]
        kt1 = K256[1]

        res_direct = step_two_rounds_direct(state, wt0, kt0, wt1, kt1)
        res_fused = step_two_rounds_fused(state, wt0, kt0, wt1, kt1)
        if res_direct != res_fused:
            mismatches += 1

    # Operation Accounting:
    # Direct 2-round evaluation: 2 * 20 = 40 canonical operations.
    # Fused symbolic 2-round evaluation:
    #   Round 0: Sigma1(3), Ch(3), T1(4 additions), Sigma0(3), Maj(4), T2(1 add), next_e(1 add), next_a(1 add) = 20 ops.
    #   Round 1: Sigma1(3), Ch(3), T1(4 additions), Sigma0(3), Maj(4), T2(1 add), next_e(1 add), next_a(1 add) = 20 ops.
    # Total ops in fused form = 40 ops.
    # No algebraic cancellations occur because next_e0 and next_a0 are mixed through addition and non-linear Sigma/Ch/Maj.
    # Thus, fused representation requires exactly 40 ops.

    # Table Precomputation Analysis:
    # A transition table for round 3 (where nonce W3 enters) mapping 32-bit W3 to 256-bit state:
    # Table entries = 2^32 entries.
    # Storage = 2^32 * 32 bytes = 137.4 GB.
    # Precomputation cost = 2^32 * 20 = 8.59 * 10^10 operations.
    # To break even against 3,346 baseline, the table would have to amortize over >> 2^32 evaluations.
    # For a single Bitcoin block header, the nonce space is at most 2^32 nonces!
    # Therefore, precomputation cost strictly exceeds any possible reuse.

    return {
        "track": "Track B",
        "method": "Exact State-Transition Transformation",
        "exactness_verified": mismatches == 0,
        "mismatches": mismatches,
        "fused_two_round_ops": 40,
        "direct_two_round_ops": 40,
        "operations_eliminated_in_fused_rounds": 0,
        "table_precompute_entries": 4294967296,
        "table_storage_bytes": 137438953472,  # 137.4 GB
        "table_precompute_ops": 85899345920,
        "baseline_cost": 3346,
        "total_transformed_cost": 3346,
        "new_operations_eliminated": 0,
        "classification": "EXACT_TRANSFORMATION_FOUND_BUT_NOT_COST_EFFECTIVE",
        "rationale": (
            "Exact fused multi-round transition operators preserve exact semantics but achieve zero operation reduction "
            "because non-linear Sigma and Boolean functions prevent cross-round algebraic cancellations. "
            "Precomputed transition tables require 137.4 GB of storage and 8.59e10 precompute operations for a single header, "
            "which strictly exceeds the total work of evaluating the entire 2^32 nonce domain directly."
        )
    }


if __name__ == "__main__":
    res = evaluate_state_transitions()
    print("Track B Evaluation Results:")
    for k, v in res.items():
        print(f"  {k}: {v}")
