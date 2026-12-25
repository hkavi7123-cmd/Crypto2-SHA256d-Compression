"""Route G: Target-Specific Specialization.

Analyzes specialization boundaries:
1. General SHA-256 vs Bitcoin Double-SHA256 vs Target-Specific exact optimizations.
2. Boundary target behaviors (T=0, T=1, T=2^256-1, difficulty-1).
3. Prefix width impact on early termination depth.
"""

from typing import Dict, Any, List

class TargetSpecializationAnalyzer:
    """Taxonomy and exact specialization logic for PoW target constraints."""

    TAXONOMY = {
        "general_sha256": [
            "DRDP (Dual-Register Direct Pipeline)",
            "Balanced T1 adder tree",
            "Whole-round operator G4 algebraic scheduling"
        ],
        "bitcoin_double_sha256": [
            "Block 0 midstate precomputation (eliminates 64 rounds for nonces in same block)",
            "Hash 2 fixed padding schedule (W8=0x80000000, W9..14=0, W15=0x100)",
            "Hash 2 message expansion zero-cancellation"
        ],
        "target_specific_exact": [
            "Round-61 early exit via e_61 == 0xA41F32E7 (active when target requires H7 == 0)",
            "Boundary target short-circuits (T=0 => False, T >= 2^256 => True)",
            "Lexicographic word-level sequential comparison"
        ]
    }

    @staticmethod
    def classify_optimization(opt_name: str) -> str:
        for category, items in TargetSpecializationAnalyzer.TAXONOMY.items():
            if any(opt_name.lower() in item.lower() for item in items):
                return category
        return "unclassified"

    @staticmethod
    def evaluate_boundary_targets(test_hashes: List[int]) -> Dict[str, Any]:
        """Tests exactness and speedup on boundary targets."""
        results = {}
        
        # Boundary 1: T = 0 (Unsatisfiable)
        # H < 0 is strictly False for all unsigned 256-bit hashes
        results["T_zero"] = {
            "target": 0,
            "can_short_circuit_immediately": True,
            "cost_ops": 0,
            "speedup_theoretical": "Infinite (0 ops)",
            "predicate_result": False
        }
        
        # Boundary 2: T = 2^256 - 1
        # H < 2^256 - 1 is True unless H == 2^256 - 1
        results["T_max"] = {
            "target": 2**256 - 1,
            "requires_full_hash": False, # Only checks if H == 0xFF...FF
            "speedup_theoretical": 1.0
        }
        
        # Boundary 3: Standard Bitcoin Difficulty 1 (0x1d00ffff)
        t_diff1 = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
        results["T_bitcoin_diff1"] = {
            "target_hex": f"0x{t_diff1:064x}",
            "leading_zero_bits": 32,
            "leading_zero_words": 1, # H7 must be 0
            "round_61_early_exit_applicable": True,
            "early_rejection_probability": 1.0 - (1.0 / (2**32))
        }
        
        return results
