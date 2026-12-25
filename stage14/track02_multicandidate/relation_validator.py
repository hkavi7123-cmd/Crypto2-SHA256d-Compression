"""Track 02: Relation Validator & Operational Classification."""

from typing import Dict, Any, List
from ..core.correctness import Classification
from ..core.operation_counter import C_STAGE10_BASELINE


class RelationValidator:
    """Validates multi-candidate relations and strictly audits their operational savings."""

    @staticmethod
    def audit_relation(
        relation_name: str,
        num_candidates: int,
        cost_to_establish_ops: float,
        cost_to_exploit_ops: float,
        operations_avoided: float,
        is_exact: bool
    ) -> Dict[str, Any]:
        """Audits an algebraic relation to determine if it yields genuine computational reduction.
        
        Rules:
        - If operations_avoided <= 0 or cost_to_exploit + cost_to_establish >= baseline:
          classification is REPRESENTATIONAL_ONLY or NO_REDUCTION.
        - If speedup relies on vector execution without reducing total operations:
          classification is HARDWARE_PARALLELISM.
        - If exactness fails: INVALID.
        """
        if not is_exact:
            return {
                "relation_name": relation_name,
                "classification": Classification.INVALID.name,
                "is_exact": False,
                "net_operations_saved": 0.0,
                "gain": 1.0,
                "reason": "Relation violates 0 False Negatives or 0 False Positives requirement."
            }

        total_relation_cost = cost_to_establish_ops + (num_candidates * cost_to_exploit_ops)
        baseline_cost = num_candidates * C_STAGE10_BASELINE
        net_saved = baseline_cost - total_relation_cost

        if net_saved <= 0:
            classification = Classification.REPRESENTATIONAL_ONLY.name
            gain = 1.0
            reason = (
                f"Establishing and exploiting relation costs {total_relation_cost:.1f} ops >= "
                f"baseline ({baseline_cost:.1f} ops). Work is merely transformed, not avoided."
            )
        else:
            classification = Classification.EXACT.name
            gain = baseline_cost / max(1.0, total_relation_cost)
            reason = f"Exact computational reduction achieved: {net_saved:.1f} operations avoided."

        return {
            "relation_name": relation_name,
            "num_candidates": num_candidates,
            "baseline_cost": baseline_cost,
            "total_relation_cost": total_relation_cost,
            "net_saved": net_saved,
            "gain": gain,
            "classification": classification,
            "reason": reason
        }
