"""Stage 13: Experiment 2 — Exact Partial Evaluation Over Nonce Blocks.

Evaluates blocks of size 2^k for k in {1..16}.
Constructs executable residual function F_{n_0}(x) = SHA256d(H || (n_0 + x)).
Verifies 0 FP / 0 FN against the reference oracle.
"""

from typing import List, Dict, Any
import time
from ..partial_eval.interval_specializer import IntervalSpecializer
from ..baseline.baseline_sha256d import GENESIS_HEADER_76


class ExperimentPartialEvalRunner:
    """Runs Experiment 2 across k in {1..16}."""

    def __init__(self, header_76: bytes = GENESIS_HEADER_76):
        self.specializer = IntervalSpecializer(header_76)

    def run_all(self, k_values: List[int] = None, n0: int = 0) -> Dict[str, Any]:
        if k_values is None:
            k_values = list(range(1, 17))

        results = {}
        for k in k_values:
            t0 = time.perf_counter()
            res = self.specializer.evaluate_block(n0=n0, k=k)
            t_elapsed = time.perf_counter() - t0
            res["wall_clock_time_s"] = t_elapsed
            results[f"k_{k}"] = res

        return results
