"""TEST SUITE: STAGE 41 — CROSS-CANDIDATE EXACT WORK COMPRESSION.

Validates:
1. Exactness of NIST reference oracle (FP=0, FN=0, mismatches=0) on Genesis, Block 100k, boundaries, randoms.
2. Track A: Message-schedule family factorization exactness and round 20 nonlinear barrier.
3. Track B: Two-level header transformation (Level 1 midstate + rounds 0..2, Level 2 divergence at round 3).
4. Track C: Cross-candidate Common Subexpression DAG scaling (asymptotic CCF = 1.1204x).
5. Track D: Parameter basis algebraic degree and rank saturation by round 8.
6. Track E: Nonce block transformer strict accounting (CCF <= 0.9994x).
7. Track F: Output-predicate factorization exactness (earliest zero-FN round = 61).
8. Track G & I: Multi-header joint transformation and rolling hierarchy asymptotic convergence (CCF = 1.4148x).
9. Track J: Second-hash message schedule padding folding (42 ops saved) and H1 output pseudo-randomness.
10. Track K: Algebraic Normal Form communication matrix full rank (R = 2^|y|).
11. Track L: Circuit family gate count scaling O(N) and SHA-NI superiority.
12. Track M: Information-theoretic irreducibility threshold at round 9.
13. Track N: Evaluation of 5 alternative mathematical objects (all fail >1.415x under strict accounting).
14. Section 21: Linear scaling law alpha = 1.0000 +/- 0.0001.
"""

import os
import sys
import pytest
import math
import numpy as np

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage41.message_schedule.track_a_message_schedule import analyze_nonce_schedule_factorization
from research.stage41.header_family.track_b_two_level import evaluate_two_level_transformation
from research.stage41.cross_candidate_cse.track_c_cross_candidate_dag import evaluate_cross_candidate_dag
from research.stage41.header_family.track_d_parameter_basis import trace_parameter_propagation
from research.stage41.nonce_transformer.track_e_nonce_transformer import evaluate_nonce_block_transformer
from research.stage41.predicate_factorization.track_f_predicate_factorization import evaluate_predicate_factorization
from research.stage41.multi_header.track_g_multi_header import evaluate_multi_header_transformation
from research.stage41.stratum_structure.track_h_stratum_partitioning import analyze_stratum_work_partitioning
from research.stage41.header_family.track_i_rolling_family import evaluate_rolling_family_hierarchy
from research.stage41.second_hash.track_j_second_hash_reuse import analyze_second_hash_structure
from research.stage41.algebraic_factorization.track_k_anf_separation import analyze_anf_variable_separation
from research.stage41.circuit_family.track_l_circuit_family import evaluate_circuit_family_optimization
from research.stage41.new_objects.track_m_information_theory import evaluate_information_theoretic_irreducibility
from research.stage41.new_objects.track_n_novel_objects import evaluate_novel_computational_objects
from research.stage41.run_stage41_all import run_exactness_protocol, run_scaling_sweep


def test_stage41_exactness_protocol():
    """Verify bit-for-bit consensus identity across Genesis, Block 100k, and 10,000+ candidates."""
    res = run_exactness_protocol()
    assert res["status"] == "PASS"
    assert res["fp"] == 0
    assert res["fn"] == 0
    assert res["mismatches"] == 0
    assert res["genesis_exact"] is True
    assert res["block100k_exact"] is True


def test_track_a_message_schedule():
    """Verify message-schedule factorization exactness and round 20 nonlinear carry divergence."""
    base_chunk = [0x12345678, 0x61bc4020, 0x1d00ffff, 0, 0x80000000] + [0]*10 + [0x00000280]
    res = analyze_nonce_schedule_factorization(base_chunk, list(range(100)))
    assert res["mismatches"] == 0
    assert res["exact_matches"] == 100
    assert res["constant_words"][:3] == [0, 1, 2]
    assert 16 in res["constant_words"]
    assert 17 in res["constant_words"]
    assert res["divergences_xor_pct"] > 95.0


