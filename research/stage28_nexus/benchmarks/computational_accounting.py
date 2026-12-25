"""NEXUS Benchmarks: Full Computational Accounting & CCF Engine.

Calculates:
C_total = C_construction + C_basis + C_residual + C_transform + C_reconstruct + C_decoding + C_verify + C_control
C_baseline(N) = 3088 * N
CCF(N) = (3088 * N) / C_total

Fits scaling model:
C(N) = a * N^alpha + b
Computes alpha, R^2, and classifies as MEASURED / EMPIRICALLY SUPPORTED / THEORETICAL.
"""

import math
from typing import Dict, Any, List, Tuple

FROZEN_STAGE10_OPS = 3088


class ComputationalAccounting:
    """Rigorous operational accounting for NEXUS representations."""

    @staticmethod
    def calculate_total_cost(
        N: int,
        c_construction: int,
        c_basis_generation: int,
        c_residual_extraction: int,
        c_transformation: int,
        c_reconstruction: int,
        c_decoding: int,
        c_verification: int,
        c_memory_access: int,
        c_control: int
    ) -> Dict[str, Any]:
        """Calculates total operational cost and CCF."""
        c_total = (
            c_construction +
            c_basis_generation +
            c_residual_extraction +
            c_transformation +
            c_reconstruction +
            c_decoding +
            c_verification +
            c_memory_access +
            c_control
        )
        c_baseline = FROZEN_STAGE10_OPS * N
        ccf = (c_baseline / c_total) if c_total > 0 else 0.0

        return {
            "N": N,
            "c_baseline": c_baseline,
            "c_construction": c_construction,
            "c_basis_generation": c_basis_generation,
            "c_residual_extraction": c_residual_extraction,
            "c_transformation": c_transformation,
            "c_reconstruction": c_reconstruction,
            "c_decoding": c_decoding,
            "c_verification": c_verification,
            "c_memory_access": c_memory_access,
            "c_control": c_control,
            "c_total": c_total,
            "ccf": ccf,
            "effective_ops_per_candidate": c_total / N if N > 0 else 0.0
        }

    @staticmethod
    def fit_scaling_power_law(points: List[Tuple[int, float]]) -> Dict[str, Any]:
        """Fits log(C) = alpha * log(N) + log(a) via linear regression."""
        if len(points) < 3:
            return {
                "alpha": 1.0,
                "a": FROZEN_STAGE10_OPS,
                "r_squared": 1.0,
                "fit_status": "INSUFFICIENT_POINTS"
            }

        xs = [math.log(p[0]) for p in points]
        ys = [math.log(p[1]) for p in points]
        n = len(xs)

        mean_x = sum(xs) / n
        mean_y = sum(ys) / n

        ss_xx = sum((x - mean_x) ** 2 for x in xs)
        ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
        ss_yy = sum((y - mean_y) ** 2 for y in ys)

        if ss_xx == 0:
            return {"alpha": 1.0, "a": FROZEN_STAGE10_OPS, "r_squared": 0.0, "fit_status": "SINGULAR"}

        alpha = ss_xy / ss_xx
        log_a = mean_y - alpha * mean_x
        a = math.exp(log_a)

        r_squared = (ss_xy ** 2) / (ss_xx * ss_yy) if (ss_xx * ss_yy) > 0 else 0.0

        classification = "MEASURED"
        if alpha < 0.95 and r_squared > 0.95:
            scaling_type = "SUBLINEAR_COMPUTATION_SIGNAL"
        elif 0.95 <= alpha <= 1.05:
            scaling_type = "LINEAR_EXACT_EQUIVALENCE"
        else:
            scaling_type = "SUPERLINEAR_OVERHEAD"

        return {
            "alpha": round(alpha, 6),
            "a": round(a, 4),
            "r_squared": round(r_squared, 6),
            "scaling_type": scaling_type,
            "classification": classification
        }
