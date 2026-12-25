"""NEXUS Residual: Multi-Coordinate Residual Engine.

Implements exact coordinate representations:
- Layer A: XOR Coordinates (z = s_i ^ s_base)
- Layer B: Modular Differences (z = (s_i - s_base) mod 2^32)
- Layer C: Rotational Differences (z = s_i ^ ROTL(s_base, k))
- Layer D: Carry Coordinates (C(x, y) = x+y - (x^y))
- Layer E: Transition Coordinates (Delta_i = S_(i+1) - S_i)

Guarantees bit-for-bit exact reconstruction Psi(B, r_i) == S_i.
"""

from typing import List, Tuple, Dict, Any
from research.stage28_nexus.core.sha256_exact import MASK32, rotl, rotr


class ResidualEngine:
    """Extracts, transforms, and reconstructs multi-layer exact residuals."""

    @staticmethod
    def extract_residual_xor(base_state: List[int], target_state: List[int]) -> Tuple[List[int], int]:
        """Layer A: XOR coordinate residual. Returns (residual_coords, ops_charged)."""
        coords = [a ^ b for a, b in zip(target_state, base_state)]
        ops = len(base_state) # 1 XOR per word
        return coords, ops

    @staticmethod
    def reconstruct_from_xor(base_state: List[int], residual_coords: List[int]) -> Tuple[List[int], int]:
        """Reconstructs state: target = base ^ residual."""
        state = [b ^ r for b, r in zip(base_state, residual_coords)]
        ops = len(base_state)
        return state, ops

    @staticmethod
    def extract_residual_modular(base_state: List[int], target_state: List[int]) -> Tuple[List[int], int]:
        """Layer B: Modular difference residual. Returns (residual_coords, ops_charged)."""
        coords = [(t - b) & MASK32 for t, b in zip(target_state, base_state)]
        ops = len(base_state) # 1 subtraction per word
        return coords, ops

    @staticmethod
    def reconstruct_from_modular(base_state: List[int], residual_coords: List[int]) -> Tuple[List[int], int]:
        """Reconstructs state: target = (base + residual) mod 2^32."""
        state = [(b + r) & MASK32 for b, r in zip(base_state, residual_coords)]
        ops = len(base_state)
        return state, ops

    @staticmethod
    def extract_residual_rotational(base_state: List[int], target_state: List[int], k: int = 7) -> Tuple[List[int], int]:
        """Layer C: Rotational difference residual: z = target ^ ROTL(base, k)."""
        coords = [t ^ rotl(b, k) for t, b in zip(target_state, base_state)]
        ops = len(base_state) * 2 # 1 rotl + 1 xor per word
        return coords, ops

    @staticmethod
    def reconstruct_from_rotational(base_state: List[int], residual_coords: List[int], k: int = 7) -> Tuple[List[int], int]:
        """Reconstructs state: target = residual ^ ROTL(base, k)."""
        state = [r ^ rotl(b, k) for r, b in zip(residual_coords, base_state)]
        ops = len(base_state) * 2
        return state, ops

    @staticmethod
    def extract_residual_transition(state_prev: List[int], state_curr: List[int]) -> Tuple[List[int], int]:
        """Layer E: Transition coordinates Delta_i = S_curr - S_prev."""
        coords = [(c - p) & MASK32 for c, p in zip(state_curr, state_prev)]
        ops = len(state_curr)
        return coords, ops

    @staticmethod
    def reconstruct_from_transition(state_prev: List[int], delta_coords: List[int]) -> Tuple[List[int], int]:
        """Reconstructs state: S_curr = S_prev + Delta_i."""
        state = [(p + d) & MASK32 for p, d in zip(state_prev, delta_coords)]
        ops = len(state_prev)
        return state, ops
