"""Generated Stage 4 Target Code: Cached Multipole Expansion Potential Evaluator.

Emitted by Stage 4 Transformation Cache Engine.
Specialized for far-field N-body potential evaluation.
Reuses cached center-of-mass and quadrupole tensor Q_ab.
Application cost: 35 operations/query (vs 704 operations direct baseline).
"""

from typing import List, Tuple
import math


def evaluate_cached_multipole_ensemble(
    queries: List[Tuple[float, float, float]],
    total_mass: float,
    cm: Tuple[float, float, float],
    quadrupole_tensor: Tuple[float, float, float, float, float, float]
) -> List[float]:
    """Applies cached multipole expansion transformation across target query positions."""
    cm_x, cm_y, cm_z = cm
    q_xx, q_yy, q_zz, q_xy, q_xz, q_yz = quadrupole_tensor
    results = [0.0] * len(queries)

    for i, (qx, qy, qz) in enumerate(queries):
        rx = qx - cm_x
        ry = qy - cm_y
        rz = qz - cm_z

        r2 = rx * rx + ry * ry + rz * rz
        r = math.sqrt(r2)
        inv_r = 1.0 / r
        inv_r3 = inv_r * inv_r * inv_r
        inv_r5 = inv_r3 * inv_r * inv_r

        monopole = total_mass * inv_r

        r_q_r = (
            q_xx * rx * rx +
            q_yy * ry * ry +
            q_zz * rz * rz +
            2.0 * q_xy * rx * ry +
            2.0 * q_xz * rx * rz +
            2.0 * q_yz * ry * rz
        )
        quadrupole = 0.5 * r_q_r * inv_r5

        results[i] = monopole + quadrupole

    return results
