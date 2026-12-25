"""Track 04: Filter Validator for Target Constraints."""

from typing import List, Dict, Any, Callable
from .filter_composer import CascadedTargetPipeline
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76


class TargetFilterValidator:
    """Validates target-specific early abort filters against reference oracle."""

    def __init__(self, oracle: Stage14Oracle = None):
        self.oracle = oracle or Stage14Oracle(GENESIS_HEADER_76)

    def validate_cascaded_pipeline(
        self,
        candidates: List[int],
        target_int: int
    ) -> Dict[str, Any]:
        """Audits CascadedTargetPipeline on given candidate list."""
        pipeline = CascadedTargetPipeline(self.oracle.header_76, target_int)
        return pipeline.evaluate_domain(candidates)
