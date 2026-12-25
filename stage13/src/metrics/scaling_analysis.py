"""Stage 13: Scaling Analysis and Asymptotic Bounds.

Analyzes empirical scaling data across N in {16, 256, 1024, 4096, 65536}.
Strictly separates measured exact values from mathematical projections.
"""

from typing import List, Dict, Any, Tuple
import math


class ScalingAnalyzer:
    """Evaluates asymptotic scaling behavior and fits affine cost models."""

    @staticmethod
    def fit_affine_cost_model(n_values: List[int], total_costs: List[float]) -> Dict[str, float]:
        """Fits C(N) = C_setup + N * C_marginal using ordinary least squares."""
        assert len(n_values) == len(total_costs) and len(n_values) >= 2
        k = len(n_values)
        sum_x = sum(n_values)
        sum_y = sum(total_costs)
        sum_xx = sum(x * x for x in n_values)
        sum_xy = sum(x * y for x, y in zip(n_values, total_costs))

        denom = (k * sum_xx - sum_x * sum_x)
        if abs(denom) < 1e-12:
            slope = 0.0
            intercept = sum_y / k
        else:
            slope = (k * sum_xy - sum_x * sum_y) / denom
            intercept = (sum_y - slope * sum_x) / k

        return {
            "C_setup": max(0.0, intercept),
            "C_marginal": max(0.0, slope),
            "asymptotic_gain": 3472.0 / max(1e-9, slope) if slope > 0 else float('inf')
        }

    @staticmethod
    def assess_1e9_feasibility(c_marginal: float) -> Dict[str, Any]:
        """Assesses whether an exact 10^9x reduction is mathematically possible.
        To reach 10^9x, the marginal cost per candidate C_marginal must satisfy:
        C_marginal <= 3472 / 10^9 = 3.472e-6 operations/candidate!
        """
        target_ops = 3472.0 / 1e9
        is_feasible = c_marginal <= target_ops
        gap = c_marginal / max(1e-15, target_ops)

        return {
            "target_marginal_ops": target_ops,
            "measured_marginal_ops": c_marginal,
            "can_reach_1e9": is_feasible,
            "gap_factor": gap,
            "verdict": "FEASIBLE" if is_feasible else "PROVABLY_OBSTRUCTED",
            "proof_note": (
                f"As N -> inf, Amortized cost -> C_marginal = {c_marginal:.2f} ops. "
                f"Asymptotic gain is strictly bounded by 3472 / {c_marginal:.2f} = {3472.0/max(1e-9, c_marginal):.4f}x. "
                f"Cannot reach 10^9x unless C_marginal <= {target_ops:.2e} ops."
            )
        }
