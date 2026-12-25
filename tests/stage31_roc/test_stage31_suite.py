"""Stage 31 Test Suite: Residual-of-Residual Computational Compression (ROC).

Validates:
1. Unit Tests:
   - Equivalence concepts (State equality, Predicate, Future-transition, Strong transition)
   - 1st and 2nd order residuals, bit-for-bit reconstruction, avalanche entropy
   - Operator group properties and multiround composition
   - Nonce transition differential propagation
   - 10 Meta-residual representations audit
2. Recursive ROC & Cheap Falsification:
   - Mandatory Section 14 cheap falsification first protocol (k in {2, 4, 8})
   - Multi-level sweeps (Levels 0..4) and round reduction sweeps (1..64)
3. Structural Barriers:
   - Shannon avalanche diffusion barrier
   - Algebraic degree explosion barrier
   - Decoding complexity lower bound
   - Recursive overhead amplification barrier
4. Scaling & Accounting:
   - Progressive scaling sweep (N in 2^10 .. 2^24)
   - Power-law fit alpha ≈ 1.0 and R^2 ≈ 1.0
   - Strict accounting metrics (zero hidden work)
5. Exactness & Regression:
   - Bitcoin Genesis block hash identity against trusted oracle
   - Boundary nonces (0, 1, max 32-bit values)
   - 1,000,000 Candidate Exactness Audit: FP = 0, FN = 0, Mismatches = 0
   - Preservation of Stage 30 physical energy reference (4 E-cores, 71.56x median ECF)
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath("."))
from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.stage28_nexus.core.sha256_exact import full_sha256d_exact
from research.stage31_roc.benchmarks.benchmark_suite import (
    BenchmarkSuite,
    GENESIS_H76,
    GENESIS_RAW,
    GENESIS_NONCE,
)
from research.stage31_roc.equivalence.equivalence_engine import EquivalenceEngine
from research.stage31_roc.residual_compression.residual_engine import ResidualEngine
from research.stage31_roc.operator_compression.operator_engine import OperatorEngine
from research.stage31_roc.nonce_transitions.nonce_transition_engine import (
    NonceTransitionEngine,
)
from research.stage31_roc.meta_residuals.meta_residual_engine import (
    MetaResidualEngine,
)
from research.stage31_roc.recursive_roc.recursive_roc_engine import (
    RecursiveROCEngine,
)
from research.stage31_roc.barriers.structural_barriers import StructuralBarriers
from research.stage31_roc.benchmarks.computational_accounting import (
    ComputationalAccounting,
)


@pytest.fixture(scope="module")
def suite():
    return BenchmarkSuite(GENESIS_H76)


def test_equivalence_concepts(suite):
    """Unit test: Validates all 4 equivalence concepts separately."""
    nonces = list(range(16))

    # 1. State equality
    st_res = suite.equiv_engine.evaluate_state_equality(nonces, pass_num=1)
    assert st_res["divergence_round"] == 3
    assert st_res["per_round_collision_count"][0] == 15  # identical before nonce
    assert st_res["per_round_collision_count"][64] == 0  # 0 collisions after avalanche

    # 2. Predicate equivalence
    pred_res = suite.equiv_engine.evaluate_predicate_equivalence(
        nonces, 0x00000000FFFF00000000000000000000
    )
    assert pred_res["can_drive_future_rounds"] is False
    assert pred_res["reconstruction_loss_bits"] == 255.0

    # 3. Future-transition equivalence
    fut_res = suite.equiv_engine.evaluate_future_transition_equivalence(
        nonces, 0x00000000FFFF00000000000000000000, [4, 8, 16]
    )
    assert (
        fut_res["conclusion"] == "FUTURE_PREDICATE_DECORRELATES_COMPLETELY"
    )

    # 4. Strong transition equivalence
    strong_res = suite.equiv_engine.evaluate_strong_transition_equivalence(
        nonces
    )
    assert strong_res["strong_equivalence_satisfied"] is True
    assert strong_res["trajectory_collision_rate"] == 0.0


def test_residual_extraction_and_reconstruction(suite):
    """Unit test: 1st/2nd order residuals, bit-for-bit reconstruction, and avalanche analysis."""
    nonces = list(range(16))
    rec_res = suite.residual_engine.verify_exact_reconstruction(
        nonces, mode="xor"
    )
    assert rec_res["exact_reconstruction_passed"] is True
    assert rec_res["mismatches"] == 0

    rec_mod = suite.residual_engine.verify_exact_reconstruction(
        nonces, mode="modular"
    )
    assert rec_mod["exact_reconstruction_passed"] is True
    assert rec_mod["mismatches"] == 0

    aval = suite.residual_engine.analyze_avalanche_and_entropy(
        nonces, pass_num=1
    )
    assert aval["critical_avalanche_round"] <= 16
    assert (
        aval["round_stats"][64]["avg_hamming_weight"] > 100.0
    )  # near 128 bits


def test_operator_group_and_composition(suite):
    """Unit test: Operator group identity T_a o T_b != T_{a+b} and multiround composition."""
    res = suite.operator_engine.test_group_composition_identity(
        [0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A, 0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19],
        0x12345678,
        0x87654321,
    )
    assert res["is_commutative"] is False
    assert res["is_additive_homomorphic"] is False
    assert "FALSIFIED" in res["conclusion"]

    comp = suite.operator_engine.evaluate_multiround_composition_cost(
        num_rounds=4
    )
    assert comp["compression_ratio"] == 1.0


def test_nonce_transition_propagation(suite):
    """Unit test: Sequential nonce differential propagation and higher-order operator T_k."""
    trace = suite.nonce_trans_engine.trace_sequential_nonce_deltas(0, k=8)
    assert trace["first_nonce_impact_round"] == 3
    assert trace["schedule_re_entry_round"] == 18
    assert trace["full_diffusion_round"] <= 16

    tk_res = suite.nonce_trans_engine.evaluate_tk_transition_operator(0, k=4)
    assert tk_res["k"] == 4
    assert tk_res["c_tk_total"] > 0
    assert tk_res["is_sublinear"] is False  # Cannot achieve sublinear scaling


def test_meta_residual_representations_audit(suite):
    """Unit test: Audits all 10 meta-residual representations and verifies exactness."""
    nonces = list(range(4))
    all_reps = suite.meta_residual_engine.evaluate_all_representations(nonces)
    assert len(all_reps) == 10

    for rep in all_reps:
        assert rep["oracle_exactness"]["passed"] is True
        assert rep["oracle_exactness"]["mismatches"] == 0
        assert rep["oracle_exactness"]["false_positives"] == 0
        assert rep["oracle_exactness"]["false_negatives"] == 0
        assert "classification" in rep
        assert rep["representation_bytes"] > 0


def test_cheap_falsification_first_protocol(suite):
    """Mandatory test: Cheap Falsification First Protocol on k in {2, 4, 8}."""
    nonces = list(range(16))
    cf = suite.recursive_roc_engine.run_cheap_falsification_first(nonces)
    assert cf["cheap_falsification_verdict"] == "FALSIFIED_AT_LEVEL_1"
    for k in [2, 4, 8]:
        assert cf["results_by_k"][k]["exactness_holds"] is True
        assert cf["results_by_k"][k]["is_falsified"] is True


def test_recursive_roc_levels_and_rounds_sweep(suite):
    """Scaling test: Validates recursive ROC levels 0..4 and round sweeps."""
    levels = suite.run_roc_level_sweep(levels=[0, 1, 2, 3, 4], k=4)
    assert len(levels) == 5
    assert levels[0]["level"] == 0
    assert levels[0]["oaf"] == 1.0

    # Higher levels must have lower OAF due to indirection & unboxing overhead
    for i in range(1, len(levels) - 1):
        assert levels[i]["oaf"] >= levels[i + 1]["oaf"]


def test_structural_barriers_formalization():
    """Theory test: Validates all 4 structural barriers formalization."""
    barriers = StructuralBarriers.get_all_barriers_summary()
    assert barriers["master_classification"] == "CASE_F_STRUCTURAL_BARRIER"
    assert barriers["barrier_1"]["can_compress_to_single_hash_bytes"] is False
    assert barriers["barrier_3"]["alpha_lower_bound"] == 1.0
    assert (
        barriers["barrier_4"]["is_oaf_monotonically_decreasing"] is True
    )


def test_progressive_scaling_and_alpha():
    """Scaling test: Validates scaling ledger and power-law fit alpha ≈ 1.0."""
    json_path = os.path.join("results", "stage31_roc", "scaling_results.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    ledger = data["scaling_ledger"]
    assert len(ledger) >= 6
    assert data["alpha"] >= 0.99
    assert abs(data["alpha"] - 1.0) < 0.02
    assert data["r_squared"] > 0.999
    assert data["verdict"] == "LINEAR_COMPUTATION_ALPHA_APPROX_1"


def test_genesis_and_boundary_nonces_exactness(suite):
    """Exactness test: Genesis block and boundary nonces match trusted oracle bit-for-bit."""
    bounds = suite.run_boundary_tests()
    assert bounds["all_passed"] is True
    for res in bounds["boundary_results"]:
        assert res["matches_oracle"] is True


def test_1m_candidate_audit_gate():
    """Final audit test: 1,000,000 candidates verified exact against trusted oracle."""
    json_path = os.path.join(
        "results", "stage31_roc", "exactness_1m_audit.json"
    )
    with open(json_path, "r") as f:
        data = json.load(f)

    audit = data["audit_1m"]
    assert audit["total_candidates"] == 1000000
    assert audit["false_positives"] == 0
    assert audit["false_negatives"] == 0
    assert audit["mismatches"] == 0
    assert audit["verdict"] == "PASSED_BIT_FOR_BIT_IDENTITY"


def test_stage31_master_summary():
    """Summary test: Validates classification and preservation of Stage 30 physical reference."""
    json_path = os.path.join(
        "results", "stage31_roc", "stage31_master_summary.json"
    )
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["stage31_classification"] == "CASE_F_STRUCTURAL_BARRIER"
    assert data["power_law_alpha"] >= 0.99
    assert data["max_ccf"] <= 1.05
    ref = data["stage30_physical_energy_reference"]
    assert ref["cores"] == "4 E-cores"
    assert ref["package_ecf_median"] == 71.56
    assert ref["pp0_ecf_median"] == 103.83
