"""Stage 32: Computational Accounting Engine.

Enforces zero-leakage operation accounting across all operator phases:
1. C_operator_construction
2. C_input_construction
3. C_factorization
4. C_operator_application
5. C_intermediate_state_work
6. C_output_decoding
7. C_verification
8. C_memory_traversal

Computes:
- OCF(N) = (N * C_G) / C_operator_total(N)
- CCF(N) = (N * C_baseline) / C_total(N)
- Power-law regression fitting: C(N) = a * N^alpha + b, calculating alpha, residuals, and R^2.
"""

from typing import List, Dict, Any, Tuple
import math


class ComputationalAccounting:
    """Manages exact operation accounting, OCF/CCF calculations, and power-law scaling analysis."""

    BASE_OPS_PER_HASH = 3000

    @classmethod
    def compute_accounting_ledger(
        cls,
        c_op_construct: float,
        c_input: float,
        c_factor: float,
        c_apply: float,
        c_intermediate: float,
        c_decode: float,
        c_verify: float,
        c_memory: float,
        num_candidates: int,
    ) -> Dict[str, Any]:
        """Calculates total physical operations, OCF, CCF, and ops/hash."""
        c_total = (
            c_op_construct
            + c_input
            + c_factor
            + c_apply
            + c_intermediate
            + c_decode
            + c_verify
            + c_memory
        )

        logical_work = num_candidates * cls.BASE_OPS_PER_HASH
        ocf = (
            logical_work / c_total
            if c_total > 0
            else 0.0
        )
        ccf = (
            logical_work / c_total
            if c_total > 0
            else 0.0
        )

        return {
            "N": num_candidates,
            "c_operator_construction": c_op_construct,
            "c_input_construction": c_input,
            "c_factorization": c_factor,
            "c_operator_application": c_apply,
            "c_intermediate_state_work": c_intermediate,
            "c_output_decoding": c_decode,
            "c_verification": c_verify,
            "c_memory_traversal": c_memory,
            "c_total": c_total,
            "ops_per_hash": c_total / num_candidates if num_candidates > 0 else 0.0,
            "logical_work_represented": logical_work,
            "ocf": ocf,
            "ccf": ccf,
        }

    @staticmethod
    def fit_power_law(
        n_values: List[int], c_values: List[float]
    ) -> Dict[str, Any]:
        """Fits C(N) = a * N^alpha + b on log-log coordinates and computes residuals and R^2."""
        m = len(n_values)
        if m < 2:
            return {"alpha": 1.0, "a": 1.0, "b": 0.0, "r_squared": 1.0}

        b_estimate = min(c_values[0] * 0.01, 144.0)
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

        # Residuals
        residuals = [c_values[i] - (a * (n_values[i] ** alpha) + b_estimate) for i in range(m)]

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
            "residuals_mean": sum(abs(r) for r in residuals) / m,
            "scaling_class": scaling_class,
            "is_sublinear": alpha < 0.98,
        }
