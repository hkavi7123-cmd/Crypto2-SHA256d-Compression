"""Tier 1: N-body Direct Pairwise Evaluation (Independent Work Baseline)."""

from typing import List, Tuple, Dict, Any
import math


def generate_source_cluster(M: int = 64, radius: float = 10.0, seed: int = 42) -> List[Tuple[float, float, float, float]]:
    """Generates M source particles (x, y, z, mass) deterministically distributed within a sphere."""
    import random
    rng = random.Random(seed)
    particles = []
    for _ in range(M):
        # Uniform in sphere
        u = rng.random()
        costheta = rng.uniform(-1, 1)
        phi = rng.uniform(0, 2 * math.pi)
        r = radius * (u ** (1 / 3.0))
        theta = math.acos(costheta)
        x = r * math.sin(theta) * math.cos(phi)
        y = r * math.sin(theta) * math.sin(phi)
        z = r * math.cos(theta)
        mass = rng.uniform(0.5, 2.0)
        particles.append((x, y, z, mass))
    return particles


def generate_target_queries(N: int, min_dist: float = 50.0, max_dist: float = 200.0, seed: int = 100) -> List[Tuple[float, float, float]]:
    """Generates N target query points in the far field."""
    import random
    rng = random.Random(seed)
    queries = []
    for _ in range(N):
        u = rng.random()
        costheta = rng.uniform(-1, 1)
        phi = rng.uniform(0, 2 * math.pi)
        r = min_dist + (max_dist - min_dist) * u
        theta = math.acos(costheta)
        x = r * math.sin(theta) * math.cos(phi)
        y = r * math.sin(theta) * math.sin(phi)
        z = r * math.cos(theta)
        queries.append((x, y, z))
    return queries


def evaluate_nbody_direct_single(
    query: Tuple[float, float, float],
    particles: List[Tuple[float, float, float, float]]
) -> Tuple[float, int]:
    """Evaluates potential at a single query point via direct pairwise summation.
    Returns (potential, operations_executed).
    """
    qx, qy, qz = query
    phi = 0.0
    ops = 0

    for px, py, pz, m in particles:
        dx = qx - px  # 1 SUB
        dy = qy - py  # 1 SUB
        dz = qz - pz  # 1 SUB
        r2 = dx * dx + dy * dy + dz * dz  # 3 MUL, 2 ADD
        r = math.sqrt(r2)  # 1 SQRT
        inv_r = 1.0 / r   # 1 DIV
        phi += m * inv_r  # 1 MUL, 1 ADD
        ops += 11

    return phi, ops


def evaluate_nbody_direct_ensemble(
    queries: List[Tuple[float, float, float]],
    particles: List[Tuple[float, float, float, float]]
) -> Tuple[List[float], int]:
    """Evaluates all N queries independently. Returns (potentials, total_independent_ops)."""
    results = []
    total_ops = 0
    for q in queries:
        pot, ops = evaluate_nbody_direct_single(q, particles)
        results.append(pot)
        total_ops += ops
    return results, total_ops
