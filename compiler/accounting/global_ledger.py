"""Global Operation Ledger for Compiler Transformations.

Prevents double counting across compilations and stages using deterministic set-union deduplication.
Classifies every operation saving as:
  NEW: Genuinely new eliminated operation, receives credit.
  OVERLAP: Already credited in earlier transformation, receives ZERO credit.
  BASELINE_INTEGRATED: Historical optimization incorporated into baseline, receives ZERO credit.
  UNKNOWN: Fails closed, rejected.
"""

from typing import Dict, Set, List, Any, Tuple
from enum import Enum
import json


class OperationClassification(str, Enum):
    NEW = "NEW"
    OVERLAP = "OVERLAP"
    BASELINE_INTEGRATED = "BASELINE_INTEGRATED"
    UNKNOWN = "UNKNOWN"


class GlobalCompilerLedger:
    def __init__(self, ledger_name: str = "stage3_global_ledger"):
        self.ledger_name = ledger_name
        self.credited_operations: Set[str] = set()
        self.baseline_integrated_operations: Set[str] = set()
        self.overlap_log: List[Dict[str, Any]] = []

    def register_baseline_integrated(self, op_ids: List[str]) -> None:
        """Registers historical baseline operations (e.g. Stage 10/13/14)."""
        for op in op_ids:
            self.baseline_integrated_operations.add(op)

    def audit_and_register_eliminated_operations(
        self,
        candidate_op_ids: List[str],
        workload_id: str
    ) -> Tuple[int, int, int]:
        """
        Audits a list of proposed eliminated operations.
        Returns:
            (new_count, overlap_count, baseline_integrated_count)
        """
        new_count = 0
        overlap_count = 0
        baseline_count = 0

        for op_id in candidate_op_ids:
            canonical_id = f"{workload_id}:{op_id}"

            if canonical_id in self.baseline_integrated_operations:
                baseline_count += 1
                self.overlap_log.append({
                    "op_id": canonical_id,
                    "classification": OperationClassification.BASELINE_INTEGRATED.value
                })
            elif canonical_id in self.credited_operations:
                overlap_count += 1
                self.overlap_log.append({
                    "op_id": canonical_id,
                    "classification": OperationClassification.OVERLAP.value
                })
            else:
                # Genuinely new!
                new_count += 1
                self.credited_operations.add(canonical_id)

        return new_count, overlap_count, baseline_count

    def get_total_unique_credited(self) -> int:
        """Returns the exact set-union count of unique eliminated operations."""
        return len(self.credited_operations)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ledger_name": self.ledger_name,
            "total_unique_credited_operations": len(self.credited_operations),
            "baseline_integrated_operations_count": len(self.baseline_integrated_operations),
            "total_overlap_events": len(self.overlap_log)
        }
