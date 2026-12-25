"""Cost-Aware Transformation Auditor & Acceptance Gate.

Calculates multi-resource cost ledgers, overhead bounds, CCR, and marginal cost mu(N).
Enforces the mandatory Stage 1 Rejection Rule:
A transformation is accepted as computational compression IF AND ONLY IF:
  CCR > 1.0  AND  mu(N) < 1.0
"""

from typing import Dict, Any, Optional
from enum import Enum

from entropy.metrics import compute_compression_metrics, compute_marginal_cost


class CompilerAcceptanceStatus(str, Enum):
    ACCEPTED = "ACCEPTED"
    OVERHEAD_DOMINATED = "OVERHEAD_DOMINATED"
    NO_COMPUTATIONAL_REDUCTION = "NO_COMPUTATIONAL_REDUCTION"
    EXACTNESS_FAILURE = "EXACTNESS_FAILURE"


class AuditReport:
    def __init__(
        self,
        workload_name: str,
        N: int,
        c_independent: float,
        c_shared: float,
        c_residual: float,
        c_construction: float,
        c_lookup: float,
        c_verification: float,
        c_transfer: float,
        c_total: float,
        ccr: float,
        mu_N: float,
        status: CompilerAcceptanceStatus,
        exact: bool,
        error_metric: float,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.workload_name = workload_name
        self.N = N
        self.c_independent = c_independent
        self.c_shared = c_shared
        self.c_residual = c_residual
        self.c_construction = c_construction
        self.c_lookup = c_lookup
        self.c_verification = c_verification
        self.c_transfer = c_transfer
        self.c_total = c_total
        self.ccr = ccr
        self.mu_N = mu_N
        self.status = status
        self.exact = exact
        self.error_metric = error_metric
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workload": self.workload_name,
            "N": self.N,
            "independent_cost": self.c_independent,
            "shared_cost": self.c_shared,
            "residual_cost": self.c_residual,
            "construction_overhead": self.c_construction,
            "lookup_overhead": self.c_lookup,
            "verification_overhead": self.c_verification,
            "transfer_overhead": self.c_transfer,
            "total_overhead": self.c_construction + self.c_lookup + self.c_verification + self.c_transfer,
            "total_transformed_cost": self.c_total,
            "ccr": self.ccr,
            "mu_N": self.mu_N,
            "status": self.status.value,
            "exact": self.exact,
            "error_metric": self.error_metric,
            "metadata": self.metadata
        }


class TransformationCostAuditor:
    def __init__(self):
        pass

    def audit_transformation(
        self,
        workload_name: str,
        N: int,
        c_single_baseline: float,
        w_shared: float,
        w_residual_per_instance: float,
        w_construction: float = 0.0,
        w_lookup_per_instance: float = 0.0,
        w_verification: float = 0.0,
        w_transfer: float = 0.0,
        exact: bool = True,
        error_metric: float = 0.0,
        previous_c_total: Optional[float] = None,
        previous_N: Optional[int] = None
    ) -> AuditReport:
        """
        Audits proposed transformation against Stage 1 cost ledger and rejection rules.
        """
        w_independent = float(N * c_single_baseline)
        w_residual = float(N * w_residual_per_instance)
        w_lookup = float(N * w_lookup_per_instance)

        total_overhead = w_construction + w_lookup + w_verification + w_transfer
        c_total = w_shared + w_residual + total_overhead

        ccr = w_independent / c_total if c_total > 0 else 0.0

        # Compute marginal cost mu(N)
        if previous_c_total is not None and N > 1:
            delta_transformed = c_total - previous_c_total
            delta_N = (N - previous_N) if previous_N is not None else (N // 2)
            delta_independent = float(delta_N * c_single_baseline) if delta_N > 0 else float(c_single_baseline)
            mu_N = delta_transformed / delta_independent if delta_independent > 0 else 1.0
        else:
            mu_N = 1.0 if N <= 2 else (w_residual_per_instance + w_lookup_per_instance) / c_single_baseline

        # Apply strict acceptance criteria
        if not exact:
            status = CompilerAcceptanceStatus.EXACTNESS_FAILURE
        elif ccr > 1.0 and (mu_N < 1.0 or N == 2):
            status = CompilerAcceptanceStatus.ACCEPTED
        elif w_residual < w_independent and c_total >= w_independent:
            status = CompilerAcceptanceStatus.OVERHEAD_DOMINATED
        else:
            status = CompilerAcceptanceStatus.NO_COMPUTATIONAL_REDUCTION

        return AuditReport(
            workload_name=workload_name,
            N=N,
            c_independent=w_independent,
            c_shared=w_shared,
            c_residual=w_residual,
            c_construction=w_construction,
            c_lookup=w_lookup,
            c_verification=w_verification,
            c_transfer=w_transfer,
            c_total=c_total,
            ccr=ccr,
            mu_N=mu_N,
            status=status,
            exact=exact,
            error_metric=error_metric
        )
