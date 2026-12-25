"""Formal metrics calculation and transformation rejection gate for ENTROPY-IR."""

from typing import Dict, Any, Optional
from enum import Enum


class CompressionClassification(str, Enum):
    COMPRESSION_DEMONSTRATED = "COMPRESSION_DEMONSTRATED"
    NO_COMPUTATIONAL_REDUCTION = "NO_COMPUTATIONAL_REDUCTION"
    OVERHEAD_DOMINATED = "OVERHEAD_DOMINATED"
    EXACTNESS_FAILURE = "EXACTNESS_FAILURE"
    INCONCLUSIVE = "INCONCLUSIVE"


def compute_compression_metrics(
    w_independent: float,
    w_shared: float,
    w_residual: float,
    w_construction: float,
    w_lookup: float,
    w_verification: float,
    w_transfer: float = 0.0,
    exact: bool = True
) -> Dict[str, Any]:
    """Computes canonical CCR and classifies the transformation.
    Applies the mandatory Rejection Rule:
    C_total = C_construction + C_lookup + C_residual + C_verification + C_transfer
    If C_total >= C_independent: reject with NO_COMPUTATIONAL_REDUCTION or OVERHEAD_DOMINATED.
    """
    total_overhead = w_construction + w_lookup + w_verification + w_transfer
    total_transformed_work = w_shared + w_residual + total_overhead

    # Avoid division by zero
    ccr = w_independent / total_transformed_work if total_transformed_work > 0 else 0.0

    if not exact:
        classification = CompressionClassification.EXACTNESS_FAILURE
    elif total_transformed_work < w_independent:
        classification = CompressionClassification.COMPRESSION_DEMONSTRATED
    elif (w_residual < w_independent) and (total_transformed_work >= w_independent):
        classification = CompressionClassification.OVERHEAD_DOMINATED
    else:
        classification = CompressionClassification.NO_COMPUTATIONAL_REDUCTION

    return {
        "independent_work": w_independent,
        "shared_work": w_shared,
        "residual_work": w_residual,
        "construction_cost": w_construction,
        "lookup_cost": w_lookup,
        "verification_cost": w_verification,
        "transfer_cost": w_transfer,
        "total_overhead": total_overhead,
        "total_work": total_transformed_work,
        "ccr": ccr,
        "exact": exact,
        "classification": classification.value
    }


def compute_marginal_cost(
    c_n: float,
    c_half_n: float,
    n: int,
    c_single: float
) -> float:
    """Computes the marginal computational cost metric mu(N):
    mu(N) = [C_total(N) - C_total(N/2)] / [(N/2) * C(1)]
    """
    if n <= 1 or c_single <= 0:
        return 1.0
    delta_c = c_n - c_half_n
    expected_isolated = (n / 2.0) * c_single
    return delta_c / expected_isolated if expected_isolated > 0 else 1.0
