"""Tier 2: Direct FDTD / 1D Wave Equation Stencil Implementation.

Independent baseline evaluation for acoustic/electromagnetic wave equation:
  d^2 u / dt^2 = c^2 * d^2 u / dx^2 + s_k(t) * delta(x - x_s)

Discretized on grid L=64 with T=32 timesteps, Courant number C = 0.5.
Each candidate k has distinct source frequency omega_k.
"""

from typing import List, Tuple, Dict, Any
import math
import numpy as np


class FDTDParameters:
    def __init__(
        self,
        L: int = 64,
        T: int = 32,
        dx: float = 1.0,
        dt: float = 0.5,
        c: float = 1.0,
        source_idx: int = 32,
        sensor_idx: int = 48
    ):
        self.L = L
        self.T = T
        self.dx = dx
        self.dt = dt
        self.c = c
        self.source_idx = source_idx
        self.sensor_idx = sensor_idx
        self.courant_sq = (c * dt / dx) ** 2  # (0.5)^2 = 0.25 <= 1.0 (CFL stable)


def generate_source_frequencies(N: int, omega_min: float = 0.1, omega_max: float = 1.5) -> List[float]:
    """Generates an ensemble of N distinct source frequencies."""
    if N == 1:
        return [omega_min]
    return [omega_min + i * (omega_max - omega_min) / (N - 1) for i in range(N)]


def evaluate_fdtd_direct_single(
    omega: float,
    params: FDTDParameters
) -> Tuple[np.ndarray, int]:
    """
    Executes explicit space-time FDTD stencil for a single candidate omega.

    Returns:
        sensor_waveform: 1D array of length T at sensor location
        ops: Exact count of ALU operations executed
    """
    L, T = params.L, params.T
    C2 = params.courant_sq
    js = params.source_idx
    jsensor = params.sensor_idx

    u_prev = np.zeros(L, dtype=np.float64)
    u_curr = np.zeros(L, dtype=np.float64)
    u_next = np.zeros(L, dtype=np.float64)

    sensor_waveform = np.zeros(T, dtype=np.float64)
    ops = 0

    for n in range(T):
        t = n * params.dt
        # Source calculation: s = sin(omega * t) * exp(-((t - 5.0)/3.0)^2)
        # 1 mul, 1 sin, 1 sub, 1 div, 1 square, 1 neg, 1 exp, 1 mul = 8 ops
        s = math.sin(omega * t) * math.exp(-((t - 5.0) / 3.0) ** 2) if t < 20.0 else 0.0
        ops += 8

        # Interior spatial update: u_next[j] = 2*u_curr[j] - u_prev[j] + C2 * (u_curr[j+1] - 2*u_curr[j] + u_curr[j-1])
        for j in range(1, L - 1):
            lap = u_curr[j + 1] - 2.0 * u_curr[j] + u_curr[j - 1]  # 3 ops
            val = 2.0 * u_curr[j] - u_prev[j] + C2 * lap           # 3 ops
            if j == js:
                val += s                                            # 1 op
                ops += 1
            u_next[j] = val
            ops += 6

        # Boundary conditions (Dirichlet: u[0] = u[L-1] = 0)
        u_next[0] = 0.0
        u_next[L - 1] = 0.0

        sensor_waveform[n] = u_next[jsensor]

        # Shift timesteps
        u_prev[:] = u_curr
        u_curr[:] = u_next

    return sensor_waveform, ops


def evaluate_fdtd_direct_ensemble(
    frequencies: List[float],
    params: FDTDParameters
) -> Tuple[List[np.ndarray], int]:
    """Evaluates direct FDTD stencil for all frequencies independently."""
    results = []
    total_ops = 0
    for omega in frequencies:
        wf, ops = evaluate_fdtd_direct_single(omega, params)
        results.append(wf)
        total_ops += ops
    return results, total_ops
