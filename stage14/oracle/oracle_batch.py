"""Stage 14 Oracle: Batch Oracle Execution and Result Caching."""

from typing import List, Dict, Any, Tuple
from .oracle import Stage14Oracle, GENESIS_HEADER_76


class BatchOracle:
    """Evaluates batches of nonces using reference ground truth.
    
    Provides bulk evaluation for experiments while maintaining strict exactness.
    """

    def __init__(self, oracle: Stage14Oracle = None):
        self.oracle = oracle or Stage14Oracle(GENESIS_HEADER_76)

    def evaluate_batch_pow(
        self,
        nonces: List[int],
        target_int: int
    ) -> List[Tuple[int, bool, int]]:
        """Evaluates (nonce, is_valid, digest_int) for a batch of nonces."""
        results = []
        for n in nonces:
            is_valid, digest_int, _ = self.oracle.validator.evaluate_pow(n, target_int)
            results.append((n, is_valid, digest_int))
        return results

    def find_all_solutions(
        self,
        nonces: List[int],
        target_int: int
    ) -> List[int]:
        """Returns all nonces in the given list that satisfy PoW <= target_int."""
        solutions = []
        for n in nonces:
            if self.oracle.evaluate_pow_reference(n, target_int):
                solutions.append(n)
        return solutions

    def compute_ground_truth_pass_rate(
        self,
        nonces: List[int],
        target_int: int
    ) -> float:
        """Returns the exact empirical pass rate of nonces under target_int."""
        if not nonces:
            return 0.0
        solutions = self.find_all_solutions(nonces, target_int)
        return len(solutions) / len(nonces)
