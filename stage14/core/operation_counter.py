"""Stage 14 Core: Canonical Operation Accounting & Gain Calculator."""

from dataclasses import dataclass, asdict
from typing import Dict, Any

C_STAGE10_BASELINE = 3472
TARGET_GAIN_1E9 = 1000000000


@dataclass
class FilterOperationLedger:
    candidates_evaluated: int = 0
    candidates_rejected: int = 0
    candidates_passed: int = 0
    filter_cost_per_candidate: float = 0.0
    full_sha_cost_per_candidate: float = C_STAGE10_BASELINE
    total_filter_ops: float = 0.0
    total_sha_ops: float = 0.0
    total_work_ops: float = 0.0
    baseline_work_ops: float = 0.0
    actual_operations_saved: float = 0.0
    rejection_rate: float = 0.0
    pass_rate: float = 0.0
    reduction_factor: float = 1.0

    @classmethod
    def compute(
        cls,
        num_candidates: int,
        num_rejected: int,
        filter_cost_per_candidate: float,
        full_sha_cost: float = C_STAGE10_BASELINE
    ) -> 'FilterOperationLedger':
        assert num_candidates > 0
        num_passed = num_candidates - num_rejected
        pass_rate = num_passed / num_candidates
        rejection_rate = num_rejected / num_candidates

        total_filter_ops = num_candidates * filter_cost_per_candidate
        total_sha_ops = num_passed * full_sha_cost
        total_work = total_filter_ops + total_sha_ops

        baseline_work = num_candidates * full_sha_cost
        ops_saved = baseline_work - total_work

        reduction_factor = baseline_work / max(1e-12, total_work)

        return cls(
            candidates_evaluated=num_candidates,
            candidates_rejected=num_rejected,
            candidates_passed=num_passed,
            filter_cost_per_candidate=filter_cost_per_candidate,
            full_sha_cost_per_candidate=full_sha_cost,
            total_filter_ops=total_filter_ops,
            total_sha_ops=total_sha_ops,
            total_work_ops=total_work,
            baseline_work_ops=baseline_work,
            actual_operations_saved=ops_saved,
            rejection_rate=rejection_rate,
            pass_rate=pass_rate,
            reduction_factor=reduction_factor,
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
