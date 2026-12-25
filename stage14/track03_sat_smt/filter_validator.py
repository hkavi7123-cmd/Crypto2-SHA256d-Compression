"""Track 03: SAT/SMT Filter Validator."""

from typing import List, Dict, Any, Callable
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from .sat_filter import SATFilter


class FilterValidator:
    """Rigorous audit framework for SAT/SMT-derived filters."""

    def __init__(self, oracle: Stage14Oracle = None):
        self.oracle = oracle or Stage14Oracle(GENESIS_HEADER_76)

    def validate_filter(
        self,
        filter_instance: SATFilter,
        candidates: List[int],
        target_int: int
    ) -> Dict[str, Any]:
        """Validates filter against the reference oracle."""
        ground_truth_fn = lambda n: self.oracle.evaluate_pow_reference(n, target_int)
        return filter_instance.evaluate_filter(candidates, ground_truth_fn)
