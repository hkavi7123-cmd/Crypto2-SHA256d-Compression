"""Tier 1: N-body Multipole Expansion (Work-DAG Factorization)."""

from typing import List, Tuple, Dict, Any
import math


class ClusterMultipole:
    __slots__ = ('total_mass', 'cm_x', 'cm_y', 'cm_z', 'q_xx', 'q_yy', 'q_zz', 'q_xy', 'q_xz', 'q_yz', 'precompute_ops')

    def __init__(self, particles: List[Tuple[float, float, float, float]]):
        ops = 0
        total_m = 0.0
        sum_mx = 0.0
        sum_my = 0.0
        sum_mz = 0.0

        for px, py, pz, m in particles:
            total_m += m       # 1 ADD
            sum_mx += m * px   # 1 MUL, 1 ADD
            sum_my += m * py   # 1 MUL, 1 ADD
            sum_mz += m * pz   # 1 MUL, 1 ADD
            ops += 7

        inv_total_m = 1.0 / total_m  # 1 DIV
        cm_x = sum_mx * inv_total_m  # 1 MUL
        cm_y = sum_my * inv_total_m  # 1 MUL
        cm_z = sum_mz * inv_total_m  # 1 MUL
        ops += 4

        # Compute Quadrupole tensor relative to Center of Mass
        q_xx = 0.0; q_yy = 0.0; q_zz = 0.0
        q_xy = 0.0; q_xz = 0.0; q_yz = 0.0

        for px, py, pz, m in particles:
            dx = px - cm_x  # 1 SUB
            dy = py - cm_y  # 1 SUB
            dz = pz - cm_z  # 1 SUB
            r2 = dx * dx + dy * dy + dz * dz  # 3 MUL, 2 ADD
            
            # Traceless quadrupole: Q_ab = sum m (3 dx_a dx_b - r^2 delta_ab)
            q_xx += m * (3.0 * dx * dx - r2)  # 3 MUL, 2 ADD/SUB
            q_yy += m * (3.0 * dy * dy - r2)  # 3 MUL, 2 ADD/SUB
            q_zz += m * (3.0 * dz * dz - r2)  # 3 MUL, 2 ADD/SUB
            q_xy += m * (3.0 * dx * dy)       # 3 MUL, 1 ADD
            q_xz += m * (3.0 * dx * dz)       # 3 MUL, 1 ADD
            q_yz += m * (3.0 * dy * dz)       # 3 MUL, 1 ADD
            ops += 32

        self.total_mass = total_m
        self.cm_x = cm_x
        self.cm_y = cm_y
        self.cm_z = cm_z
        self.q_xx = q_xx
        self.q_yy = q_yy
        self.q_zz = q_zz
        self.q_xy = q_xy
        self.q_xz = q_xz
        self.q_yz = q_yz
        self.precompute_ops = ops

    def evaluate_query(self, query: Tuple[float, float, float]) -> Tuple[float, int]:
        """Evaluates potential at query point using the shared multipole expansion.
        Returns (potential, residual_ops).
        """
        qx, qy, qz = query
        rx = qx - self.cm_x  # 1 SUB
        ry = qy - self.cm_y  # 1 SUB
        rz = qz - self.cm_z  # 1 SUB

        r2 = rx * rx + ry * ry + rz * rz  # 3 MUL, 2 ADD
        r = math.sqrt(r2)                 # 1 SQRT
        inv_r = 1.0 / r                   # 1 DIV
        inv_r3 = inv_r * inv_r * inv_r    # 2 MUL
        inv_r5 = inv_r3 * inv_r * inv_r   # 2 MUL

        # Monopole term: M / r
        monopole = self.total_mass * inv_r  # 1 MUL

        # Quadrupole term: 0.5 * (r^T Q r) / r^5
        r_q_r = (
            self.q_xx * rx * rx +
            self.q_yy * ry * ry +
            self.q_zz * rz * rz +
            2.0 * self.q_xy * rx * ry +
            2.0 * self.q_xz * rx * rz +
            2.0 * self.q_yz * ry * rz
        )  # 12 MUL, 5 ADD
        quadrupole = 0.5 * r_q_r * inv_r5  # 2 MUL

        potential = monopole + quadrupole  # 1 ADD
        # Total ops: 3 + 5 + 1 + 1 + 4 + 1 + 17 + 2 + 1 = 35 ALU ops
        ops = 35
        return potential, ops


def evaluate_nbody_multipole_ensemble(
    queries: List[Tuple[float, float, float]],
    cluster: ClusterMultipole
) -> Tuple[List[float], int, int]:
    """Evaluates N queries using shared multipole expansion.
    Returns (potentials, shared_ops, residual_ops).
    """
    results = []
    residual_ops = 0
    for q in queries:
        pot, ops = cluster.evaluate_query(q)
        results.append(pot)
        residual_ops += ops
    return results, cluster.precompute_ops, residual_ops
