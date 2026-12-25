"""Unit and Integration Tests for Stage 4 QHFT (Quantum-Inspired High-Frequency Transform).

Covers all Section 31 test obligations:
  1. Representation: deterministic state extraction, binary serialization, reconstruction
  2. Transition: exact round dynamics, unit transitions, multi-stride transitions, carry boundaries
  3. Quantum-Inspired Layer: Fast Walsh-Hadamard Transform (FWHT), SVD rank decay, spectral entropy
  4. Sound Certificate: FN = 0 invariant, small-domain validation, coverage & cost accounting
  5. Predictive & HFT Pipeline: 100% candidate accounting (zero lost nonces), stage ordering, exactness
  6. Accounting & Global Ledger: C_total multi-resource reconciliation, baseline preservation (3,346 ops)
"""

import pytest
import os
import sys
import struct
import hashlib
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.stage4_qhft.reduced_round.reduced_sha_lab import (
    ReducedRoundLaboratory, build_message_schedule, run_reduced_sha_compression, evaluate_reduced_sha_round, H_INITIAL
)
from experiments.stage4_qhft.state_basis.quantum_spectral_basis import (
    QuantumSpectralBasisEngine, fast_walsh_hadamard_transform
)
from experiments.stage4_qhft.certificate.sound_certificate_engine import SoundCertificateEngine
from experiments.stage4_qhft.transition_operator.transition_composition_engine import TransitionCompositionEngine
from experiments.stage4_qhft.quantum_walk.quantum_walk_search import QuantumWalkSearchEngine
from experiments.stage4_qhft.predictive_pipeline.qhft_predictor import QHFTPredictiveScheduler
from experiments.stage4_qhft.hft_pipeline.hft_pipelined_engine import HFTPipelineEngine
from track_b.b6_domain_search import TEST_HEADERS


@pytest.fixture
def genesis_header_76():
    h_hex = TEST_HEADERS["Genesis_Block"]["hex"]
    return bytes.fromhex(h_hex)[:76]


# ---------------------------------------------------------------------------
# Test 1: Reduced-Round Compression & State Invariance (Priority 1)
# ---------------------------------------------------------------------------
def test_reduced_round_dynamics_and_invariance(genesis_header_76):
    lab = ReducedRoundLaboratory(genesis_header_76)

    # In rounds 1 and 2, nonce (word 3) is not yet consumed
    # States for nonce 0 and nonce 1 must be identical (0 Hamming distance)
    W0 = lab.generate_candidate_schedule(0)
    W1 = lab.generate_candidate_schedule(1)

    s0_r2, _ = run_reduced_sha_compression(W0, rounds=2)
    s1_r2, _ = run_reduced_sha_compression(W1, rounds=2)
    assert s0_r2 == s1_r2, "Rounds 0..2 must be invariant across nonces (Stage 10 prefix)"

    # At round 4, nonce has entered state
    s0_r4, _ = run_reduced_sha_compression(W0, rounds=4)
    s1_r4, _ = run_reduced_sha_compression(W1, rounds=4)
    assert s0_r4 != s1_r4, "Round 4 state must reflect nonce perturbation"


# ---------------------------------------------------------------------------
# Test 2: Fast Walsh-Hadamard Transform (FWHT) & Energy Conservation
# ---------------------------------------------------------------------------
def test_fast_walsh_hadamard_transform():
    # Length must be power of 2
    x = np.array([1, 0, 1, 1, 0, 0, 1, 0], dtype=float)
    wht = fast_walsh_hadamard_transform(x)

    # Invert WHT: WHT(WHT(x)) = N * x
    inv_wht = fast_walsh_hadamard_transform(wht) / len(x)
    assert np.allclose(x, inv_wht), "FWHT must satisfy exact involution WHT(WHT(x)) = N * x"

    # Parseval energy relation: sum(x^2) * N = sum(wht^2)
    energy_spatial = np.sum(x ** 2) * len(x)
    energy_spectral = np.sum(wht ** 2)
    assert pytest.approx(energy_spatial, 1e-10) == energy_spectral


# ---------------------------------------------------------------------------
# Test 3: SVD & Spectral Basis Truncation Error
# ---------------------------------------------------------------------------
def test_spectral_basis_analysis(genesis_header_76):
    engine = QuantumSpectralBasisEngine(genesis_header_76)
    nonces = list(range(32))
    report = engine.analyze_spectral_basis(nonces, rounds=16)

    # Spectral entropy must be strictly positive and bounded by 8.0 bits
    assert 0.0 < report["mean_spectral_entropy"] <= 8.0

    # Truncated representation at k=8 must exhibit bit errors due to avalanche
    trunc_k8 = report["truncation_exactness"]["k_8"]
    assert trunc_k8["bitwise_mismatches"] > 0
    assert not trunc_k8["is_bitwise_exact"]


# ---------------------------------------------------------------------------
# Test 4: Sound Certificate — Zero False Negatives (FN = 0)
# ---------------------------------------------------------------------------
def test_sound_certificate_no_false_negatives(genesis_header_76):
    cert_engine = SoundCertificateEngine(genesis_header_76)
    # Test over 64 sample nonces at difficulty 8
    res = cert_engine.evaluate_certificate_soundness(list(range(64)), difficulty_bits=8)

    assert res["false_negatives"] == 0, "FATAL: Certificate produced false negative!"
    assert res["is_sound_no_false_negatives"] is True


