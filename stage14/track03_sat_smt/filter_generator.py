"""Track 03: Systematic Filter Generator for SAT/SMT Predicates."""

from typing import List, Dict, Any, Callable
from .sat_filter import SATFilter
from .smt_filter import SMTFilter


class FilterGenerator:
    """Generates candidate necessary condition filters for evaluation."""

    @staticmethod
    def get_pass_all_filter() -> SATFilter:
        """Baseline trivial filter: never rejects any candidate. Cost = 0 ops."""
        return SATFilter(
            name="trivial_pass_all",
            predicate_fn=lambda n: True,
            cost_ops=0.0
        )

    @staticmethod
    def get_heuristic_lsb_filter() -> SATFilter:
        """Heuristic filter: only keeps even nonces. Cost = 1 bitwise operation."""
        return SATFilter(
            name="heuristic_lsb_filter",
            predicate_fn=lambda n: (n & 1) == 0,
            cost_ops=1.0
        )

    @staticmethod
    def get_heuristic_range_filter() -> SMTFilter:
        """Heuristic filter: rejects nonces with MSB set. Cost = 1 comparison operation."""
        return SMTFilter(
            name="heuristic_range_filter",
            predicate_fn=lambda n: n < 0x80000000,
            cost_ops=1.0
        )
