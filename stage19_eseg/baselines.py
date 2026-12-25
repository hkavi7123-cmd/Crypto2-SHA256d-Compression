"""Stage 19: Frozen Baseline Definitions and Scaling Helpers.

Preserves:
- Stage 10 canonical baseline: 3472 operations / candidate
- Stage 10 optimized baseline: 3088 effective operations / candidate
- Stage 10 nominal reported gain: 1.1106x
- Exact mathematical ratio: 3472 / 3088 = 1.12435x
"""

from __future__ import annotations
import math
from typing import Sequence

ORIGINAL_STAGE10_REFERENCE_OPS = 3472
STAGE10_OPTIMIZED_EFFECTIVE_OPS = 3088
STAGE10_NOMINAL_GAIN = 1.1106


def c_reference(n: int) -> int:
    return ORIGINAL_STAGE10_REFERENCE_OPS * n


def c_stage10(n: int) -> int:
    return STAGE10_OPTIMIZED_EFFECTIVE_OPS * n


def r_stage10_factor() -> float:
    return ORIGINAL_STAGE10_REFERENCE_OPS / STAGE10_OPTIMIZED_EFFECTIVE_OPS


def compute_marginal_cost(c_n: float, c_next: float, delta_n: int) -> float:
    if delta_n <= 0:
        return 0.0
    return (c_next - c_n) / delta_n


def fit_power_law_alpha(ns: Sequence[int], costs: Sequence[float]) -> float:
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
