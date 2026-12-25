"""
Unit and Integration Tests for Exact Inter-Block Extranonce / Merkle-Root Multi-Stream Folding
Validates:
  - Experiments A through L engines and analytical models
  - Real Bitcoin block headers exactness (Blocks 0..4)
  - Synthetic extranonce variations through coinbase and Merkle trees
  - Small-domain exhaustive exactness (2^4, 2^8, 2^12, 2^16 nonces)
  - Zero false positives, zero false negatives, zero mismatches
  - Master summary schema compliance
"""

import os
import sys
import json
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from research.extranonce.dependency.extranonce_dependency_engine import ExtranonceDependencyEngine
from research.extranonce.coinbase.coinbase_precompute_engine import CoinbasePrecomputeEngine
from research.extranonce.merkle_stream.merkle_stream_engine import MerkleStreamEngine
from research.extranonce.state_differentials.cross_extranonce_differential_engine import CrossExtranonceDifferentialEngine
from research.extranonce.joint_factorization.joint_extranonce_nonce_engine import JointExtranonceNonceEngine
from research.extranonce.extranonce_batching.extranonce_batching_engine import ExtranonceBatchingEngine
from research.extranonce.cross_stream_cse.cross_stream_cse_engine import CrossStreamCseEngine
from research.extranonce.merkle_algebra.merkle_algebra_engine import MerkleAlgebraEngine
from research.extranonce.reduced_rounds.extranonce_reduced_rounds_ladder import ExtranonceReducedRoundsLadder
from research.extranonce.target_predicate.extranonce_target_predicate_engine import ExtranonceTargetPredicateEngine
from research.extranonce.multi_candidate.extranonce_multi_candidate_engine import ExtranonceMultiCandidateEngine
from research.extranonce.benchmarks.extranonce_validation_suite import ExtranonceValidationSuite

def test_experiment_a_extranonce_dependency():
    engine = ExtranonceDependencyEngine()
    tx = engine.build_coinbase_tx(100000, 0x12345678)
    assert len(tx) >= 90
    txid = engine.compute_txid(tx)
    assert len(txid) == 32
    mr = engine.compute_merkle_root(txid, [b"\xaa" * 32, b"\xbb" * 32])
    assert len(mr) == 32

    analysis = engine.analyze_header_word_straddling(mr)
    assert analysis["block0_words_affected"] == [9, 10, 11, 12, 13, 14, 15]
    assert analysis["block1_words_affected"] == [0]
    assert analysis["midstate_invalidated_by_extranonce"] is True

def test_experiment_b_coinbase_precomputation():
    engine = CoinbasePrecomputeEngine()
    res = engine.evaluate_coinbase_precomputation()
    assert res["precomputed_prefix_rounds"] == 10
    assert res["ops_saved_via_precomputation"] == 250
    assert res["canonical_coinbase_ops"] > 10000

def test_experiment_c_merkle_stream_sharing():
    engine = MerkleStreamEngine(tree_depth=12)
    res = engine.evaluate_multi_stream_merkle()
    assert len(res) == 6
    for r in res:
        assert r["shared_intermediate_nodes"] == 0
        assert r["scf_merkle"] == 1.0000

def test_experiment_d_cross_extranonce_differentials():
    engine = CrossExtranonceDifferentialEngine()
    battery = engine.evaluate_differential_sample_battery(num_pairs=20)
    # Check rounds 0..8 have strictly 0 bit differences
    for d in battery["rounds_0_to_8_state_diff_bits"]:
        assert d == 0.0
    # Check round 16 diff saturates near 128
    assert battery["round_16_saturation_diff_bits"] > 100.0

def test_experiment_e_joint_factorization():
    engine = JointExtranonceNonceEngine()
    formalisms = engine.evaluate_joint_decomposition_formalisms()
    assert len(formalisms) == 5
    assert formalisms[0]["scf"] == 1.0000
    barrier = engine.analyze_2d_manifold_barrier()
    assert barrier["max_exact_scf"] == 1.0000

def test_experiment_f_extranonce_batching():
    engine = ExtranonceBatchingEngine()
    ori1 = engine.evaluate_orientation_1_fixed_e_sweep_n()
    ori2 = engine.evaluate_orientation_2_fixed_n_sweep_e()
    assert ori1["fitted_alpha"] <= 1.0 # Setup cost makes C(M)/M decrease with M
    assert ori2["fitted_alpha"] == pytest.approx(1.0, abs=0.01)
    # Sweeping E is ~30x slower per candidate
    assert ori2["slowdown_factor_vs_canonical"] > 25.0

def test_experiment_g_cross_stream_cse():
    engine = CrossStreamCseEngine()
    res = engine.evaluate_dag_sharing_configurations(m=16)
    assert res["batch_size_m"] == 16
    cfg1 = res["configuration_1_single_extranonce_multi_nonce"]
    cfg2 = res["configuration_2_multi_extranonce_single_nonce"]
    assert cfg1["speedup_vs_independent"] > cfg2["speedup_vs_independent"]

def test_experiment_h_merkle_algebra():
    engine = MerkleAlgebraEngine()
    props = engine.evaluate_algebraic_properties()
    assert len(props) == 6
    for p in props:
        assert p["status"] == "FAILED"

def test_experiment_i_reduced_rounds():
    engine = ExtranonceReducedRoundsLadder()
    ladder = engine.evaluate_reduced_round_ladder()
    assert len(ladder) == 9
    assert ladder[0]["cross_extranonce_correlation"] == 1.0 # rounds 0..8
    assert ladder[5]["cross_extranonce_correlation"] < 0.01 # round 24

def test_experiment_j_target_predicate_sharing():
    engine = ExtranonceTargetPredicateEngine()
    res = engine.evaluate_predicate_sharing()
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0
    assert res["exact_jointly_classified_candidates"] == 0

def test_experiment_k_multi_candidate():
    engine = ExtranonceMultiCandidateEngine()
    batches = engine.evaluate_batch_scales()
    assert len(batches) == 8
    fit = engine.fit_scaling_law(batches)
    assert fit["fitted_alpha"] == pytest.approx(1.0, abs=0.01)

def test_consensus_validation_real_headers_and_variations():
    val_suite = ExtranonceValidationSuite()
    res = val_suite.verify_known_headers()
    assert res["mismatches"] == 0
    assert res["status"] == "PASS"

    var_res = val_suite.verify_extranonce_variations(num_extranonces=3)
    assert var_res["mismatches"] == 0
    assert var_res["status"] == "PASS"

def test_consensus_small_domains_exhaustive():
    val_suite = ExtranonceValidationSuite()
    domains = val_suite.run_exhaustive_small_domains()
    assert len(domains) == 4
    for d in domains:
        assert d["mismatches"] == 0
        assert d["false_positives"] == 0
        assert d["false_negatives"] == 0
        assert d["status"] == "PASS_EXACT_MATCH"

def test_master_summary_schema():
    summary_path = os.path.join(REPO_ROOT, "results", "extranonce", "master_summary.json")
    if os.path.exists(summary_path):
        with open(summary_path, "r") as f:
            data = json.load(f)
        assert data["baseline_ops_per_candidate"] == 3346
        assert data["previous_architectural_speedup"] == 68.0
        assert data["target_scf"] == 1000000000
        assert data["scf_logical"] == 1.0
        assert data["full_sha256d_validated"] is True
        assert data["bitcoin_exactness"] is True
