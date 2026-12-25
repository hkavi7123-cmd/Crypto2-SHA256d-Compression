"""Track 01: Nonce Lattice Candidate Elimination Filter."""

from typing import List, Dict, Any, Callable, Tuple
from ..core.operation_counter import FilterOperationLedger, C_STAGE10_BASELINE
from ..core.correctness import Classification


class LatticeFilter:
    """Evaluates whether lattice cosets or residue classes can be rejected as a group.
    
    A lattice filter F(L) evaluates a structural property of coset L.
    If F(L) == False, all candidates in L are pruned.
    If F(L) == True, candidates in L must be evaluated.
    
    Zero False Negatives Requirement:
    If ANY candidate n in L satisfies PoW(n) <= Target, F(L) MUST be True.
    """

    def __init__(self, filter_name: str, cost_per_candidate: float = 1.0):
        self.filter_name = filter_name
        self.cost_per_candidate = cost_per_candidate

    def run_lattice_pruning(
        self,
        candidate_blocks: List[List[int]],
        pruning_predicate: Callable[[List[int]], bool],  # returns True to keep, False to eliminate
        ground_truth_pow_fn: Callable[[int], bool]
    ) -> Dict[str, Any]:
        """Runs candidate elimination across partitioned blocks of candidates."""
        total_candidates = sum(len(b) for b in candidate_blocks)
        eliminated_candidates = 0
        retained_candidates = 0
        false_negatives = 0
        true_solutions_found = 0
        blocks_pruned = 0
        total_blocks = len(candidate_blocks)

        for block in candidate_blocks:
            keep_block = pruning_predicate(block)

            # Check ground truth for all candidates in the block
            block_solutions = [n for n in block if ground_truth_pow_fn(n)]
            num_sols = len(block_solutions)
            true_solutions_found += num_sols

            if not keep_block:
                # We pruned this block!
                blocks_pruned += 1
                eliminated_candidates += len(block)
                if num_sols > 0:
                    # FATAL: Pruned a block containing a valid PoW solution!
                    false_negatives += num_sols
            else:
                retained_candidates += len(block)

        is_exact = (false_negatives == 0)
        classification = (
            Classification.EXACT.name if is_exact
            else Classification.INVALID.name
        )

        ledger = FilterOperationLedger.compute(
            num_candidates=total_candidates,
            num_rejected=eliminated_candidates,
            filter_cost_per_candidate=self.cost_per_candidate,
            full_sha_cost=C_STAGE10_BASELINE
        )

        return {
            "filter_name": self.filter_name,
            "total_blocks": total_blocks,
            "blocks_pruned": blocks_pruned,
            "total_candidates": total_candidates,
            "candidates_eliminated": eliminated_candidates,
            "candidates_retained": retained_candidates,
            "false_negatives": false_negatives,
            "is_exact": is_exact,
            "classification": classification,
            "ledger": ledger.to_dict()
        }
