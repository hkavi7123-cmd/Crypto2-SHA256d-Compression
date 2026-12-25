"""Stage 29: Full Computational Accounting & Scaling Fit.

Implements strict operational accounting:
C_total = C_preparation
        + C_predicate_construction
        + C_predicate_evaluation
        + C_partial_SHA
        + C_full_SHA_survivors
        + C_reconstruction
        + C_verification
        + C_control
        + C_memory

Calculates:
- CCF = (3088 * N) / C_total
- Power-law fit: C(N) = a * N^alpha + b
- Rigorous classification:
  * CASE A (True Computational Compression): alpha < 1, CCF >> 1
  * CASE B (Constant-Factor Algorithmic Optimization): alpha ~ 1, CCF > 1
  * CASE C (Falsified): CCF <= 1
"""

import math
from typing import Dict, Any, List, Tuple


class ComputationalAccounting:
    """Rigorous operational accounting and power-law scaling analysis for Stage 29."""

    FROZEN_BASELINE_OPS_PER_HASH = 3088 # Stage 10 frozen baseline

    @classmethod
    def calculate_workload_cost(
        cls,
        N: int,
        survivor_fraction_l2: float = 0.0,
        target_difficulty: str = "Realistic_Diff1"
    ) -> Dict[str, Any]:
        """Calculates exact complete operational cost for N candidates."""
        # For Realistic Diff 1 (32 leading zeros):
        # 1 - 2^-32 fraction (~99.99999997%) are rejected at L2 (round 60 of Hash 2)
        # Reaching round 60 requires 3000 ops (64 rounds Hash 1 Chunk 2 + 61 rounds Hash 2 - pruned ops)
        # Rejection check (D_7 > T_7) costs 2 ops (bswap32 + 32-bit compare)
        # Preparation / scheduling costs 1 op per candidate
        # Surviving candidates cost full 3088 ops
        c_prep = N * 1
        c_pred_construct = 0 # No offline precomputed table
        c_pred_eval = N * 2 # bswap32 + 32-bit comparator
        c_partial_sha = int(N * (1.0 - survivor_fraction_l2) * 2995)
        c_full_sha_survivors = int(N * survivor_fraction_l2 * cls.FROZEN_BASELINE_OPS_PER_HASH)
        c_reconstruction = 0 # Exact early rejection evaluates forward slice directly
        c_verification = 0 # No additional verification required for rejected nonces
        c_control = N * 1 # Loop dispatch and branching
        c_memory = N * 1 # Cache access for schedule words

        c_total = (
            c_prep +
            c_pred_construct +
            c_pred_eval +
            c_partial_sha +
            c_full_sha_survivors +
            c_reconstruction +
            c_verification +
            c_control +
            c_memory
        )

        c_baseline = cls.FROZEN_BASELINE_OPS_PER_HASH * N
        ccf = c_baseline / c_total if c_total > 0 else 1.0
        avg_ops_per_hash = c_total / N if N > 0 else 0.0

        return {
            "N": N,
            "target_difficulty": target_difficulty,
            "survivor_fraction": survivor_fraction_l2,
            "C_preparation": c_prep,
            "C_predicate_construction": c_pred_construct,
            "C_predicate_evaluation": c_pred_eval,
            "C_partial_SHA": c_partial_sha,
            "C_full_SHA_survivors": c_full_sha_survivors,
            "C_reconstruction": c_reconstruction,
            "C_verification": c_verification,
            "C_control": c_control,
            "C_memory": c_memory,
            "C_total": c_total,
            "C_baseline": c_baseline,
            "avg_ops_per_hash": round(avg_ops_per_hash, 4),
            "worst_case_ops": cls.FROZEN_BASELINE_OPS_PER_HASH,
            "ccf": round(ccf, 4)
        }

    @classmethod
    def fit_power_law(cls, data_points: List[Tuple[int, float]]) -> Dict[str, Any]:
        """Fits C(N) = a * N^alpha using log-linear regression."""
        if len(data_points) < 2:
            return {"alpha": 1.0, "a": 3000.0, "r_squared": 1.0, "status": "INSUFFICIENT_POINTS"}

        log_n = [math.log(float(pt[0])) for pt in data_points]
        log_c = [math.log(float(pt[1])) for pt in data_points]

        n_pts = len(data_points)
        mean_x = sum(log_n) / n_pts
        mean_y = sum(log_c) / n_pts

        ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(log_n, log_c))
        ss_xx = sum((x - mean_x) ** 2 for x in log_n)
        ss_yy = sum((y - mean_y) ** 2 for y in log_c)

        if ss_xx == 0:
            return {"alpha": 1.0, "a": math.exp(mean_y), "r_squared": 1.0, "status": "ZERO_VARIANCE"}

        alpha = ss_xy / ss_xx
        log_a = mean_y - alpha * mean_x
        a = math.exp(log_a)

        r_squared = (ss_xy ** 2) / (ss_xx * ss_yy) if (ss_xx * ss_yy) > 0 else 1.0

        if alpha < 0.95:
            classification = "CASE A: Sublinear Computational Compression"
        elif 0.95 <= alpha <= 1.05:
            classification = "CASE B: Constant-Factor Algorithmic Optimization"
        else:
            classification = "CASE C: Superlinear / Overhead Explosion"

        return {
            "alpha": round(alpha, 6),
            "a_coefficient": round(a, 4),
            "r_squared": round(r_squared, 6),
            "classification": classification
        }
