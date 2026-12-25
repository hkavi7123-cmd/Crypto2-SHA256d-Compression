"""Stage 14 Analysis: Scaling Behavior Across Candidate Domains."""

from typing import List, Dict, Any
from ..core.operation_counter import C_STAGE10_BASELINE, FilterOperationLedger


class ScalingAnalyzer:
    """Analyzes candidate elimination scaling across domain sizes: 2^8 to 2^32."""

    @staticmethod
    def analyze_domain_scaling(
        domain_sizes: List[int],
        filter_cost: float,
        rejection_rate: float
    ) -> List[Dict[str, Any]]:
        """Calculates operations and gain across different domain sizes."""
        scaling_points = []
        for n in domain_sizes:
            rejected = int(n * rejection_rate)
            ledger = FilterOperationLedger.compute(
                num_candidates=n,
                num_rejected=rejected,
                filter_cost_per_candidate=filter_cost,
                full_sha_cost=C_STAGE10_BASELINE
            )
            scaling_points.append({
                "domain_size": n,
                "candidates_rejected": rejected,
                "candidates_passed": ledger.candidates_passed,
                "total_work_ops": ledger.total_work_ops,
                "baseline_work_ops": ledger.baseline_work_ops,
                "ops_per_candidate": ledger.total_work_ops / n,
                "reduction_factor": ledger.reduction_factor
            })
        return scaling_points

    @classmethod
    def evaluate_1e9_feasibility(cls) -> Dict[str, Any]:
        """Calculates requirements to achieve 10^9x reduction."""
        # Baseline = 3472 ops. Target = 3472 / 10^9 = 3.472e-6 ops / candidate.
        # total_cost = C_filter + p * 3472 <= 3.472e-6
        # Therefore:
        # 1. C_filter must be < 3.472e-6 ops! (Less than 1 operation per 288,000 nonces)
        # 2. p must be < 10^-9 (rejection rate >= 99.9999999%)
        return {
            "target_reduction": 1e9,
            "target_ops_per_candidate": 3472.0 / 1e9,
            "max_tolerable_filter_cost_ops": 3.472e-6,
            "max_tolerable_pass_rate": 1e-9,
            "is_feasible_with_sublinear_filter": False,
            "structural_barrier": (
                "Any candidate test inspecting even 1 bit of nonce requires at least 1 boolean operation "
                "(1 op/candidate), setting a hard floor of ops/candidate >= 1.0. A 10^9x reduction "
                "requires average cost of 3.472e-6 ops/cand, which is physically impossible without "
                "evaluating an entire block of 288,000 nonces in 1 single CPU operation."
            )
        }
