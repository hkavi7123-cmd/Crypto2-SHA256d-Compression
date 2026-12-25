"""Stage 14 Analysis: Quantitative Candidate Elimination Model."""

from typing import Dict, Any, List
from ..core.operation_counter import C_STAGE10_BASELINE


class CandidateEliminationAnalyzer:
    """Rigorous evaluation of the candidate elimination filter equation."""

    @staticmethod
    def calculate_gain(
        filter_cost: float,
        pass_probability: float,
        baseline_cost: float = C_STAGE10_BASELINE
    ) -> float:
        """Computes G_filter = baseline / (C_filter + p * baseline)."""
        denom = filter_cost + (pass_probability * baseline_cost)
        if denom <= 0:
            return float('inf')
        return baseline_cost / denom

    @classmethod
    def parametric_sweep(
        cls,
        filter_costs: List[float],
        pass_rates: List[float]
    ) -> List[Dict[str, Any]]:
        """Sweeps filter_cost and pass_rate across realistic and theoretical values."""
        results = []
        for c in filter_costs:
            for p in pass_rates:
                gain = cls.calculate_gain(c, p)
                results.append({
                    "filter_cost_ops": c,
                    "pass_rate": p,
                    "rejection_rate": 1.0 - p,
                    "effective_ops_per_cand": c + p * C_STAGE10_BASELINE,
                    "gain": gain,
                    "achieves_1e9": gain >= 1e9
                })
        return results
