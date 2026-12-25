"""Tests for Track 01: Non-Sequential Nonce Lattices."""

from ..track01_nonce_lattices.lattice_generator import LatticeGenerator
from ..track01_nonce_lattices.lattice_patterns import LatticePatternAnalyzer
from ..track01_nonce_lattices.lattice_validator import LatticeValidator
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import TARGET_EASY


def test_lattice_generator():
    arith = LatticeGenerator.arithmetic_lattice(10, 5, 100)
    assert len(arith) == 100
    assert arith[0] == 10
    assert arith[1] == 15

    coset = LatticeGenerator.dyadic_coset(0, 4, 32)
    assert len(coset) == 32
    assert all((n & 0xF) == 0 for n in coset)

    partition = LatticeGenerator.modular_residue_partition(8, 64)
    assert len(partition) == 8
    assert sum(len(v) for v in partition.values()) == 64


def test_lattice_patterns():
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    analyzer = LatticePatternAnalyzer(oracle)

    pts = LatticeGenerator.affine_subspace_basis(dim=4, base=123)
    res = analyzer.analyze_digest_msw_distribution(pts)
    assert res["count"] == 16
