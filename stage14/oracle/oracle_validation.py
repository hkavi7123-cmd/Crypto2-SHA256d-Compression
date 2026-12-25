"""Stage 14 Oracle: Audit & Validation Framework."""

from typing import List, Callable, Dict, Any
from .oracle import Stage14Oracle
from ..core.correctness import CorrectnessAuditor, Classification


def validate_filter_against_oracle(
    oracle: Stage14Oracle,
    candidates: List[int],
    target_int: int,
    filter_fn: Callable[[int], bool]
) -> Dict[str, Any]:
    """Validates filter_fn against the oracle.
    
    filter_fn(n) returns True if n is kept as candidate solution, False if eliminated/skipped.
    oracle(n) returns True if n is genuine PoW solution.
    
    A False Negative is FATAL (valid solution rejected).
    """
    def ref_oracle(n: int) -> bool:
        return oracle.evaluate_pow_reference(n, target_int)

    audit_result = CorrectnessAuditor.audit_filter(
        candidates=candidates,
        filter_fn=filter_fn,
        reference_oracle_fn=ref_oracle
    )

    return audit_result
