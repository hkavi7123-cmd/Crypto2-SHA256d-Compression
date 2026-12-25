"""Stage 16A: Rigorous Tests for Reversible Primitives and Reversibility Invariants."""

import pytest
import random
from stage16a.circuit import ReversibleCircuit
from stage16a.primitives import (
    build_rev_ch_bit, build_rev_maj_bit, build_rev_ch32, build_rev_maj32,
    build_rev_sigma0_32, build_rev_sigma1_32, build_rev_sigma0_small_32, build_rev_sigma1_small_32,
    build_cuccaro_adder_32, build_rev_constant_add32
)
from combined_audit.combined_pipeline import (
    rotr, shr, ch as classical_ch, maj as classical_maj,
    Sigma0 as classical_Sigma0, Sigma1 as classical_Sigma1,
    sigma0 as classical_sigma0, sigma1 as classical_sigma1
)


def int_to_bitlist(val: int, width: int = 32) -> list:
    """Converts integer into list of 0/1 bits (LSB at index 0)."""
    return [(val >> i) & 1 for i in range(width)]


def bitlist_to_int(bits: list) -> int:
    """Converts list of bits (LSB at index 0) into integer."""
    val = 0
    for i, b in enumerate(bits):
        val |= (b << i)
    return val


class TestReversiblePrimitives:

    def test_01_ch_bit_truth_table_and_reversibility(self):
        """Verifies Ch bit against classical truth table for all 8 input combinations."""
        for x in [0, 1]:
            for y in [0, 1]:
                for z in [0, 1]:
                    for initial_out in [0, 1]:
                        qc = ReversibleCircuit(5)
                        # q0=x, q1=y, q2=z, q3=out, q4=ancilla
                        build_rev_ch_bit(qc, 0, 1, 2, 3, 4)

                        init_state = [x, y, z, initial_out, 0]
                        fwd_state = qc.execute(init_state)

                        # Classical Ch:
                        expected_ch = (x & y) ^ ((1 - x) & z)
                        expected_out = initial_out ^ expected_ch

                        assert fwd_state[3] == expected_out, f"Ch output mismatch for ({x},{y},{z})"
                        assert fwd_state[4] == 0, "Ancilla was not cleanly uncomputed to 0!"

                        # Reversibility test:
                        inv_qc = qc.inverse()
                        rev_state = inv_qc.execute(fwd_state)
                        assert rev_state == init_state, "Inverse circuit failed to reconstruct initial state!"

    def test_02_maj_bit_truth_table_and_reversibility(self):
        """Verifies Maj bit against classical truth table for all 8 input combinations."""
        for x in [0, 1]:
            for y in [0, 1]:
                for z in [0, 1]:
                    for initial_out in [0, 1]:
                        qc = ReversibleCircuit(5)
                        build_rev_maj_bit(qc, 0, 1, 2, 3, 4)

                        init_state = [x, y, z, initial_out, 0]
                        fwd_state = qc.execute(init_state)

                        # Classical Maj:
                        expected_maj = (x & y) ^ (x & z) ^ (y & z)
                        expected_out = initial_out ^ expected_maj

                        assert fwd_state[3] == expected_out, f"Maj output mismatch for ({x},{y},{z})"
                        assert fwd_state[4] == 0, "Ancilla was not cleanly uncomputed to 0!"

                        # Reversibility test:
                        inv_qc = qc.inverse()
                        rev_state = inv_qc.execute(fwd_state)
                        assert rev_state == init_state, "Inverse circuit failed to reconstruct initial state!"

    def test_03_ch32_and_maj32_randomized(self):
        """Tests 32-bit Ch and Maj against classical Python functions on 100 random words."""
        rng = random.Random(42)
        for _ in range(100):
            x = rng.randint(0, 0xFFFFFFFF)
            y = rng.randint(0, 0xFFFFFFFF)
            z = rng.randint(0, 0xFFFFFFFF)

            # Test Ch32
            qc_ch = ReversibleCircuit()
            rx = qc_ch.allocate_register(32, "x")
            ry = qc_ch.allocate_register(32, "y")
            rz = qc_ch.allocate_register(32, "z")
            rout = qc_ch.allocate_register(32, "out")
            anc = qc_ch.allocate_qubit("anc", is_ancilla=True)

            build_rev_ch32(qc_ch, rx, ry, rz, rout, anc)
            init_state = int_to_bitlist(x) + int_to_bitlist(y) + int_to_bitlist(z) + [0]*32 + [0]
            fwd_state = qc_ch.execute(init_state)

            out_val = bitlist_to_int(fwd_state[96:128])
            expected_ch = classical_ch(x, y, z)
            assert out_val == expected_ch, f"Ch32 mismatch: {hex(out_val)} vs {hex(expected_ch)}"
            assert fwd_state[128] == 0, "Ch32 ancilla not zero!"

            # Test Maj32
            qc_maj = ReversibleCircuit()
            rx = qc_maj.allocate_register(32, "x")
            ry = qc_maj.allocate_register(32, "y")
            rz = qc_maj.allocate_register(32, "z")
            rout = qc_maj.allocate_register(32, "out")
            anc = qc_maj.allocate_qubit("anc", is_ancilla=True)

            build_rev_maj32(qc_maj, rx, ry, rz, rout, anc)
            fwd_state_maj = qc_maj.execute(init_state)

            out_maj_val = bitlist_to_int(fwd_state_maj[96:128])
            expected_maj = classical_maj(x, y, z)
            assert out_maj_val == expected_maj, f"Maj32 mismatch: {hex(out_maj_val)} vs {hex(expected_maj)}"
            assert fwd_state_maj[128] == 0, "Maj32 ancilla not zero!"

    def test_04_sigma_functions(self):
        """Tests Sigma0, Sigma1, sigma0, sigma1 against classical rotation functions."""
        rng = random.Random(1337)
        for _ in range(50):
            val = rng.randint(0, 0xFFFFFFFF)

            # Sigma0
            qc = ReversibleCircuit()
            rx = qc.allocate_register(32, "x")
            rout = qc.allocate_register(32, "out")
            build_rev_sigma0_32(qc, rx, rout)
            st = qc.execute(int_to_bitlist(val) + [0]*32)
            assert bitlist_to_int(st[32:64]) == classical_Sigma0(val)

            # Sigma1
            qc = ReversibleCircuit()
            rx = qc.allocate_register(32, "x")
            rout = qc.allocate_register(32, "out")
            build_rev_sigma1_32(qc, rx, rout)
            st = qc.execute(int_to_bitlist(val) + [0]*32)
            assert bitlist_to_int(st[32:64]) == classical_Sigma1(val)

            # sigma0
            qc = ReversibleCircuit()
            rx = qc.allocate_register(32, "x")
            rout = qc.allocate_register(32, "out")
            build_rev_sigma0_small_32(qc, rx, rout)
            st = qc.execute(int_to_bitlist(val) + [0]*32)
            assert bitlist_to_int(st[32:64]) == classical_sigma0(val)

            # sigma1
            qc = ReversibleCircuit()
            rx = qc.allocate_register(32, "x")
            rout = qc.allocate_register(32, "out")
            build_rev_sigma1_small_32(qc, rx, rout)
            st = qc.execute(int_to_bitlist(val) + [0]*32)
            assert bitlist_to_int(st[32:64]) == classical_sigma1(val)

    def test_05_cuccaro_adder_32_reversibility_and_correctness(self):
        """Tests 32-bit Cuccaro in-place modular adder against (a + b) mod 2^32."""
        rng = random.Random(777)
        # Test boundary values
        test_pairs = [
            (0, 0), (1, 1), (0xFFFFFFFF, 1), (0x7FFFFFFF, 1),
            (0x12345678, 0x87654321), (0xFFFFFFFF, 0xFFFFFFFF)
        ] + [(rng.randint(0, 0xFFFFFFFF), rng.randint(0, 0xFFFFFFFF)) for _ in range(50)]

        for a, b in test_pairs:
            qc = ReversibleCircuit()
            ra = qc.allocate_register(32, "a")
            rb = qc.allocate_register(32, "b")
            c_in = qc.allocate_qubit("cin", is_ancilla=True)

            build_cuccaro_adder_32(qc, ra, rb, c_in)

            init_state = int_to_bitlist(a) + int_to_bitlist(b) + [0]
            fwd_state = qc.execute(init_state)

            res_a = bitlist_to_int(fwd_state[0:32])
            res_b = bitlist_to_int(fwd_state[32:64])
            res_cin = fwd_state[64]

            expected_sum = (a + b) & 0xFFFFFFFF
            assert res_a == a, "Register A was modified!"
            assert res_b == expected_sum, f"Sum mismatch: {hex(res_b)} != {hex(expected_sum)}"
            assert res_cin == 0, "Carry-in ancilla was not restored to 0!"

            # Test exact reversibility: Inverse must reconstruct original (a, b)
            inv_qc = qc.inverse()
            rev_state = inv_qc.execute(fwd_state)
            assert rev_state == init_state, "Inverse adder failed to reconstruct original inputs!"
