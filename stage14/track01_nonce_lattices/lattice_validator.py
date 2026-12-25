"""Track 01: Nonce Lattice Filter Validator."""

from typing import List, Dict, Any, Callable
from .lattice_filter import LatticeFilter
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76


class LatticeValidator:
    """Rigorous correctness validator for non-sequential candidate elimination structures."""

    def __init__(self, oracle: Stage14Oracle = None):
        self.oracle = oracle or Stage14Oracle(GENESIS_HEADER_76)

    def validate_lattice_filter(
        self,
        filter_name: str,
        blocks: List[List[int]],
        pruning_fn: Callable[[List[int]], bool],
        target_int: int,
        filter_cost_per_candidate: float = 0.5
    ) -> Dict[str, Any]:
        """Validates that a lattice pruning predicate incurs ZERO false negatives."""
        l_filter = LatticeFilter(filter_name, cost_per_candidate=filter_cost_per_candidate)
        pow_fn = lambda n: self.oracle.evaluate_pow_reference(n, target_int)

        result = l_filter.run_lattice_pruning(
            candidate_blocks=blocks,
            pruning_predicate=pruning_fn,
            ground_truth_pow_fn=pow_fn
        )

        return result
