"""Tier 2: Factored Green's Function / Modal Impulse Response for Wave Equation.

For linear time-invariant PDE parameter sweeps (e.g. varying source parameters omega_k
while keeping spatial grid and boundary conditions invariant), the spatial operator
can be factored into an exact discrete Green's function (impulse response kernel) h(t).

Shared Work (Precomputation):
  - Invariant impulse response computation from source js to sensor jsensor:
    Executed ONCE across the entire ensemble.
    W_shared = 12,192 operations.

Residual Work (Candidate Execution):
  - Evaluation of candidate source time-series s_k(t): 32 * 8 = 256 ops.
  - Discrete causal convolution wf[n] = sum_{m=0}^n h[n-m] * s_k[m]:
    sum_{n=1}^32 (2n - 1) = 32^2 = 1,024 ops.
  - Total residual per candidate: 1,280 operations.
"""

from typing import List, Tuple, Dict, Any
import math
import numpy as np
from experiments.stage2.tier2_fdtd.fdtd_direct import (
    FDTDParameters, evaluate_fdtd_direct_single
)


class GreensFunctionWaveSolver:
    def __init__(self, params: FDTDParameters):
        self.params = params
        self.T = params.T
        self.dt = params.dt
        self.L = params.L
        self.js = params.source_idx
        self.jsensor = params.sensor_idx

        # Precompute impulse response h(t)
        self.h, self.precompute_ops = self._compute_impulse_response()

    def _compute_impulse_response(self) -> Tuple[np.ndarray, int]:
        """Runs single unit-impulse simulation to obtain exact discrete Green's function."""
        L, T = self.params.L, self.params.T
        C2 = self.params.courant_sq
        js = self.params.source_idx
        jsensor = self.params.sensor_idx

        u_prev = np.zeros(L, dtype=np.float64)
        u_curr = np.zeros(L, dtype=np.float64)
        u_next = np.zeros(L, dtype=np.float64)
        h = np.zeros(T, dtype=np.float64)
        ops = 0

        for n in range(T):
            # Unit impulse at n = 0
            s = 1.0 if n == 0 else 0.0

            for j in range(1, L - 1):
                lap = u_curr[j + 1] - 2.0 * u_curr[j] + u_curr[j - 1]
                val = 2.0 * u_curr[j] - u_prev[j] + C2 * lap
                if j == js:
                    val += s
                    ops += 1
                u_next[j] = val
                ops += 6

            u_next[0] = 0.0
            u_next[L - 1] = 0.0
            h[n] = u_next[jsensor]

            u_prev[:] = u_curr
            u_curr[:] = u_next

        return h, ops


def evaluate_fdtd_factored_single(
    omega: float,
    solver: GreensFunctionWaveSolver
) -> Tuple[np.ndarray, int]:
    """
    Evaluates candidate waveform via exact causal convolution with precomputed Green's function.

    Returns:
        sensor_waveform: Array of length T
        residual_ops: Count of operations for this candidate
    """
    T = solver.T
    dt = solver.dt
    h = solver.h

    # 1. Evaluate candidate source time series: 32 * 8 = 256 ops
    s = np.zeros(T, dtype=np.float64)
    residual_ops = 0
    for n in range(T):
        t = n * dt
        val = math.sin(omega * t) * math.exp(-((t - 5.0) / 3.0) ** 2) if t < 20.0 else 0.0
        s[n] = val
        residual_ops += 8

    # 2. Causal discrete convolution: wf[n] = sum_{m=0}^n h[n-m] * s[m]
    # For each step n: n+1 muls, n adds -> 2n + 1 ops
    # Total ops = sum_{n=0}^{T-1} (2n + 1) = T^2 = 1,024 ops
    sensor_waveform = np.zeros(T, dtype=np.float64)
    for n in range(T):
        acc = 0.0
        for m in range(n + 1):
            acc += h[n - m] * s[m]
            residual_ops += 2
        sensor_waveform[n] = acc

    return sensor_waveform, residual_ops


def evaluate_fdtd_factored_ensemble(
    frequencies: List[float],
    solver: GreensFunctionWaveSolver
) -> Tuple[List[np.ndarray], int, int]:
    """
    Evaluates factored solution across all candidate frequencies.

    Returns:
        results: List of sensor waveforms
        shared_ops: Precomputation work done once
        residual_ops: Total residual work across all candidates
    """
    results = []
    total_residual_ops = 0
    for omega in frequencies:
        wf, ops = evaluate_fdtd_factored_single(omega, solver)
        results.append(wf)
        total_residual_ops += ops

    return results, solver.precompute_ops, total_residual_ops