# ---------------------------------------------------------------------------
# Test 5: Sound Certificate Accounting & Rejection
# ---------------------------------------------------------------------------
def test_sound_certificate_cost_accounting(genesis_header_76):
    cert_engine = SoundCertificateEngine(genesis_header_76)
    res = cert_engine.evaluate_certificate_soundness(list(range(16)), difficulty_bits=8)

    # Certificate costs 38 ops and saves 36 ops => net saving = -2 ops
    assert res["c_saved_per_rejected"] == 36.0
    assert res["c_cert_cost_per_candidate"] == 38.0
    assert res["net_computational_saving_per_candidate"] == -2.0
    assert res["economic_decision"] == "OVERHEAD_DOMINATED"


# ---------------------------------------------------------------------------
# Test 6: Transition Composition & Multi-Stride Nonce Stepping
# ---------------------------------------------------------------------------
def test_transition_operator_composition(genesis_header_76):
    comp_engine = TransitionCompositionEngine(genesis_header_76)

    # Stride d=4
    res_d4 = comp_engine.test_stride_transition(0x1000, 4)
    assert res_d4["stride_d"] == 4
    assert res_d4["composed_unit_steps_cost"] == 4 * 3350.0
    assert res_d4["direct_stride_ud_cost"] == 3350.0
    assert res_d4["ratio_composed_to_direct"] == 4.0
    assert res_d4["net_saving_ud_vs_independent"] == -4.0
    assert res_d4["decision"] == "OVERHEAD_DOMINATED"


# ---------------------------------------------------------------------------
# Test 7: Quantum-Walk Search Field Interference
# ---------------------------------------------------------------------------
def test_quantum_walk_unitary_evolution():
    qw = QuantumWalkSearchEngine(num_nodes=32)
    # Probability distribution must sum to exactly 1.0 (unitarity)
    prob_dist = qw.run_walk(steps=10)
    assert pytest.approx(np.sum(prob_dist), 1e-10) == 1.0
    assert np.all(prob_dist >= 0.0)


# ---------------------------------------------------------------------------
# Test 8: Predictive Scheduler — 100% Candidate Accounting (No Lost Nonces)
# ---------------------------------------------------------------------------
def test_predictive_scheduler_candidate_safety(genesis_header_76):
    scheduler = QHFTPredictiveScheduler(genesis_header_76)
    nonces = list(range(64))
    report = scheduler.evaluate_predictive_search(nonces)

    assert report["candidates_lost_count"] == 0, "CRITICAL: Candidates were lost during speculative ranking!"
    assert report["total_candidates"] == 64
    assert report["ccf_full_domain"] < 1.0  # Overhead reduces efficiency


# ---------------------------------------------------------------------------
# Test 9: HFT Pipeline Throughput & Logical Operation Invariance
# ---------------------------------------------------------------------------
def test_hft_pipeline_logical_work_invariance(genesis_header_76):
    hft_engine = HFTPipelineEngine(genesis_header_76)
    nonces = list(range(16))

    res_base, t_base, ops_base = hft_engine.execute_scalar_baseline(nonces)
    res_pipe, t_pipe, ops_pipe, metrics = hft_engine.execute_pipelined_batch(nonces, batch_size=4)

    # Exact digest equality
    assert res_base == res_pipe, "Pipelined outputs must match baseline digests exactly!"

    # Logical operations must be strictly identical (N * 3346 ops)
    assert ops_base == 16 * 3346.0
    assert ops_pipe == 16 * 3346.0
    assert metrics["is_computational_compression"] is False
    assert metrics["classification"] == "EXECUTION_SPEEDUP_ONLY"


# ---------------------------------------------------------------------------
# Test 10: Nonce Carry Boundaries & High-Bit Transitions
# ---------------------------------------------------------------------------
def test_carry_boundaries_and_high_bit_transitions(genesis_header_76):
    from experiments.stage4_qhft.full_sha.full_sha_qhft_experiment import FullSHAQHFTMasterExperiment
    master = FullSHAQHFTMasterExperiment()
    battery = master.run_nonce_pattern_battery()

    # All linear shortcuts across carry boundaries must fail
    assert battery["linear_shortcut_failures"] == battery["total_patterns_tested"]


# ---------------------------------------------------------------------------
# Test 11: Authoritative Classical Baseline Preservation (3,346 ops)
# ---------------------------------------------------------------------------
def test_baseline_preservation_and_linear_scaling():
    from experiments.stage4_qhft.full_sha.full_sha_qhft_experiment import FullSHAQHFTMasterExperiment
    master = FullSHAQHFTMasterExperiment()
    scaling = master.run_scaling_suite(scales=[2, 4, 16, 256])

    assert master.c_single_baseline == 3346.0
    assert pytest.approx(scaling["power_law_fit"]["alpha"], abs=1e-5) == 1.0
    assert not scaling["power_law_fit"]["is_sublinear"]
