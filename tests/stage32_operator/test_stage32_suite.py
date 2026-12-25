"""Stage 32 Test Suite: Exact Operator-Family Computational Compression.

Validates all 10 research tracks, exactness against the canonical reference oracle,
power-law scaling exponent alpha ≈ 1.0, and 1,000,000 candidate audit integrity.
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath("."))
from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.stage28_nexus.core.sha256_exact import full_sha256d_exact
from research.stage32_operator.benchmarks.benchmark_suite import (
    BenchmarkSuite,
    GENESIS_H76,
    GENESIS_RAW,
    GENESIS_NONCE,
)
from research.stage32_operator.operator_factorization.factorization_engine import (
    FactorizationEngine,
)
from research.stage32_operator.operator_parameterization.parameterization_engine import (
    ParameterizationEngine,
)
from research.stage32_operator.operator_interpolation.interpolation_engine import (
    InterpolationEngine,
)
from research.stage32_operator.operator_dag.dag_engine import OperatorDAGEngine
from research.stage32_operator.transition_operators.transition_engine import (
    TransitionCompositionEngine,
)
from research.stage32_operator.operator_powering.powering_engine import (
    OperatorPoweringEngine,
)
from research.stage32_operator.double_sha_operator.double_sha_engine import (
    DoubleSHAOperatorEngine,
)
from research.stage32_operator.predicate_operator.predicate_operator_engine import (
    PredicateOperatorEngine,
)
from research.stage32_operator.block_operators.round_groups_engine import (
    RoundGroupsEngine,
)
from research.stage32_operator.benchmarks.operator_representation_search import (
    OperatorRepresentationSearch,
)
from research.stage32_operator.barriers.operator_barriers import OperatorBarriers
from research.stage32_operator.benchmarks.computational_accounting import (
    ComputationalAccounting,
)


@pytest.fixture(scope="module")
def suite():
    return BenchmarkSuite(GENESIS_H76)


def test_operator_factorization_all_granularities(suite):
    """Track 1: Factorization across granularities 1, 2, 4, 8, 16, 32, 64."""
    results = suite.factor_engine.sweep_all_granularities([0, 1, 2, 3])
    assert len(results) == 7
    for res in results:
        assert res["exactness_passed"] is True
        assert res["mismatches"] == 0
        assert res["operator_representation_bytes"] > 0
        assert res["is_compression"] is False  # OCF <= 1.0


def test_operator_parameterization_by_nonce(suite):
    """Track 2: Parameterization dependency schedule and algebraic degree growth."""
    deps = suite.param_engine.trace_parameter_dependency_schedule()
    assert deps["first_parameterized_word"] == 3
    assert 18 in deps["re_entry_words"]
    assert deps["pass2_parameterized_words"] == 64

    deg = suite.param_engine.measure_algebraic_degree_growth()
    assert deg["saturation_round"] <= 12
    assert deg["degree_per_round"][64] == 256

    eval_res = suite.param_engine.evaluate_parameterized_operator([0, 1, 2, 3])
    assert eval_res["exactness_passed"] is True
    assert eval_res["mismatches"] == 0


def test_operator_interpolation_functional_forms(suite):
    """Track 3: Functional representations (Boolean ANF, piecewise tree, procedural)."""
    bool_res = suite.interp_engine.evaluate_exact_boolean_anf()
    assert bool_res["is_computationally_viable"] is False
    assert bool_res["dense_monomials_per_bit"] == 2**32

    tree_res = suite.interp_engine.evaluate_piecewise_decision_tree()
    assert tree_res["is_compression"] is False

    proc_res = suite.interp_engine.evaluate_executable_procedural_function([0, 1, 2, 3])
    assert proc_res["exactness_passed"] is True
    assert proc_res["mismatches"] == 0


def test_operator_dag_topology(suite):
    """Track 4: Multi-candidate computational DAG analysis."""
    dag_2 = suite.dag_engine.analyze_dag_for_n(2)
    dag_1024 = suite.dag_engine.analyze_dag_for_n(1024)

    assert dag_2["shared_operations"] == dag_1024["shared_operations"]
    assert dag_1024["sharing_ratio"] < dag_2["sharing_ratio"]
    assert dag_1024["is_sublinear"] is False
    assert "CONSTANT_FACTOR" in dag_1024["classification"]


def test_transition_composition_identity(suite):
    """Track 5: Nonce transition composition T_a o T_b != T_{a+b}."""
    comp_res = suite.trans_engine.test_transition_composition_identity(base_nonce=100)
    assert comp_res["is_linear_additive"] is False
    assert comp_res["composed_hamming_divergence_bits"] > 100
    assert comp_res["is_falsified"] is True

    tk_res = suite.trans_engine.evaluate_tk_operator(k=16)
    assert tk_res["is_sublinear"] is False
    assert tk_res["ocf"] <= 1.0


def test_operator_powering_monomial_explosion(suite):
    """Track 6: Operator powering T^k non-linear monomial explosion."""
    p_res = suite.power_engine.evaluate_powering_cost(k=8)
    assert p_res["best_powering_method"] == "SEQUENTIAL_APPLICATION"
    assert p_res["c_composed_symbolic"] > p_res["c_sequential"]
    assert p_res["is_sublinear"] is False


def test_double_sha_operator_fusion(suite):
    """Track 7: Double-SHA two-pass operator fusion."""
    fused = suite.double_sha_engine.evaluate_fused_operator([0, 1, 2, 3])
    assert fused["exactness_passed"] is True
    assert fused["mismatches"] == 0
    assert fused["register_spill_saving_bytes"] == 32


def test_predicate_aware_operator(suite):
    """Track 8: Predicate-aware operator early rejection."""
    pred_res = suite.pred_engine.evaluate_batch_predicate_operator([0, 1, 2, 3])
    assert pred_res["exactness_passed"] is True
    assert pred_res["mismatches"] == 0
    assert pred_res["false_positives"] == 0
    assert pred_res["false_negatives"] == 0


def test_round_groups_operator(suite):
    """Track 9: Factorization into 6 canonical round blocks."""
    rg_res = suite.round_groups_engine.evaluate_round_blocks([0, 1, 2, 3])
    assert rg_res["exactness_passed"] is True
    assert rg_res["mismatches"] == 0
    assert len(rg_res["block_definitions"]) == 6


def test_operator_representation_search(suite):
    """Track 10: Audit of all 10 operator representations."""
    reps = suite.rep_search.evaluate_all([0, 1, 2, 3])
    assert len(reps) == 10
    for rep in reps:
        assert rep["oracle_exactness"]["passed"] is True
        assert rep["oracle_exactness"]["mismatches"] == 0
        assert rep["is_sublinear"] is False


def test_progressive_scaling_and_alpha():
    """Scaling test: Scaling ledger across N in [2^10 .. 2^24] and alpha ≈ 1.0."""
    json_path = os.path.join("results", "stage32_operator", "scaling_results.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    ledger = data["scaling_ledger"]
    assert len(ledger) >= 6
    assert abs(data["alpha"] - 1.0) < 0.02
    assert data["r_squared"] > 0.999
    assert data["verdict"] == "LINEAR_COMPUTATION_ALPHA_APPROX_1"


def test_exactness_audit_1m_candidates():
    """Exactness test: 1,000,000 candidate audit against canonical oracle."""
    json_path = os.path.join("results", "stage32_operator", "exactness_1m_audit.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    audit = data["audit_1m"]
    assert audit["total_candidates"] == 1000000
    assert audit["false_positives"] == 0
    assert audit["false_negatives"] == 0
    assert audit["mismatches"] == 0
    assert audit["verdict"] == "PASSED_BIT_FOR_BIT_IDENTITY"


def test_genesis_block_and_boundary_nonces(suite):
    """Exactness test: Genesis Block and boundary nonces bit-for-bit exactness."""
    bounds = suite.run_boundary_tests()
    assert bounds["all_passed"] is True
    for res in bounds["boundary_results"]:
        assert res["matches_oracle"] is True


def test_stage32_master_summary():
    """Summary test: Validates classification and Stage 30 physical reference."""
    json_path = os.path.join(
        "results", "stage32_operator", "stage32_master_summary.json"
    )
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["stage32_classification"] == "CASE_F_STRUCTURAL_BARRIER"
    assert abs(data["power_law_alpha"] - 1.0) < 0.02
    ref = data["stage30_physical_energy_reference"]
    assert ref["cores"] == "4 E-cores"
    assert ref["package_ecf_median"] == 71.56
    assert ref["pp0_ecf_median"] == 103.83
