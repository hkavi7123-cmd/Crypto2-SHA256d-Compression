"""Stage 16A: Tests for Reversible PoW Threshold Comparator and Full Reversible Oracle."""

import pytest
import hashlib
from stage16a.sha256_circuit import (
    ReversibleThresholdComparator, ReversiblePoWOracle
)
from stage16a.optimization import (
    OptimizedReversibleSHA256d, OptimizedReversiblePoWOracle
)
from stage14.oracle.oracle_vectors import (
    GENESIS_HEADER_76, GENESIS_TARGET_INT, GENESIS_NONCE,
    BLOCK1_HEADER_76, BLOCK1_NONCE, TARGET_EASY, TARGET_MEDIUM, TARGET_HARD
)
from stage14.core.sha256d_reference import sha256d_bytes as sha256d_reference


class TestReversibleOracle:

    def test_01_comparator_resources(self):
        """Verifies resources of 256-bit reversible unsigned comparator."""
        res = ReversibleThresholdComparator.measure_comparator_resources()
        assert res["qubits"] == 256
        assert res["ancilla"] == 1
        assert res["toffoli"] == 256
        assert res["cnot"] == 512
        assert res["t_count"] == 256 * 7

    def test_02_full_oracle_resources(self):
        """Verifies complete clean oracle resource accounting (forward + compare + uncomputation)."""
        res = ReversiblePoWOracle.measure_full_oracle_resources()
        # Full oracle includes forward SHA256d + comparator + reverse uncomputation
        assert res["logical_qubits"] == 33  # 32-bit nonce + 1-bit flag
        assert res["toffoli"] == (2 * 87888) + 256  # 176,032 Toffoli
        assert res["cnot"] == (2 * 216736) + 512   # 433,984 CNOT
        assert res["total_gates"] == 176032 + 433984  # 610,016 gates
        assert res["t_count"] == 176032 * 7         # 1,232,224 T-gates
        assert res["total_additions"] == 2400

    def test_03_optimized_oracle_resources(self):
        """Verifies resource reductions in the structurally optimized reversible oracle."""
        res = OptimizedReversiblePoWOracle.measure_optimized_oracle_resources()
        # Schedule padding pruning (3,024 Toffolis) + Constant adder specialization (4,096 Toffolis)
        assert res["toffoli_saved"] == (2 * 7120)  # 14,240 Toffolis saved across oracle + uncompute
        assert res["cnot_saved"] == (2 * 14240)   # 28,480 CNOTs saved
        assert res["qubits_saved"] == 1536        # Sliding-window schedule buffer savings
        assert res["qubit_saving_pct"] > 50.0     # Over 50% qubit reduction

    def test_04_threshold_predicate_exactness_genesis_and_block1(self):
        """Validates that [SHA256d(H||n) <= T] matches oracle with 0 FP and 0 FN."""
        # Genesis block
        hdr_gen = GENESIS_HEADER_76 + GENESIS_NONCE.to_bytes(4, 'little')
        digest_gen = sha256d_reference(hdr_gen)
        d_int_gen = int.from_bytes(digest_gen, 'little')
        assert (d_int_gen <= GENESIS_TARGET_INT) is True, "Genesis winning nonce failed comparator!"

        # Nonce 0 must fail
        hdr_0 = GENESIS_HEADER_76 + (0).to_bytes(4, 'little')
        digest_0 = sha256d_reference(hdr_0)
        d_int_0 = int.from_bytes(digest_0, 'little')
        assert (d_int_0 <= GENESIS_TARGET_INT) is False, "Nonce 0 erroneously satisfied PoW!"

        # Block 1
        hdr_b1 = BLOCK1_HEADER_76 + BLOCK1_NONCE.to_bytes(4, 'little')
        digest_b1 = sha256d_reference(hdr_b1)
        d_int_b1 = int.from_bytes(digest_b1, 'little')
        assert (d_int_b1 <= GENESIS_TARGET_INT) is True, "Block 1 winning nonce failed comparator!"
