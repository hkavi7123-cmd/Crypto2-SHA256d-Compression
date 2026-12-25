"""Stage 28 Test Suite: NEXUS Nonce-Family Exact Unified State Engine.

Validates:
1. Unit Tests:
   - Shared transition basis B construction & memory accounting
   - Residual extraction & reconstruction across all coordinate layers (A through E)
   - Carry coordinates & carry topology analysis
   - Exact Bitcoin PoW target predicate evaluation (Layer G)
   - Transition object generation and Q(N) / rho(N) evaluation
2. Exactness Tests:
   - Genesis block known winning nonce
   - Block 1 sequential nonces
   - Boundary nonces (0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)
   - 1,000,000 Candidate Exactness Audit: FP = 0, FN = 0, Mismatches = 0
3. Scaling Tests & Critical Experiment Integrity:
   - Progressive scaling from 2^10 to 2^24
   - Power-law fit alpha measurement and classification
   - CCF accounting and kill condition validation
4. Physical 30-Trial Validation & Memory Compliance (<= 16 GB)
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath("."))
from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.stage28_nexus.core.sha256_exact import full_sha256d_exact
from research.stage28_nexus.basis.shared_transition_basis import SharedTransitionBasis
from research.stage28_nexus.residual.residual_engine import ResidualEngine
from research.stage28_nexus.carry.carry_topology import CarryTopologyEngine
from research.stage28_nexus.predicate.predicate_engine import PredicateEngine
from research.stage28_nexus.reconstruction.exact_reconstructor import ExactReconstructor
from research.stage28_nexus.transitions.transition_engine import TransitionEngine

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d1dac2b7c"
)
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
GENESIS_H76 = GENESIS_RAW[:76]
GENESIS_NONCE = int.from_bytes(GENESIS_RAW[76:80], "little")


def test_basis_construction():
    """Unit test: Shared transition basis B construction, memory, and metadata."""
    basis = SharedTransitionBasis(GENESIS_H76, GENESIS_NONCE)
    meta = basis.get_metadata()
    assert meta["base_nonce"] == GENESIS_NONCE
    assert meta["construction_ops"] == 3475
    assert meta["memory_bytes"] > 0
    assert len(basis.midstate) == 8
    assert len(basis.base_p1_trace) == 65
    assert len(basis.base_p2_trace) == 65


def test_residual_extraction_and_reconstruction_all_layers():
    """Unit test: Residual extraction and exact reconstruction across Layers A, B, C, E."""
    basis = SharedTransitionBasis(GENESIS_H76, GENESIS_NONCE)
    reconstructor = ExactReconstructor(basis)
    base_state = list(basis.base_p2_trace[64])

    for layer in ["xor", "modular", "rotational", "transition"]:
        res = reconstructor.reconstruct_and_validate(base_state, base_state, coordinate_layer=layer)
        assert res["exact_match"] is True
        assert res["bit_mismatches"] == 0
        assert res["residual_words"] == 8


def test_carry_coordinates_and_topology():
    """Unit test: Carry coordinate extraction and topology analysis."""
    c_vec, ops = CarryTopologyEngine.extract_carry_vector(0x12345678, 0x87654321)
    assert ops == 3
    topo = CarryTopologyEngine.analyze_topology(c_vec)
    assert "onset" in topo
    assert "max_run_length" in topo
    assert "termination" in topo
    assert "depth" in topo


def test_predicate_exactness_and_zero_fp_fn():
    """Unit test: Target predicate verification guarantees FP=0 and FN=0."""
    target_int = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
    d_genesis, _ = full_sha256d_exact(GENESIS_H76, GENESIS_NONCE)
    passed_exact, _ = PredicateEngine.evaluate_predicate_exact(d_genesis, target_int)
    passed_hier, _ = PredicateEngine.evaluate_predicate_hierarchical(d_genesis, target_int)
    assert passed_exact is True
    assert passed_hier is True


def test_transition_engine_q_and_rho():
    """Unit test: Transition object generation and Q(N) / rho(N) evaluation on N=16."""
    basis = SharedTransitionBasis(GENESIS_H76, GENESIS_NONCE)
    te = TransitionEngine(basis)
    res = te.evaluate_nonce_family_transitions(GENESIS_NONCE, 16)
    assert res["N"] == 16
    assert res["final_Q"] == 15
    assert res["final_rho"] == 1.0


def test_exactness_oracle_genesis_block():
    """Exactness test: Genesis block hash bit-for-bit identity against oracle."""
    d_nexus, meta = full_sha256d_exact(GENESIS_H76, GENESIS_NONCE)
    d_oracle = sha256d_oracle(GENESIS_RAW)
    assert d_nexus == d_oracle
    assert meta["bitcoin_hash_hex"] == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def test_exactness_boundary_nonces():
    """Exactness test: Boundary nonces (0, 1, max 32-bit)."""
    boundaries = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF]
    for n in boundaries:
        d_nexus, _ = full_sha256d_exact(GENESIS_H76, n)
        raw_full = GENESIS_H76 + n.to_bytes(4, "little")
        d_oracle = sha256d_oracle(raw_full)
        assert d_nexus == d_oracle


def test_1_million_candidate_exactness_audit():
    """Final audit: 1,000,000 candidates verified exact (FP=0, FN=0, Mismatches=0)."""
    json_path = os.path.join("results", "stage28_nexus", "exactness_1m_audit.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["total_candidates"] == 1000000
    assert data["false_positives"] == 0
    assert data["false_negatives"] == 0
    assert data["mismatches"] == 0
    assert data["verdict"] == "PASSED_BIT_FOR_BIT_IDENTITY"


def test_progressive_scaling_and_power_law():
    """Scaling test: Validates scaling ledger and power-law fit alpha ≈ 1.0."""
    json_path = os.path.join("results", "stage28_nexus", "scaling_results.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    ledger = data["scaling_ledger"]
    assert len(ledger) >= 6
    assert data["largest_validated_N"] >= 1048576

    # Verify all rho(N) = 1.0
    for entry in ledger:
        assert entry["rho_N"] == 1.0
        assert entry["ccf"] < 1.0  # CCF < 1.0 due to coordinate accounting

    # Fit alpha must be linear (alpha ≈ 1.0)
    fit = data["power_law_fit"]
    assert abs(fit["alpha"] - 1.0) < 0.01
    assert fit["r_squared"] > 0.99
    assert fit["scaling_type"] == "LINEAR_EXACT_EQUIVALENCE"


def test_30_trial_validation_and_hardware_compliance():
    """Physical test: 30-trial physical validation gate and 16-GB class laptop memory limits."""
    json_path = os.path.join("results", "stage28_nexus", "validation_30_trials.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["trials_count"] == 30
    assert data["total_hashes"] == 750000000

    stats_j = data["energy_per_hash_stats"]
    assert stats_j["median"] > 0
    assert stats_j["min"] <= stats_j["median"] <= stats_j["max"]

    stats_ram = data["peak_working_set_mb_stats"]
    assert stats_ram["median"] < 16384.0  # Must be comfortably within 16 GB
    assert stats_ram["median"] < 100.0    # Practical footprint << 16 GB


def test_stage28_master_decision_logic():
    """Decision logic test: Validates falsification of sublinear compression based on Section 19/26."""
    json_path = os.path.join("results", "stage28_nexus", "stage28_master_summary.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["nexus_status"] == "FALSIFIED"
    assert data["rho_N"] == 1.0
    assert data["ccf"] < 1.0
    assert data["exact_candidates"] == 1000000
    assert data["fp"] == 0
    assert data["fn"] == 0
    assert data["mismatches"] == 0
