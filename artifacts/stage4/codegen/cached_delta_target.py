"""Generated Stage 4 Target Code: Cached Parameter-Delta Recurrence Evaluator.

Emitted by Stage 4 Transformation Cache Engine.
Specialized for linear sequence F(x + Delta) = base_fx + rate * Delta.
Eliminates baseline subtract, multiply, and add recalculation from scratch.
"""

from typing import List


def evaluate_cached_delta_ensemble(
    deltas: List[float],
    base_fx: float = 10.0,
    rate: float = 2.5
) -> List[float]:
    """Applies cached parameter-delta transformation across ensemble queries."""
    results = [0.0] * len(deltas)
    for i, d in enumerate(deltas):
        # 1 MUL, 1 ADD per query (2 operations vs 6 operations baseline)
        results[i] = base_fx + rate * d
    return results
