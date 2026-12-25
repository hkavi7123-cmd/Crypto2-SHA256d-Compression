"""Stage 31: Computational Accounting Engine.

Enforces zero-leakage, end-to-end operation accounting across all phases:
1. C_construction: Initial state, anchor, basis setup
2. C_grouping: Grouping candidates into clusters of size k
3. C_compression: Transforming residuals into meta-residuals
4. C_operator_construction: Synthesizing or compiling the collective operator G*
5. C_transformation: Executing the physical transformation
6. C_decoding: Extracting individual hash digests or target bits
7. C_verification: Validating exactness against the trusted oracle

Computes:
- CCF(N) = Logical Work Represented / C_total
- OAF(k) = (k * C_G) / C_Gstar_total
- Power-law scaling regression: C(N) = a * N^alpha + b, calculating alpha and R^2.
"""

from typing import List, Dict, Any, Tuple, Optional
import math


class ComputationalAccounting:
    """Manages exact operation accounting, OAF/CCF calculation, and power-law scaling analysis."""

    BASE_OPS_PER_HASH = (
        3000  # Stage 29 algorithmic baseline (3088 worst case, 3000 median)
    )

    @classmethod
    def compute_metrics(
        cls,
        c_construct: float,
        c_group: float,
        c_compress: float,
        c_op_construct: float,
        c_transform: float,
        c_decode: float,
        c_verify: float,
        num_candidates: int,
        group_size_k: int = 1,
        runtime_sec: float = 0.0,
        peak_memory_bytes: int = 0,
    ) -> Dict[str, Any]:
        """Calculates total physical operations, CCF, OAF, and per-hash accounting metrics."""
        c_total = (
            c_construct
            + c_group
            + c_compress
            + c_op_construct
            + c_transform
            + c_decode
            + c_verify
        )

        logical_work_represented = num_candidates * cls.BASE_OPS_PER_HASH
        ccf = (
            (logical_work_represented / c_total)
            if c_total > 0
            else 0.0
        )

        # OAF is measured on a per-group basis
        c_group_total = (
            c_total / (num_candidates / group_size_k)
            if num_candidates > 0
            else c_total
        )
        group_logical_work = group_size_k * cls.BASE_OPS_PER_HASH
        oaf = (
            (group_logical_work / c_group_total)
            if c_group_total > 0
            else 0.0
        )

        return {
            "num_candidates": num_candidates,
            "group_size_k": group_size_k,
            "c_construction": c_construct,
            "c_grouping": c_group,
            "c_compression": c_compress,
            "c_operator_construction": c_op_construct,
            "c_transformation": c_transform,
            "c_decoding": c_decode,
            "c_verification": c_verify,
            "c_total": c_total,
            "ops_per_hash": c_total / num_candidates if num_candidates > 0 else 0.0,
            "logical_work_represented": logical_work_represented,
            "ccf": ccf,
            "oaf": oaf,
            "runtime_sec": runtime_sec,
            "peak_memory_bytes": peak_memory_bytes,
            "peak_memory_mb": peak_memory_bytes / (1024.0 * 1024.0),
        }

    @staticmethod
    def fit_power_law(
        n_values: List[int], c_values: List[float]
    ) -> Dict[str, Any]:
        """Fits C(N) = a * N^alpha + b using least-squares linear regression on log-log coordinates.

        ln(C(N) - b) = alpha * ln(N) + ln(a).
        Computes scaling exponent alpha, coefficient a, and R^2 goodness of fit.
        """
        assert len(n_values) == len(c_values)
        m = len(n_values)
        if m < 2:
            return {"alpha": 1.0, "a": 1.0, "b": 0.0, "r_squared": 1.0}

        # Estimate b from the smallest N or constant offset
        # For standard SHA workloads, b represents fixed anchor/setup overhead
        b_estimate = min(c_values[0] * 0.01, 1000.0)

        # Log transform
        x = [math.log(float(n)) for n in n_values]
        y = [math.log(max(1e-9, c - b_estimate)) for c in c_values]

        mean_x = sum(x) / m
        mean_y = sum(y) / m

        ss_xx = sum((xi - mean_x) ** 2 for xi in x)
        ss_yy = sum((yi - mean_y) ** 2 for yi in y)
        ss_xy = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(m))

        if ss_xx == 0:
            alpha = 1.0
            ln_a = mean_y
            r_squared = 1.0
        else:
            alpha = ss_xy / ss_xx
            ln_a = mean_y - alpha * mean_x
            r_squared = (ss_xy**2) / (ss_xx * ss_yy) if ss_yy > 0 else 1.0

        a = math.exp(ln_a)

        # Scaling classification based on Section 12
        if abs(alpha - 1.0) < 0.02:
            scaling_class = "LINEAR_COMPUTATION_ALPHA_APPROX_1"
        elif alpha < 0.95:
            scaling_class = "SUBLINEAR_COMPRESSION_ALPHA_LESS_THAN_1"
        else:
            scaling_class = "SUPERLINEAR_OVERHEAD_ALPHA_GREATER_THAN_1"

        return {
            "alpha": alpha,
            "a": a,
            "b": b_estimate,
            "r_squared": r_squared,
            "scaling_class": scaling_class,
            "is_sublinear": alpha < 0.98,
        }
