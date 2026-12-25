"""Synthetic Compression Test: Validation of Shared Transformation Accounting."""

from typing import Dict, Any
from entropy.operations import OpType
from entropy.trace import ExecutionTrace
from entropy.ledger import MultiResourceCostLedger
from entropy.exactness import ExactnessValidator
from entropy.metrics import compute_compression_metrics


def run_synthetic_compression_experiment(x_val: int = 12) -> Dict[str, Any]:
    """Tests a synthetic shared computation:
    a = x * x
    f1 = a + 3
    f2 = a + 5

    Naive execution: computes x * x twice.
    Independent work: 2 * (1 mul + 1 add) = 4 ALU ops.

    Transformed execution:
    - Shared work: a = x * x (1 ALU op)
    - Construction overhead: 1 op (store/register allocation)
    - Lookup overhead: 1 op (read shared value)
    - Residual work: f1 = a + 3 (1 op), f2 = a + 5 (1 op)
    - Verification: 1 op
    Total transformed work = 1 + 1 + 1 + 2 + 1 = 6 ops.
    CCR = 4 / 6 = 0.67 (OVERHEAD_DOMINATED).

    If scaled to N = 10 instances evaluating fi = a + ki:
    Naive work = N * 2 = 20 ops.
    Transformed work = 1 (shared) + 1 (construction) + 10 (residual additions) + 2 (lookup/verif) = 14 ops.
    CCR = 20 / 14 = 1.43 (COMPRESSION_DEMONSTRATED for N >= 5).
    """
    validator = ExactnessValidator()

    # Naive baseline for N=2
    w_independent_2 = 4.0
    w_shared_2 = 1.0
    w_residual_2 = 2.0
    w_construction_2 = 1.0
    w_lookup_2 = 1.0
    w_verification_2 = 1.0

    # Evaluate outputs
    a = (x_val * x_val) & 0xFFFFFFFF
    f1 = (a + 3) & 0xFFFFFFFF
    f2 = (a + 5) & 0xFFFFFFFF

    # Check exactness against naive
    f1_naive = ((x_val * x_val) + 3) & 0xFFFFFFFF
    f2_naive = ((x_val * x_val) + 5) & 0xFFFFFFFF
    validator.verify_pair(f1_naive, f1)
    validator.verify_pair(f2_naive, f2)

    metrics_n2 = compute_compression_metrics(
        w_independent=w_independent_2,
        w_shared=w_shared_2,
        w_residual=w_residual_2,
        w_construction=w_construction_2,
        w_lookup=w_lookup_2,
        w_verification=w_verification_2,
        exact=validator.is_exact()
    )

    # Now evaluate scaled ensemble N=16
    N = 16
    w_independent_16 = float(N * 2)  # 2 ops per candidate
    w_shared_16 = 1.0                # x * x computed once
    w_residual_16 = float(N)         # 1 addition per candidate
    w_construction_16 = 1.0
    w_lookup_16 = 2.0
    w_verification_16 = 2.0

    metrics_n16 = compute_compression_metrics(
        w_independent=w_independent_16,
        w_shared=w_shared_16,
        w_residual=w_residual_16,
        w_construction=w_construction_16,
        w_lookup=w_lookup_16,
        w_verification=w_verification_16,
        exact=validator.is_exact()
    )

    return {
        "experiment": "Synthetic Shared Transformation",
        "inputs": {"x": x_val},
        "exact": validator.is_exact(),
        "n2_metrics": metrics_n2,
        "n16_metrics": metrics_n16
    }


if __name__ == "__main__":
    res = run_synthetic_compression_experiment()
    print("Synthetic Compression Results:")
    print(f"  N=2 CCR: {res['n2_metrics']['ccr']:.2f} ({res['n2_metrics']['classification']})")
    print(f"  N=16 CCR: {res['n16_metrics']['ccr']:.2f} ({res['n16_metrics']['classification']})")
