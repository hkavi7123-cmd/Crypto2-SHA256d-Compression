"""NEXUS Transitions: Transition Object Engine and Critical Q(N) Experiment.

Implements the critical supervisor experiment:
- Generates transition objects Delta_i = S_(i+1) - S_i
- Counts genuinely distinct transition objects Q(N)
- Calculates transition ratio rho(N) = Q(N) / N
- Measures transition reuse across intermediate rounds (r3, r4, r8, r16, r32, r64)
- Identifies early avalanche emergence and tests for sublinear scaling (alpha < 1)
"""

import sys
import os
import math
from typing import List, Tuple, Dict, Any, Set
from collections import Counter

sys.path.insert(0, os.path.abspath("."))
from research.stage28_nexus.core.sha256_exact import (
    full_sha256d_exact,
    compute_chunk1_trace,
    compute_pass2_trace,
    MASK32
)
from research.stage28_nexus.basis.shared_transition_basis import SharedTransitionBasis


class TransitionEngine:
    """Measures distinct transition objects Q(N) and ratio rho(N) across nonce domains."""

    def __init__(self, basis: SharedTransitionBasis):
        self.basis = basis

    def evaluate_nonce_family_transitions(
        self,
        start_nonce: int,
        N: int,
        checkpoint_rounds: List[int] = None
    ) -> Dict[str, Any]:
        """Evaluates transition objects across N contiguous nonces [start_nonce, start_nonce + N - 1]."""
        if checkpoint_rounds is None:
            checkpoint_rounds = [3, 4, 6, 8, 12, 16, 32, 64]

        # Tracking sets for distinct transition objects per checkpoint
        distinct_transitions_p1: Dict[int, Set[Tuple[int, ...]]] = {r: set() for r in checkpoint_rounds}
        distinct_transitions_p2: Dict[int, Set[Tuple[int, ...]]] = {r: set() for r in [8, 16, 32, 64]}
        distinct_final_hashes: Set[bytes] = set()

        prev_p1_states: Dict[int, List[int]] = {}
        prev_p2_states: Dict[int, List[int]] = {}

        tail12 = self.basis.tail12
        midstate = self.basis.midstate

        # Execute exact evaluation across family
        for i in range(N):
            nonce = start_nonce + i
            p1_state, p1_trace, _ = compute_chunk1_trace(midstate, tail12, nonce)
            p2_state, p2_trace, _ = compute_pass2_trace(p1_state)

            if i > 0:
                # Measure Pass 1 transitions
                for r in checkpoint_rounds:
                    curr_st = p1_trace[r]
                    prev_st = prev_p1_states[r]
                    # Transition object Delta = (curr - prev) mod 2^32
                    delta = tuple((c - p) & MASK32 for c, p in zip(curr_st, prev_st))
                    distinct_transitions_p1[r].add(delta)

                # Measure Pass 2 transitions
                for r in [8, 16, 32, 64]:
                    curr_st = p2_trace[r]
                    prev_st = prev_p2_states[r]
                    delta = tuple((c - p) & MASK32 for c, p in zip(curr_st, prev_st))
                    distinct_transitions_p2[r].add(delta)

            # Store current states as previous
            for r in checkpoint_rounds:
                prev_p1_states[r] = list(p1_trace[r])
            for r in [8, 16, 32, 64]:
                prev_p2_states[r] = list(p2_trace[r])

            raw_digest = bytes(b for word in p2_state for b in word.to_bytes(4, "big"))
            distinct_final_hashes.add(raw_digest)

        # Calculate Q(N) and rho(N) metrics
        total_transitions = max(1, N - 1)

        p1_q_metrics = {}
        for r in checkpoint_rounds:
            q_r = len(distinct_transitions_p1[r])
            rho_r = q_r / total_transitions
            p1_q_metrics[f"round_{r}"] = {
                "round": r,
                "Q": q_r,
                "rho": rho_r,
                "distinct_pct": rho_r * 100.0
            }

        p2_q_metrics = {}
        for r in [8, 16, 32, 64]:
            q_r = len(distinct_transitions_p2[r])
            rho_r = q_r / total_transitions
            p2_q_metrics[f"pass2_round_{r}"] = {
                "round": r,
                "Q": q_r,
                "rho": rho_r,
                "distinct_pct": rho_r * 100.0
            }

        final_q = len(distinct_transitions_p2[64]) if total_transitions > 0 else 1
        final_rho = final_q / total_transitions if total_transitions > 0 else 1.0

        # Overall Q(N) is the distinct final transitions
        return {
            "N": N,
            "total_transitions_evaluated": total_transitions,
            "pass1_checkpoints": p1_q_metrics,
            "pass2_checkpoints": p2_q_metrics,
            "final_Q": final_q,
            "final_rho": final_rho,
            "distinct_final_hashes": len(distinct_final_hashes),
            "kill_condition_1_triggered": (final_rho > 0.95),
            "verdict": "KILL_FALSIFIED" if (final_rho > 0.95) else "SUBLINEAR_SIGNAL"
        }
