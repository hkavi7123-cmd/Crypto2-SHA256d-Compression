"""STAGE 40 - TRACK 3: Target Predicate & Meet-in-the-Middle Algebraic Analysis.
Investigates:
1. Necessary condition on Hash 2 output: H_7^(2) = 0 <=> h_64 = 0xa41f32e7.
2. Backward degrees of freedom: Can round 64 be inverted backwards without knowing a_64..g_64?
3. Early round rejection: Does any sub-round predicate exist at round r < 60 with FP = 0, FN = 0?
"""

import numpy as np
import json

def test_backward_degrees_of_freedom():
    """Calculates the exact information-theoretic and algebraic degrees of freedom for backward stepping."""
    known_bits_target = 32  # h_64 is constrained
    total_state_bits = 256  # 8 words * 32 bits
    unknown_state_bits_round64 = total_state_bits - known_bits_target # 224 bits

    # In order to compute step 64 -> 63:
    # We need: a_64, b_64, c_64, d_64, e_64, f_64, g_64, h_64
    # Because T1 = h_63 + Sigma1(e_63) + Ch(e_63, f_63, g_63) + K_63 + W_63
    # and a_64 = T1 + T2, b_64 = a_63, c_64 = b_63, d_64 = c_63, e_64 = d_63 + T1, f_64 = e_63, g_64 = f_63, h_64 = g_63.
    # Notice: h_64 = g_63 = f_62 = e_61.
    # Therefore, knowing h_64 only tells us ONE word of state at round 61: e_61 = 0xa41f32e7!

    # Can e_61 = 0xa41f32e7 be checked before round 61?
    # No, because e_61 depends on d_60 + T_1,60, which depends on all preceding rounds 0..60.

    # What is the probability that e_61 = 0xa41f32e7 for a random candidate?
    prob_match = 1.0 / (2**32)

    return {
        "known_bits_round64": known_bits_target,
        "unknown_bits_round64": unknown_state_bits_round64,
        "backward_branching_factor": f"2^{unknown_state_bits_round64}",
        "earliest_deterministic_check_round": 61,
        "filter_efficiency": {
            "rounds_saved_if_checked_at_r61": 64 - 61,
            "max_possible_theoretical_speedup": 64 / 61 # 1.049x for Hash 2 only
        }
    }

if __name__ == "__main__":
    res = test_backward_degrees_of_freedom()
    print("Track 3 - Target Predicate & Backward Degrees of Freedom:")
    print(json.dumps(res, indent=2))
