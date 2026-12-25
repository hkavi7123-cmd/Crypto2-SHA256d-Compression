"""Track 02: Differential Relations & Characteristic Analysis."""

from typing import List, Dict, Any, Tuple
from .state_relations import MultiCandidateStateTracker


class DifferentialRelationAnalyzer:
    """Analyzes differential characteristics across nonces."""

    def __init__(self, state_tracker: MultiCandidateStateTracker = None):
        self.tracker = state_tracker or MultiCandidateStateTracker()

    def analyze_differential_diffusion(
        self,
        nonce1: int,
        nonce2: int
    ) -> Dict[str, Any]:
        """Measures the exact round at which differences become full-entropy."""
        diffs = self.tracker.compute_pairwise_differences(nonce1, nonce2)

        # Track first round where Hamming weight >= 12 (high diffusion)
        first_diff_round = -1
        full_diffusion_round = -1

        for d in diffs:
            r = d["round"]
            hw = max(d["hamming_weight_a"], d["hamming_weight_e"])
            if hw > 0 and first_diff_round == -1:
                first_diff_round = r
            if hw >= 12 and full_diffusion_round == -1:
                full_diffusion_round = r

        return {
            "nonce1": hex(nonce1),
            "nonce2": hex(nonce2),
            "input_diff": hex(nonce1 ^ nonce2),
            "first_difference_round": first_diff_round,
            "full_diffusion_round": full_diffusion_round,
            "round_diffs_sample": diffs[:10]  # First 10 rounds
        }

    def test_reusable_differential_trails(
        self,
        candidate_pairs: List[Tuple[int, int]]
    ) -> Dict[str, Any]:
        """Tests whether any fixed input difference delta produces an invariant output difference."""
        invariant_rounds_found = 0
        total_pairs = len(candidate_pairs)

        for n1, n2 in candidate_pairs:
            diffs = self.tracker.compute_pairwise_differences(n1, n2)
            # Check round 63 difference
            r63_hw = diffs[63]["hamming_weight_a"]
            if r63_hw == 0:
                invariant_rounds_found += 1

        return {
            "total_pairs_tested": total_pairs,
            "invariant_trails_at_round63": invariant_rounds_found,
            "has_reusable_differential_trail": (invariant_rounds_found > 0)
        }
