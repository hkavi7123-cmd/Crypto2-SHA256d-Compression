"""Stage 14 Core: Correctness Standards and Verification Assertions."""

from enum import Enum, auto
from typing import List, Dict, Any, Tuple, Callable


class Classification(Enum):
    EXACT = auto()
    PROBABILISTIC = auto()
    HEURISTIC = auto()
    INVALID = auto()
    REPRESENTATIONAL_ONLY = auto()
    HARDWARE_PARALLELISM = auto()


class CorrectnessAuditor:
    """Verifies that an elimination filter has ZERO false negatives and measures false positives."""

    @staticmethod
    def audit_filter(
        candidates: List[int],
        filter_fn: Callable[[int], bool],  # returns True if candidate passes (is candidate solution), False if rejected
        reference_oracle_fn: Callable[[int], bool]  # returns True if candidate is genuinely PoW valid
    ) -> Dict[str, Any]:
        """Audits candidate filter against the reference oracle.
        A False Negative (FN) occurs if the reference oracle is True (valid nonce)
        but the filter returns False (rejected).
        FN > 0 immediately renders the filter INVALID!
        """
        fp = 0
        fn = 0
        tp = 0
        tn = 0

        for n in candidates:
            oracle_val = reference_oracle_fn(n)
            filter_val = filter_fn(n)

            if filter_val and not oracle_val:
                fp += 1
            elif not filter_val and oracle_val:
                fn += 1  # FATAL: Skipped a valid solution!
            elif filter_val and oracle_val:
                tp += 1
            else:
                tn += 1

        total = len(candidates)
        is_strictly_exact = (fn == 0)

        classification = (
            Classification.EXACT if is_strictly_exact
            else Classification.INVALID
        )

        return {
            "total_tested": total,
            "true_positives": tp,
            "true_negatives": tn,
            "false_positives": fp,
            "false_negatives": fn,
            "is_strictly_exact": is_strictly_exact,
            "classification": classification.name,
            "rejection_rate": tn / max(1, total),
            "survival_rate": (tp + fp) / max(1, total)
        }
