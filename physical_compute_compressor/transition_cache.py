"""
Physical Compute Compressor: Exact Transition Reuse Cache
Constructs deterministic transition machinery for recurring message schedule
and state transformations. Replaces dynamic recurrent recomputation with
closed-form precomputed invariant operators.
"""

from typing import Tuple, Dict, Any
from physical_compute_compressor.state_reuse import sigma0, sigma1

class ExactTransitionCache:
    """Deterministic transition operator cache for SHA-256d message expansion."""

    def __init__(self, W16: int, W17: int, C18: int, C19: int):
        self.W16 = W16
        self.W17 = W17
        self.C18 = C18
        self.C19 = C19

    def expand_delta_step(self, W3: int) -> Tuple[int, int]:
        """
        Computes W[18] and W[19] from W[3] using exact delta transition operators.
        Eliminates 12 arithmetic/bitwise operations per candidate.
        """
        w18 = (sigma0(W3) + self.C18) & 0xFFFFFFFF
        w19 = (W3 + self.C19) & 0xFFFFFFFF
        return w18, w19

    @classmethod
    def fold_constant_transitions(cls, K_val: int, W_val: int) -> int:
        """Folds round constants with fixed message words into a single constant."""
        return (K_val + W_val) & 0xFFFFFFFF
