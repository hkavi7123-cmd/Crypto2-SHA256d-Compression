"""Stage 18: Immutable Baseline Definitions and Scaling Accounting.

Defines the two frozen computational baselines:
1. BASELINE A: C_SHA10 = 3088 effective operations / candidate (Stage 10 optimized).
2. BASELINE B: C_GENERAL(N) = N * C_SHA10 = 3088 * N.
Also preserves the original unoptimized Stage 10 reference:
C_reference(N) = 3472 * N.
"""

from __future__ import annotations
import math
from typing import List, Tuple, Sequence

# Immutable baseline constants
ORIGINAL_STAGE10_REFERENCE_OPS = 3472   # Canonical unoptimized SHA-256d
STAGE10_OPTIMIZED_EFFECTIVE_OPS = 3088  # Validated Stage 10 reduction
STAGE10_NOMINAL_GAIN = 1.1106           # Stage 10 reported speedup factor (exact: 3472/3088 = 1.12435)

STANDARD_BATCH_SIZES: Tuple[int, ...] = (
    2**10,  # 1,024
    2**12,  # 4,096
    2**14,  # 16,384
    2**16,  # 65,536
    2**18,  # 262,144
    2**20   # 1,048,576
)


def c_reference(n: int) -> int:
    """Original unoptimized Stage 10 reference work: 3472 * N."""
    return ORIGINAL_STAGE10_REFERENCE_OPS * n


def c_stage10(n: int) -> int:
    """Stage 10 optimized baseline work: 3088 * N."""
    return STAGE10_OPTIMIZED_EFFECTIVE_OPS * n


def r_stage10_factor() -> float:
    """Exact Stage 10 optimization ratio: 3472 / 3088."""
    return ORIGINAL_STAGE10_REFERENCE_OPS / STAGE10_OPTIMIZED_EFFECTIVE_OPS


def r_combined_ratio(n: int, c_combined: float) -> float:
    """Total combined reduction relative to original reference: (3472 * N) / C_combined(N)."""
    if c_combined <= 0:
        return float('inf')
    return (ORIGINAL_STAGE10_REFERENCE_OPS * n) / c_combined


def r_hcc_ratio(n: int, c_hcc_total: float) -> float:
    """General compute compression ratio relative to Stage 10 baseline: (3088 * N) / C_hcc_total(N)."""
    if c_hcc_total <= 0:
        return float('inf')
    return (STAGE10_OPTIMIZED_EFFECTIVE_OPS * n) / c_hcc_total


def compute_marginal_cost(c_n: float, c_next: float, delta_n: int) -> float:
    """Computes marginal cost: mu(N) = [C(N + delta_N) - C(N)] / delta_N."""
    if delta_n <= 0:
        return 0.0
    return (c_next - c_n) / delta_n


def fit_power_law_alpha(ns: Sequence[int], costs: Sequence[float]) -> float:
    """Fits C(N) = a * N^alpha via log-log regression and returns alpha."""
    if len(ns) < 2 or len(ns) != len(costs):
        return 1.0
    xs = [math.log(n) for n in ns]
    ys = [math.log(max(1e-9, c)) for c in costs]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 1.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom
