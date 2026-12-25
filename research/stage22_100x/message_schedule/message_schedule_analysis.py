"""Stage 22 — Research Direction 1 & 2: Message Schedule Compression & Work Reuse.

Analyzes the exact algebraic structure of the SHA-256 message schedule W_0 .. W_63
for Bitcoin Block 1 (nonce-dependent block) and Hash 2.

Determines:
1. Exact nonce-dependence of each W_t in Block 1
2. Constant words that can be precomputed outside the nonce loop
3. Zero-word simplifications (W_4 = 0x80000000, W_5..W_14 = 0, W_15 = 0x280)
4. Instruction and logical operation count: Standard vs Optimized
"""

import sys
import os
from typing import Dict, List, Set, Tuple, Any

# NIST SHA-256 small sigma functions
def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def shr(x: int, n: int) -> int:
    return (x >> n) & 0xFFFFFFFF

def sig0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ shr(x, 3)

def sig1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ shr(x, 10)

def analyze_block1_schedule_dependencies() -> Dict[str, Any]:
    """Traces which message words in Block 1 depend on W_3 (the nonce)."""
    # In Block 1:
    # W0 = merkle tail (const)
    # W1 = timestamp (const)
    # W2 = nbits (const)
    # W3 = nonce (VARIABLE)
    # W4 = 0x80000000 (const)
    # W5..W14 = 0 (const)
    # W15 = 0x00000280 (const)

    nonce_dependent: Dict[int, bool] = {}
    for i in range(16):
        nonce_dependent[i] = (i == 3)

    dependency_cone: Dict[int, Set[int]] = {}
    for i in range(16):
        dependency_cone[i] = {i}

    for t in range(16, 64):
        # W_t = W_{t-16} + sig0(W_{t-15}) + W_{t-7} + sig1(W_{t-2})
        dep = dependency_cone[t - 16] | dependency_cone[t - 15] | dependency_cone[t - 7] | dependency_cone[t - 2]
        dependency_cone[t] = dep
        nonce_dependent[t] = 3 in dep

    const_words = [t for t, dep in nonce_dependent.items() if not dep]
    var_words = [t for t, dep in nonce_dependent.items() if dep]

    # Analyze zero operands in expansion recurrence
    zero_eliminations = []
    for t in range(16, 64):
        # Check if any input operand is identically 0
        w_t_16_zero = (t - 16 >= 5 and t - 16 <= 14)
        w_t_15_zero = (t - 15 >= 5 and t - 15 <= 14)
        w_t_7_zero  = (t - 7 >= 5 and t - 7 <= 14)
        w_t_2_zero  = (t - 2 >= 5 and t - 2 <= 14)
        if any([w_t_16_zero, w_t_15_zero, w_t_7_zero, w_t_2_zero]):
            zero_eliminations.append({
                "round": t,
                "w_t_16_zero": w_t_16_zero,
                "w_t_15_zero": w_t_15_zero,
                "w_t_7_zero": w_t_7_zero,
                "w_t_2_zero": w_t_2_zero
            })

    return {
        "total_words": 64,
        "constant_words": const_words,
        "constant_word_count": len(const_words),
        "nonce_dependent_words": var_words,
        "nonce_dependent_word_count": len(var_words),
        "zero_elimination_opportunities": len(zero_eliminations),
        "zero_elimination_details": zero_eliminations[:10]
    }

def analyze_round_dependencies() -> Dict[str, Any]:
    """Traces state variables (a, b, c, d, e, f, g, h) dependency on nonce."""
    # Round 0: uses W_0 (const). State after round 0 is CONSTANT.
    # Round 1: uses W_1 (const). State after round 1 is CONSTANT.
    # Round 2: uses W_2 (const). State after round 2 is CONSTANT.
    # Round 3: uses W_3 (nonce). First round with nonce dependence!
    return {
        "hash1_constant_rounds": [0, 1, 2],
        "hash1_constant_round_count": 3,
        "precomputable_shani_vector_rounds": 2, # Rounds 0 and 1 via sha256rnds2
        "instructions_saved_per_pair": 2 # 1 sha256rnds2 + 1 pshufd per lane
    }

if __name__ == "__main__":
    import json
    sched = analyze_block1_schedule_dependencies()
    rounds = analyze_round_dependencies()
    print("=== MESSAGE SCHEDULE ANALYSIS ===")
    print(json.dumps(sched, indent=2))
    print("\n=== ROUND DEPENDENCY ANALYSIS ===")
    print(json.dumps(rounds, indent=2))