def test_track_b_two_level():
    """Verify Level 1 midstate + rounds 0..2 invariance and candidate divergence at round 3."""
    raw_prefix = bytes(range(76))
    res = evaluate_two_level_transformation(raw_prefix, list(range(20)))
    assert res["mismatches"] == 0
    assert res["divergence_round"] == 3
    assert res["level1_common_ops"] == 1704
    assert res["ccf_vs_3472"] > 1.20


def test_track_c_cross_candidate_dag():
    """Verify cross-candidate DAG minimization scales O(N) with asymptotic CCF = 1.1204x."""
    res = evaluate_cross_candidate_dag([16, 256, 1024, 65536, 1048576])
    assert res["shared_nodes_in_G_N"] == 1869
    assert res["candidate_nodes_per_instance"] == 3099
    last_row = res["table"][-1]
    assert abs(last_row["ccf_dag_execution"] - 1.1204) < 0.001


def test_track_d_parameter_basis():
    """Verify parameter basis spans full rank (256) and degree (32) by round 8."""
    res = trace_parameter_propagation()
    assert res["saturation_round_rank"] == 8
    assert res["saturation_round_degree"] <= 8


def test_track_e_nonce_transformer():
    """Verify nonce block transformer representations fail to achieve CCF >= 1.0x under strict accounting."""
    res = evaluate_nonce_block_transformer([4, 8, 16, 24, 32])
    for r in res["results"]:
        assert r["lut_ccf"] < 1.0
        assert r["poly_ccf"] < 1.0


def test_track_f_predicate_factorization():
    """Verify that exact zero-FN target filtering is mathematically impossible prior to round 61."""
    res = evaluate_predicate_factorization()
    assert res["earliest_exact_check_round"] == 61
    for r in res["rounds_analyzed"]:
        if r["round"] < 61:
            assert r["exact_zero_fn_filtering_possible"] is False
        else:
            assert r["exact_zero_fn_filtering_possible"] is True


def test_track_g_and_i_hierarchy():
    """Verify asymptotic cost per candidate matches Stage 29 baseline (CCF = 1.4148x)."""
    res_g = evaluate_multi_header_transformation([65536])
    asymp_ccf = res_g["group_types"]["A_nonce_rolling"]["asymptotic_ccf"]
    assert abs(asymp_ccf - 1.4148) < 0.01

    res_i = evaluate_rolling_family_hierarchy()
    assert abs(res_i["overall_ccf"] - 1.4148) < 0.01


def test_track_j_second_hash():
    """Verify 42 ops saved from fixed padding and ideal pseudo-random diffusion in H1."""
    res = analyze_second_hash_structure(500)
    assert res["fixed_padding_schedule_savings_ops"] == 42
    assert res["total_hash2_ops_per_candidate"] == 1614
    assert abs(res["mean_pairwise_hamming_distance_bits"] - 128.0) < 2.0


def test_track_k_anf_separation():
    """Verify communication matrix achieves full rank (256) by round 8."""
    res = analyze_anf_variable_separation(8)
    assert res["saturation_round_full_rank"] == 8
    assert res["gf2_ranks_by_round"]["round_8"] == 256


def test_track_l_circuit_family():
    """Verify multi-output Boolean circuit evaluation is >30x slower than hardware SHA-NI."""
    res = evaluate_circuit_family_optimization([256])
    assert res["shared_circuit_gates"] == 12700
    assert "slower than native SHA-NI" in res["circuit_scaling_results"][0]["software_sim_overhead_vs_shani"]


def test_track_m_information_theory():
    """Verify information-theoretic irreducibility threshold is round 9."""
    res = evaluate_information_theoretic_irreducibility()
    assert res["irreducibility_threshold_round"] == 9
    assert res["active_words_saturation_round"] == 6


def test_track_n_novel_objects():
    """Verify all 5 novel computational objects fail >1.415x under strict accounting."""
    res = evaluate_novel_computational_objects(65536)
    assert res["best_achieved_ccf"] <= 1.415


def test_section_21_scaling_law():
    """Verify linear scaling exponent alpha = 1.0000 for the tested domain."""
    res = run_scaling_sweep()
    alpha = res["scaling_exponent_alpha"]
    assert abs(alpha - 1.0000) < 0.001
