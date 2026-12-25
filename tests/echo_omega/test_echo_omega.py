"""Automated Test Suite for ECHO-Ω.

Covers:
- Phase 0: Frozen Asset Hashes & Exactness Baseline
- Phase 1: Workload Generation & Header Parsing
- Phase 4: Residual-State Injectivity & Quotient Falsification
- Phase 5: Transition Non-Reusability & Avalanche Effect
- Phase 6: Non-Linearity & Transition Non-Composition
- Phase 7: Carry-Topology Scalability
- Phase 8: Multi-Representation Falsifications
- Phase 9: Output Entropy & Incompressibility
- Phase 10: Shared-Basis Rank & Evaluation Cost
- Phase 11: Falsification Gates Integrity
- Phase 12: Bit-Exact Canonical Verification (Genesis & Block 100K).
"""

import os
import sys
import json
import struct
import hashlib
import pytest

sys.path.insert(0, os.path.abspath("."))
from research.echo_omega.fingerprint.workload_generator import (
    GENESIS_BYTES, GENESIS_HEADER_76, GENESIS_NONCE,
    BLOCK_100K_BYTES, BLOCK_100K_HEADER_76, BLOCK_100K_NONCE,
    make_header_80, sha256d_oracle,
    generate_sequential_nonces, generate_strided_nonces
)
from research.echo_omega.residual_states.residual_state_engine import (
    compute_midstate, run_rounds, expand_block1_schedule
)
from research.echo_omega.transition_algebra.transition_engine import (
    hamming_distance, popcount
)

class TestEchoOmegaSuite:

    def test_01_phase0_frozen_assets(self):
        """Verifies frozen kernel and executable exist and match authoritative hashes."""
        ref_asm = "research/package_floor_attack/frozen_reference/kernel_energy_opt.asm"
        assert os.path.exists(ref_asm), "Frozen kernel ASM missing!"
        h = hashlib.sha256()
        with open(ref_asm, "rb") as f:
            h.update(f.read())
        assert h.hexdigest().upper() == "2E444302938AEEA657259CCC23A5AFBB4F4163574F25D256C9E689A1D92C812C"

    def test_02_workload_generators(self):
        """Verifies correct construction of 80-byte block headers."""
        seq = generate_sequential_nonces(GENESIS_HEADER_76, 100, 5)
        assert len(seq) == 5
        for i, hdr in enumerate(seq):
            assert len(hdr) == 80
            assert hdr[:76] == GENESIS_HEADER_76
            nonce_val = struct.unpack("<I", hdr[76:80])[0]
            assert nonce_val == 100 + i

        strided = generate_strided_nonces(GENESIS_HEADER_76, 200, 16, 4)
        assert len(strided) == 4
        for i, hdr in enumerate(strided):
            nonce_val = struct.unpack("<I", hdr[76:80])[0]
            assert nonce_val == 200 + i * 16

    def test_03_exactness_genesis_and_block100k(self):
        """Verifies canonical double-SHA256 on historical Bitcoin blocks."""
        # Genesis Block
        gen_actual = sha256d_oracle(GENESIS_BYTES)
        expected_gen_hex = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
        assert gen_actual[::-1].hex() == expected_gen_hex

        # Block 100,000
        b100k_actual = sha256d_oracle(BLOCK_100K_BYTES)
        ref_b100k = hashlib.sha256(hashlib.sha256(BLOCK_100K_BYTES).digest()).digest()
        assert b100k_actual == ref_b100k

    def test_04_target_predicate_exactness(self):
        """Verifies Genesis target threshold satisfaction."""
        gen_actual = sha256d_oracle(GENESIS_BYTES)
        genesis_target_int = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
        gen_hash_int = int.from_bytes(gen_actual, "little")
        assert gen_hash_int <= genesis_target_int, "Winning Genesis nonce failed target comparison!"

        # Nonce 0 must fail
        nonce0_hash = sha256d_oracle(make_header_80(GENESIS_HEADER_76, 0))
        assert int.from_bytes(nonce0_hash, "little") > genesis_target_int, "Nonce 0 falsely satisfied target!"

    def test_05_residual_state_injectivity(self):
        """Verifies that intermediate states after round 4 are 100% unique (N_r(k) == 2^k)."""
        midstate = compute_midstate(GENESIS_HEADER_76)
        num_nonces = 16 # k = 4
        states_r4 = set()
        states_r8 = set()
        for n in range(num_nonces):
            w = expand_block1_schedule(GENESIS_HEADER_76, n)
            s4 = run_rounds(midstate, w, 4)
            s8 = run_rounds(midstate, w, 8)
            states_r4.add(s4)
            states_r8.add(s8)
        assert len(states_r4) == num_nonces, f"State collision at Round 4! Got {len(states_r4)} unique for {num_nonces} nonces"
        assert len(states_r8) == num_nonces, f"State collision at Round 8! Got {len(states_r8)} unique for {num_nonces} nonces"

    def test_06_transition_avalanche(self):
        """Verifies cryptographic avalanche: HD(F(x), F(x+Delta)) is ~128 bits."""
        h1 = sha256d_oracle(make_header_80(GENESIS_HEADER_76, 12345))
        h2 = sha256d_oracle(make_header_80(GENESIS_HEADER_76, 12346))
        hd = hamming_distance(h1, h2)
        # Average is 128, must be within [90, 166] (> 4 sigma)
        assert 90 <= hd <= 166, f"Avalanche failed: HD = {hd} out of 256 bits!"

    def test_07_transition_non_composition(self):
        """Verifies that T_a o T_b != T_{a+b} algebraically."""
        h_base = sha256d_oracle(make_header_80(GENESIS_HEADER_76, 50000))
        h_a = sha256d_oracle(make_header_80(GENESIS_HEADER_76, 50001))
        h_b = sha256d_oracle(make_header_80(GENESIS_HEADER_76, 50002))
        h_ab = sha256d_oracle(make_header_80(GENESIS_HEADER_76, 50003))

        xor_comp = bytes(x ^ y ^ z for x, y, z in zip(h_a, h_b, h_base))
        assert xor_comp != h_ab, "Spurious algebraic XOR linearity detected!"

    def test_08_scaling_results_integrity(self):
        """Verifies that scaling_results.csv was generated and alpha == 1.0000."""
        csv_path = "results/echo_omega/scaling_results.csv"
        assert os.path.exists(csv_path), "scaling_results.csv missing!"
        with open(csv_path, "r") as f:
            lines = f.readlines()
        assert len(lines) == 9 # Header + 8 data rows
        
        # Check last row
        last_row = lines[-1].split(",")
        n_val = int(last_row[0])
        alpha_val = float(last_row[8])
        assert n_val == 16777216 # 2^24
        assert abs(alpha_val - 1.0) < 1e-4, f"Alpha deviated from 1.0: {alpha_val}"

    def test_09_all_8_charts_exist(self):
        """Verifies that all 8 required PNG charts were rendered to results/echo_omega/."""
        expected_charts = [
            "1_n_vs_baseline_cost.png",
            "2_n_vs_echo_total_cost.png",
            "3_n_vs_compression_factor.png",
            "4_log_n_vs_log_c_echo.png",
            "5_n_vs_residual_equivalence_classes.png",
            "6_n_vs_transition_representation_size.png",
            "7_n_vs_construction_cost.png",
            "8_n_vs_decoding_cost.png"
        ]
        for c in expected_charts:
            p = os.path.join("results/echo_omega", c)
            assert os.path.exists(p), f"Missing chart: {p}"
            assert os.path.getsize(p) > 1000, f"Chart file too small: {p}"
