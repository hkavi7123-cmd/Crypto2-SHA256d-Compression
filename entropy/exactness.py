"""Generic exactness and correctness verification framework for ENTROPY-IR."""

from typing import Any, Callable, Dict, List, Optional
import math


class ExactnessValidator:
    """Verifies that transformed candidate evaluation produces bit-for-bit identical outputs."""
    def __init__(
        self,
        domain_type: str = "INTEGER",
        float_atol: float = 1e-12,
        float_rtol: float = 1e-12
    ):
        self.domain_type = domain_type
        self.float_atol = float_atol
        self.float_rtol = float_rtol
        self.trials = 0
        self.fp = 0
        self.fn = 0
        self.mismatches = 0
        self.reconstruction_errors = 0

    def verify_pair(
        self,
        reference_val: Any,
        candidate_val: Any,
        is_predicate: bool = False
    ) -> bool:
        """Compares a single reference vs candidate output under declared domain policy."""
        self.trials += 1

        if is_predicate:
            ref_bool = bool(reference_val)
            cand_bool = bool(candidate_val)
            if cand_bool and not ref_bool:
                self.fp += 1
                return False
            if not cand_bool and ref_bool:
                self.fn += 1
                return False
            return True

        # Numerical comparison
        if self.domain_type == "INTEGER":
            match = (reference_val == candidate_val)
        elif self.domain_type == "FLOAT":
            if isinstance(reference_val, (int, float)) and isinstance(candidate_val, (int, float)):
                match = math.isclose(reference_val, candidate_val, rel_tol=self.float_rtol, abs_tol=self.float_atol)
            else:
                match = (reference_val == candidate_val)
        else:
            match = (reference_val == candidate_val)

        if not match:
            self.mismatches += 1
            return False
        return True

    def is_exact(self) -> bool:
        """Returns True if and only if zero errors, false positives, or false negatives occurred."""
        return (
            self.fp == 0 and
            self.fn == 0 and
            self.mismatches == 0 and
            self.reconstruction_errors == 0
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "domain_type": self.domain_type,
            "verification_policy": "BITWISE_EXACT" if self.domain_type == "INTEGER" else f"TOLERANCE(atol={self.float_atol})",
            "trials_evaluated": self.trials,
            "fp": self.fp,
            "fn": self.fn,
            "mismatches": self.mismatches,
            "reconstruction_errors": self.reconstruction_errors,
            "exactness_preserved": self.is_exact()
        }
