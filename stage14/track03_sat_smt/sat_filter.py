"""Track 03: SAT-Derived Candidate Elimination Filter."""

from typing import List, Dict, Any, Callable
from ..core.operation_counter import FilterOperationLedger, C_STAGE10_BASELINE
from ..core.correctness import Classification


class SATFilter:
    """Evaluates candidate nonces using a cheap SAT-derived necessary predicate Q(n).
    
    If Q(n) is False, n is guaranteed to be invalid and pruned.
    If Q(n) is True, n must be fully evaluated with SHA-256d.
    
    Zero False Negatives:
    PoW(n) <= Target ==> Q(n) must be True.
    """

    def __init__(self, name: str, predicate_fn: Callable[[int], bool], cost_ops: float):
        self.name = name
        self.predicate_fn = predicate_fn
        self.cost_ops = cost_ops

    def evaluate_filter(
        self,
        candidates: List[int],
        ground_truth_fn: Callable[[int], bool]
    ) -> Dict[str, Any]:
        """Evaluates filter on candidate list and checks against ground truth."""
        total = len(candidates)
        rejected = 0
        passed = 0
        false_negatives = 0
        true_solutions = 0

        for n in candidates:
            oracle_valid = ground_truth_fn(n)
            if oracle_valid:
                true_solutions += 1

            filter_passed = self.predicate_fn(n)
            if filter_passed:
                passed += 1
            else:
                rejected += 1
                if oracle_valid:
                    false_negatives += 1  # FATAL ERROR

        is_exact = (false_negatives == 0)
        classification = (
            Classification.EXACT.name if is_exact
            else Classification.INVALID.name
        )

        ledger = FilterOperationLedger.compute(
            num_candidates=total,
            num_rejected=rejected,
            filter_cost_per_candidate=self.cost_ops,
            full_sha_cost=C_STAGE10_BASELINE
        )

        return {
            "filter_name": self.name,
            "total_candidates": total,
            "candidates_rejected": rejected,
            "candidates_passed": passed,
            "false_negatives": false_negatives,
            "true_solutions": true_solutions,
            "is_exact": is_exact,
            "classification": classification,
            "ledger": ledger.to_dict()
        }
