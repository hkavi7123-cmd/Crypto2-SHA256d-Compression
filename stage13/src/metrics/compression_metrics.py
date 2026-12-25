"""Stage 13: Compression and Sharing Metrics."""

from typing import Dict, Any


def calculate_compression_metrics(
    independent_ops: int,
    shared_ops: int,
    candidate_count: int
) -> Dict[str, Any]:
    """Calculates exact graph compression and redundancy metrics."""
    assert candidate_count > 0
    ops_saved = independent_ops - shared_ops
    compression_ratio = independent_ops / max(1, shared_ops)
    sharing_percentage = (ops_saved / max(1, independent_ops)) * 100.0
    amortized_ops = shared_ops / candidate_count

    return {
        "candidate_count": candidate_count,
        "independent_ops": independent_ops,
        "shared_ops": shared_ops,
        "ops_saved": ops_saved,
        "compression_ratio": compression_ratio,
        "sharing_percentage": sharing_percentage,
        "amortized_ops_per_candidate": amortized_ops,
    }
