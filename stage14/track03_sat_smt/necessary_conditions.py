"""Track 03: Necessary Condition Derivation & Analysis."""

from typing import List, Dict, Any, Tuple
import z3
from ..core.sha256_reference import SHA256_IV, SHA256_K
from .constraint_builder import SHA256Z3Builder


class NecessaryConditionDeriver:
    """Uses SMT/Z3 to discover or prove absence of cheap necessary conditions on candidate nonces."""

    @classmethod
    def test_reduced_round_necessary_bit_condition(
        cls,
        rounds: int,
        target_msb_zero: bool = True
    ) -> Dict[str, Any]:
        """Tests whether requiring the MSB of round output state to be 0 implies any bit of nonce is fixed."""
        solver, nonce, states = SHA256Z3Builder.build_reduced_round_model(
            num_rounds=rounds,
            iv=SHA256_IV,
            k_constants=SHA256_K
        )

        last_state = states[-1]
        target_bit = z3.Extract(31, 31, last_state['a'])

        if target_msb_zero:
            solver.add(target_bit == 0)

        # Check if any bit of nonce is forced to a constant 0 or 1
        forced_bits = {}
        for b in range(32):
            nonce_bit = z3.Extract(b, b, nonce)

            # Check if nonce_bit CAN be 0
            solver.push()
            solver.add(nonce_bit == 0)
            can_be_0 = (solver.check() == z3.sat)
            solver.pop()

            # Check if nonce_bit CAN be 1
            solver.push()
            solver.add(nonce_bit == 1)
            can_be_1 = (solver.check() == z3.sat)
            solver.pop()

            if can_be_0 and not can_be_1:
                forced_bits[b] = 0
            elif can_be_1 and not can_be_0:
                forced_bits[b] = 1

        return {
            "rounds": rounds,
            "target_msb_zero": target_msb_zero,
            "forced_nonce_bits": forced_bits,
            "has_cheap_necessary_condition": len(forced_bits) > 0
        }
