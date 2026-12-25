"""
Unit and Integration Tests for Exact Nonce-Dependent Message-Schedule Compression
Validates:
  - Experiments A through L engines and analytical models
  - Strict bitwise exactness across canonical and precomputed message schedule
  - Full SHA-256d bitwise identity against Bitcoin Genesis Block and Blocks 1..4
  - Small-domain exhaustive exactness (2^4, 2^8, 2^12, 2^16 nonces)
  - Zero false positives, zero false negatives, zero mismatches
"""

import os
import sys
import json
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from research.message_schedule.dependency.dependency_graph_engine import DependencyGraphEngine
from research.message_schedule.bit_dependencies.bit_dependency_engine import BitDependencyEngine
from research.message_schedule.algebraic_degree.algebraic_degree_engine import AlgebraicDegreeEngine
from research.message_schedule.factorization.schedule_factorization_engine import ScheduleFactorizationEngine
from research.message_schedule.carry_patterns.carry_pattern_engine import CarryPatternEngine
from research.message_schedule.nonce_ranges.schedule_range_engine import ScheduleRangeEngine
from research.message_schedule.incremental.incremental_schedule_engine import IncrementalScheduleEngine
from research.message_schedule.gray_code.gray_code_schedule_engine import GrayCodeScheduleEngine
from research.message_schedule.joint_factorization.joint_factorization_engine import JointFactorizationEngine
from research.message_schedule.prefix_suffix.prefix_suffix_engine import PrefixSuffixEngine
from research.message_schedule.multi_nonce.multi_nonce_engine import MultiNonceEngine
from research.message_schedule.benchmarks.schedule_validation_suite import ScheduleValidationSuite

def test_experiment_a_dependency_graph():
    engine = DependencyGraphEngine()
    dag = engine.build_dependency_dag()
    assert dag["total_words"] == 64
    assert dag["constant_expanded_words"] == [16, 17]
    assert dag["variable_expanded_words_count"] == 46
    assert dag["total_schedule_ops"] == 624

    report = engine.generate_dependency_report_markdown(dag)
    assert "W_16" in report
    assert "W_17" in report

def test_experiment_b_bit_dependencies():
    engine = BitDependencyEngine()
    struct_deps = engine.evaluate_structural_dependencies()
    assert struct_deps[16]["dependency_count"] == 0
    assert struct_deps[17]["dependency_count"] == 0
    assert struct_deps[18]["dependency_count"] == 32 # sigma0 mixes all bits

    exp_deps = engine.evaluate_experimental_bit_dependencies(num_samples=50)
    assert exp_deps["full_diffusion_word"] is not None
    assert exp_deps["full_diffusion_word"] <= 22

def test_experiment_c_algebraic_degree():
    engine = AlgebraicDegreeEngine()
    reduced = engine.compute_exact_reduced_domain_degree(num_bits=6)
    assert reduced[16]["measured_algebraic_degree"] == 0
    assert reduced[17]["measured_algebraic_degree"] == 0
    assert reduced[18]["measured_algebraic_degree"] > 0

    progression = engine.evaluate_full_32bit_degree_progression()
    assert len(progression) == 48
    assert progression[9]["algebraic_degree"] == 32 # W_25 saturates at degree 32

def test_experiment_d_schedule_factorization():
    engine = ScheduleFactorizationEngine()
    techs = engine.evaluate_factorization_techniques()
    assert len(techs) == 8
    # Precomputing W_16 and W_17 saves 26 ops
    assert techs[1]["ops_saved"] == 26
    assert techs[1]["factorized_ops"] == 598

    limits = engine.analyze_schedule_factorization_limits()
    assert limits["maximum_schedule_scf"] == pytest.approx(1.0435, abs=0.001)

def test_experiment_e_carry_patterns():
    engine = CarryPatternEngine()
    scaling = engine.evaluate_carry_partition_scaling()
    assert len(scaling) == 6
    # Check 2^w partition growth
    for s in scaling:
        assert s["distinct_carry_patterns"] == s["total_nonces"]

def test_experiment_f_schedule_range():
    engine = ScheduleRangeEngine()
    ranges = engine.evaluate_range_transformations()
    assert len(ranges) == 5
    for r in ranges:
        assert r["compact_range_transformation_survived"] is False
        assert r["scf_schedule"] == 1.0000

def test_experiment_g_incremental_schedule():
    engine = IncrementalScheduleEngine()
    res = engine.evaluate_delta_updates(num_steps=100)
    assert res["average_words_changed_per_step"] == 46.0
    assert res["can_skip_words"] is False
    assert res["scf_schedule"] == 1.0000

def test_experiment_h_gray_code_schedule():
    engine = GrayCodeScheduleEngine()
    res = engine.evaluate_traversal_comparison(num_transitions=100)
    assert res["gray_code_ordering"]["avg_nonce_bits_flipped"] == 1.0
    assert res["gray_code_ordering"]["avg_schedule_words_changed"] == 46.0
    assert res["resulting_scf_schedule"] == 1.0000

def test_experiment_i_joint_factorization():
    engine = JointFactorizationEngine()
    avenues = engine.evaluate_joint_coupling_avenues()
    assert len(avenues) == 6
    barrier = engine.analyze_joint_factorization_limits()
    assert barrier["max_exact_scf"] == 1.0000

def test_experiment_j_prefix_suffix_decomposition():
    engine = PrefixSuffixEngine()
    stages = engine.evaluate_decomposition_stages()
    assert stages["stage_b_core"]["operations_per_nonce"] == 3346
    assert stages["resulting_scf"] == 1.0000

def test_experiment_k_multi_nonce_scaling():
    engine = MultiNonceEngine()
    scales = engine.evaluate_multi_nonce_scaling()
    assert len(scales) == 10
    power_law = engine.fit_power_law(scales)
    assert power_law["fitted_alpha"] == pytest.approx(1.0, abs=0.01)

def test_real_bitcoin_blocks_exactness():
    val_suite = ScheduleValidationSuite()
    res = val_suite.verify_known_headers()
    assert res["mismatches"] == 0
    assert res["status"] == "PASS"
    for b in res["real_headers_verified"]:
        assert b["sha256d_match"] is True
        assert b["w_schedule_bitwise_match"] is True

def test_exhaustive_small_domains_bitwise():
    val_suite = ScheduleValidationSuite()
    res = val_suite.run_exhaustive_small_domains()
    assert len(res) == 4
    for r in res:
        assert r["total_mismatches"] == 0
        assert r["w_schedule_mismatches"] == 0
        assert r["sha256d_mismatches"] == 0
        assert r["status"] == "PASS_EXACT_MATCH"

def test_master_summary_schema():
    summary_path = os.path.join(os.path.dirname(__file__), "..", "..", "results", "message_schedule", "master_summary.json")
    if os.path.exists(summary_path):
        with open(summary_path, "r") as f:
            data = json.load(f)
        assert data["baseline_ops_per_candidate"] == 3346
        assert data["previous_architectural_speedup"] == 68.0
        assert data["target_scf"] == 1000000000
        assert data["schedule_precomputed_ops"] == 598
        assert data["mismatch_count"] == 0
        assert data["full_sha256d_validated"] is True
        assert data["bitcoin_exactness"] is True
