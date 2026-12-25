"""Combined Audit: Canonical Operation Accounting & Reconciliation Ledger.

Provides rigorous, primitive-by-primitive operation accounting reconciling
Stage 10, Stage 13, and Stage 14 reductions against the corrected 3,472-operation baseline.
Exposes all overlaps, double counting, and establishes the exact combined operation count.
"""

from dataclasses import dataclass, asdict
from typing import Dict, Any, List

# Established Baselines
C_BASELINE_NAIVE = 5144       # Textbook unoptimized double-SHA256
C_BASELINE_MIDSTATE = 3856    # Block 0 midstate precomputed once
C_BASELINE_CORRECTED = 3472   # Validated Stage 10 single-candidate baseline

# Naive Unreconciled Claims
C_STAGE10_SINGLE = 3472       # 3856 - 384
C_STAGE10_NAIVE_SUB = 3088    # Fallacy: 3472 - 384 (double-counting Stage 10 savings)
C_STAGE13_BEST = 3367         # 3472 - 105 (Block partial eval over 2^16 nonces)
C_STAGE14_BEST = 3376         # 3472 - 96 (Hash 2 Round-60 early abort vs 64 rounds)


@dataclass
class OverlapAuditReport:
    baseline_ops: int
    stage10_claimed_saved: int
    stage13_claimed_saved: int
    stage14_claimed_saved: int
    naive_sum_saved: int
    naive_subtracted_cost: int
    naive_multiplied_gain: float
    double_counted_ops: int
    genuine_stage13_additional_ops: int
    genuine_stage14_additional_ops: int
    total_genuine_saved: int
    actual_effective_ops: int
    actual_combined_gain_vs_3472: float
    actual_combined_gain_vs_midstate: float
    actual_combined_gain_vs_naive: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def compute_combined_ledger() -> OverlapAuditReport:
    """Computes the exact mathematical reconciliation of combined savings."""
    # 1. Naive additive calculation (fallacy)
    # Stage 10 claimed: 384 ops
    # Stage 13 claimed: 105 ops
    # Stage 14 claimed: 96 ops
    naive_sum_saved = 384 + 105 + 96  # 585 ops
    naive_sub_cost = C_BASELINE_CORRECTED - naive_sum_saved  # 2,887 ops

    # Naive multiplicative gain
    # G = 1.1106 * 1.0312 * 1.0284 = 1.1778x
    naive_mult_gain = 1.1106 * 1.0312 * 1.0284

    # 2. Disentanglement & Overlap Identification:
    # A. Stage 10 double-counting:
    # 384 ops were already removed from 3856 to create the 3472 baseline.
    # Applying them again to 3472 is an erroneous 384 ops double count.
    double_count_stage10 = 384

    # B. Stage 14 vs Stage 10 early exit overlap:
    # Stage 10's 3472 baseline ALREADY included Hash 2 Round 61 early exit (75 ops).
    # Stage 14 early aborts at Round 60 (96 ops).
    # The genuine additional savings of Stage 14 is: 96 - 75 = 21 ops.
    # Double-counted overlap: 75 ops.
    double_count_stage14 = 75
    genuine_stage14_ops = 96 - 75  # 21 ops

    # C. Stage 13 genuine contribution:
    # Stage 13 block partial evaluation (over 2^16 nonces) folds schedule words W18, W19
    # and shares batch setup beyond single-candidate Route F.
    # Genuine additional savings beyond 3472: 105 ops.
    genuine_stage13_ops = 105

    # Total double counted operations:
    total_double_counted = double_count_stage10 + double_count_stage14  # 459 ops

    # Genuine non-overlapping operations eliminated from 3,472 baseline:
    total_genuine_saved = genuine_stage13_ops + genuine_stage14_ops  # 126 ops

    # Actual effective operations:
    actual_effective_ops = C_BASELINE_CORRECTED - total_genuine_saved  # 3,346 ops

    # Actual speedups:
    gain_vs_3472 = C_BASELINE_CORRECTED / actual_effective_ops  # 1.03766x
    gain_vs_midstate = C_BASELINE_MIDSTATE / actual_effective_ops  # 1.15242x
    gain_vs_naive = C_BASELINE_NAIVE / actual_effective_ops  # 1.53736x

    return OverlapAuditReport(
        baseline_ops=C_BASELINE_CORRECTED,
        stage10_claimed_saved=384,
        stage13_claimed_saved=105,
        stage14_claimed_saved=96,
        naive_sum_saved=naive_sum_saved,
        naive_subtracted_cost=naive_sub_cost,
        naive_multiplied_gain=naive_mult_gain,
        double_counted_ops=total_double_counted,
        genuine_stage13_additional_ops=genuine_stage13_ops,
        genuine_stage14_additional_ops=genuine_stage14_ops,
        total_genuine_saved=total_genuine_saved,
        actual_effective_ops=actual_effective_ops,
        actual_combined_gain_vs_3472=gain_vs_3472,
        actual_combined_gain_vs_midstate=gain_vs_midstate,
        actual_combined_gain_vs_naive=gain_vs_naive
    )
