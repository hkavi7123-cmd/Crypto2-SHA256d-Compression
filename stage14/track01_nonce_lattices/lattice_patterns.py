"""Track 01: Algebraic Pattern & Invariant Analysis on Nonce Lattices."""

from typing import List, Dict, Any, Tuple
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..core.sha256_reference import sha256_block_compression, SHA256_IV


class LatticePatternAnalyzer:
    """Analyzes intermediate states and final digests across candidate lattices.
    
    Searches for:
    - Invariant bits across lattice elements
    - Reduced entropy in intermediate compression rounds
    - Bounds on output MSW (Most Significant Word) for candidate lattices
    """

    def __init__(self, oracle: Stage14Oracle = None):
        self.oracle = oracle or Stage14Oracle(GENESIS_HEADER_76)

    def analyze_digest_msw_distribution(
        self,
        nonces: List[int]
    ) -> Dict[str, Any]:
        """Analyzes the distribution of the final digest MSW (d2[7]) across nonces."""
        if not nonces:
            return {"count": 0}

        msw_list = []
        for n in nonces:
            h_int = self.oracle.evaluate_hash_int_reference(n)
            # In little-endian, the highest 32 bits correspond to (h_int >> 224)
            msw = (h_int >> 224) & 0xFFFFFFFF
            msw_list.append(msw)

        min_msw = min(msw_list)
        max_msw = max(msw_list)

        # Check for constant bits in msw
        all_ones = 0xFFFFFFFF
        all_zeros = 0
        for msw in msw_list:
            all_ones &= msw
            all_zeros |= msw

        constant_1_bits = all_ones
        constant_0_bits = (~all_zeros) & 0xFFFFFFFF

        return {
            "count": len(nonces),
            "min_msw": hex(min_msw),
            "max_msw": hex(max_msw),
            "constant_1_bits": hex(constant_1_bits),
            "constant_0_bits": hex(constant_0_bits),
            "has_invariant_bits": (constant_1_bits != 0) or (constant_0_bits != 0)
        }

    def evaluate_residue_class_invariance(
        self,
        modulus: int,
        residue: int,
        count: int
    ) -> Dict[str, Any]:
        """Evaluates whether n = residue (mod modulus) produces any non-random property in hash output."""
        nonces = [(residue + k * modulus) & 0xFFFFFFFF for k in range(count)]
        return self.analyze_digest_msw_distribution(nonces)

    def check_collective_elimination_condition(
        self,
        nonces: List[int],
        target_int: int
    ) -> Tuple[bool, int]:
        """Tests whether an entire set of nonces can be collectively eliminated.
        
        Returns:
            (can_safely_eliminate, solution_count)
            can_safely_eliminate is TRUE if and only if solution_count == 0.
        """
        solutions = 0
        for n in nonces:
            if self.oracle.evaluate_pow_reference(n, target_int):
                solutions += 1

        can_safely_eliminate = (solutions == 0)
        return can_safely_eliminate, solutions
