"""Stage 16A: Rigorous Reversibility Invariant Tests: Forward(x) -> y, Reverse(y) -> x."""

import pytest
import random
from stage16a.circuit import ReversibleCircuit
from stage16a.primitives import (
    build_cuccaro_adder_32, build_rev_ch_bit, build_rev_maj_bit,
    build_rev_ch32, build_rev_maj32, build_rev_constant_add32
)


def int_to_bitlist(val: int, width: int = 32) -> list:
    return [(val >> i) & 1 for i in range(width)]


class TestReversibilityInvariants:

    def test_01_adder_reversibility_randomized_50_trials(self):
        """Validates that for any (a, b), Inverse(Adder(a, b)) exactly recovers (a, b) and restores ancilla."""
        rng = random.Random(2026)
        reconstruction_mismatches = 0

        for _ in range(50):
            a = rng.randint(0, 0xFFFFFFFF)
            b = rng.randint(0, 0xFFFFFFFF)

            qc = ReversibleCircuit()
            ra = qc.allocate_register(32, "a")
            rb = qc.allocate_register(32, "b")
            cin = qc.allocate_qubit("cin", is_ancilla=True)

            build_cuccaro_adder_32(qc, ra, rb, cin)

            init_state = int_to_bitlist(a) + int_to_bitlist(b) + [0]
            fwd_state = qc.execute(init_state)

            inv_qc = qc.inverse()
            rev_state = inv_qc.execute(fwd_state)

            if rev_state != init_state:
                reconstruction_mismatches += 1

        assert reconstruction_mismatches == 0, f"Found {reconstruction_mismatches} reconstruction mismatches!"

    def test_02_constant_adder_reversibility(self):
        """Validates reversibility of in-place constant addition."""
        rng = random.Random(31415)
        for _ in range(30):
            b = rng.randint(0, 0xFFFFFFFF)
            K = rng.randint(0, 0xFFFFFFFF)

            qc = ReversibleCircuit()
            rb = qc.allocate_register(32, "b")
            rk = qc.allocate_register(32, "k", is_ancilla=True)
            cin = qc.allocate_qubit("cin", is_ancilla=True)

            build_rev_constant_add32(qc, rb, K, rk, cin)

            init_state = int_to_bitlist(b) + [0]*32 + [0]
            fwd_state = qc.execute(init_state)

            # Both rk and cin ancillae must be cleanly restored to 0
            assert fwd_state[32:64] == [0]*32, "Constant register ancillae not zero!"
            assert fwd_state[64] == 0, "Carry ancilla not zero!"

            inv_qc = qc.inverse()
            rev_state = inv_qc.execute(fwd_state)
            assert rev_state == init_state, "Constant adder inverse failed!"

    def test_03_ch32_maj32_full_reconstruction(self):
        """Validates exact round-trip reconstruction for 32-bit Ch and Maj."""
        rng = random.Random(888)
        for _ in range(25):
            x = rng.randint(0, 0xFFFFFFFF)
            y = rng.randint(0, 0xFFFFFFFF)
            z = rng.randint(0, 0xFFFFFFFF)

            qc = ReversibleCircuit()
            rx = qc.allocate_register(32, "x")
            ry = qc.allocate_register(32, "y")
            rz = qc.allocate_register(32, "z")
            rout = qc.allocate_register(32, "out")
            anc = qc.allocate_qubit("anc", is_ancilla=True)

            build_rev_ch32(qc, rx, ry, rz, rout, anc)
            build_rev_maj32(qc, rx, ry, rz, rout, anc)

            init_state = int_to_bitlist(x) + int_to_bitlist(y) + int_to_bitlist(z) + [0]*32 + [0]
            fwd_state = qc.execute(init_state)
            assert fwd_state[128] == 0, "Ancilla dirty after forward pass!"

            inv_qc = qc.inverse()
            rev_state = inv_qc.execute(fwd_state)
            assert rev_state == init_state, "Failed round-trip reconstruction for Ch32 + Maj32!"
