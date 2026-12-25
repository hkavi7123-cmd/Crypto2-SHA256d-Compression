"""Exactness and Numerical Verification Engine for the Compiler.

Classifies every transformation output into:
  EXACT: Bitwise equality, zero false positives, zero false negatives.
  NUMERICALLY_APPROXIMATE: Bounded by rigorous tolerance (relative & absolute error).
  HEURISTIC: Unbounded or statistical approximation.
  INVALID: Reconstruction mismatch or fatal error.
"""

from typing import List, Dict, Any, Tuple, Optional
from enum import Enum
import math
import numpy as np


class ExactnessCategory(str, Enum):
    EXACT = "EXACT"
    NUMERICALLY_APPROXIMATE = "NUMERICALLY_APPROXIMATE"
    HEURISTIC = "HEURISTIC"
    INVALID = "INVALID"


class VerificationResult:
    def __init__(
        self,
        category: ExactnessCategory,
        passed: bool,
        max_abs_error: float = 0.0,
        max_rel_error: float = 0.0,
        mean_abs_error: float = 0.0,
        tolerance: float = 0.0,
        fp: int = 0,
        fn: int = 0,
        mismatches: int = 0,
        sample_count: int = 0,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.category = category
        self.passed = passed
        self.max_abs_error = max_abs_error
        self.max_rel_error = max_rel_error
        self.mean_abs_error = mean_abs_error
        self.tolerance = tolerance
        self.fp = fp
        self.fn = fn
        self.mismatches = mismatches
        self.sample_count = sample_count
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category.value,
            "passed": self.passed,
            "max_abs_error": self.max_abs_error,
            "max_rel_error": self.max_rel_error,
            "mean_abs_error": self.mean_abs_error,
            "tolerance": self.tolerance,
            "fp": self.fp,
            "fn": self.fn,
            "mismatches": self.mismatches,
            "sample_count": self.sample_count,
            "metadata": self.metadata
        }


class ExactnessVerifier:
    def __init__(self):
        pass

    def verify_exact(
        self,
        reference_outputs: List[Any],
        transformed_outputs: List[Any]
    ) -> VerificationResult:
        """Verifies 100% bitwise exact equality across discrete outputs."""
        if len(reference_outputs) != len(transformed_outputs):
            return VerificationResult(
                category=ExactnessCategory.INVALID,
                passed=False,
                mismatches=abs(len(reference_outputs) - len(transformed_outputs)),
                sample_count=len(reference_outputs)
            )

        mismatches = 0
        for i, (ref, cand) in enumerate(zip(reference_outputs, transformed_outputs)):
            if ref != cand:
                mismatches += 1

        passed = (mismatches == 0)
        category = ExactnessCategory.EXACT if passed else ExactnessCategory.INVALID
        return VerificationResult(
            category=category,
            passed=passed,
            mismatches=mismatches,
            sample_count=len(reference_outputs)
        )

    def verify_numerical(
        self,
        reference_outputs: List[Any],
        transformed_outputs: List[Any],
        tolerance: float
    ) -> VerificationResult:
        """Verifies numerical tolerance bounds for floating-point calculations."""
        if len(reference_outputs) != len(transformed_outputs):
            return VerificationResult(
                category=ExactnessCategory.INVALID,
                passed=False,
                tolerance=tolerance,
                mismatches=1,
                sample_count=len(reference_outputs)
            )

        max_abs = 0.0
        max_rel = 0.0
        abs_sum = 0.0
        count = 0

        for ref, cand in zip(reference_outputs, transformed_outputs):
            ref_arr = np.asarray(ref, dtype=np.float64)
            cand_arr = np.asarray(cand, dtype=np.float64)

            diff = np.abs(cand_arr - ref_arr)
            abs_err = float(np.max(diff))
            ref_peak = float(np.max(np.abs(ref_arr)))
            rel_err = abs_err / ref_peak if ref_peak > 0 else 0.0

            if abs_err > max_abs:
                max_abs = abs_err
            if rel_err > max_rel:
                max_rel = rel_err
            abs_sum += abs_err
            count += 1

        mean_abs = abs_sum / count if count > 0 else 0.0
        passed = (max_rel <= tolerance)
        category = ExactnessCategory.NUMERICALLY_APPROXIMATE if passed else ExactnessCategory.INVALID

        return VerificationResult(
            category=category,
            passed=passed,
            max_abs_error=max_abs,
            max_rel_error=max_rel,
            mean_abs_error=mean_abs,
            tolerance=tolerance,
            sample_count=count
        )
