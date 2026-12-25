"""Track 04: Bit-Level Target Constraints and Leading-Zero Filters."""

from typing import List, Dict, Any, Tuple
from .target_constraints import TargetConstraints


class TargetBitFilter:
    """Analyzes bit-level constraints required by target difficulties."""

    @staticmethod
    def count_leading_zero_bits_required(target_int: int) -> int:
        """Counts how many leading bits must be zero in the 256-bit integer."""
        # 256-bit integer
        binary_str = f"{target_int:0256b}"
        lz = 0
        for b in binary_str:
            if b == '0':
                lz += 1
            else:
                break
        return lz

    @classmethod
    def check_leading_zeros(cls, value_int: int, required_zeros: int) -> bool:
        """Returns True if value_int has at least required_zeros leading zeros in 256-bit representation."""
        binary_str = f"{value_int:0256b}"
        actual_zeros = 0
        for b in binary_str:
            if b == '0':
                actual_zeros += 1
            else:
                break
        return actual_zeros >= required_zeros
