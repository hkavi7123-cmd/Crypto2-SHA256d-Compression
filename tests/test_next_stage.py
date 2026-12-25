"""
Unit and Integration Test Suite for Next Stage Computational Work Compression Discovery
Verifies Homomorphisms, Collective Interval Certificates, Work Quantum Factorization,
Soundness (FP=0, FN=0), Accounting Ledgers, and Historical Baseline Invariance.
"""

import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
import hashlib
from experiments.next_stage.homomorphism.homomorphism_engine import HomomorphismEngine, rotr, sigma0
from experiments.next_stage.interval_certificate.collective_interval_engine import CollectiveIntervalEngine, IntervalWord
from experiments.next_stage.many_input_wq.many_input_transform import ManyInputWorkQuantum
from experiments.next_stage.weak_hardware.weak_hardware_profiler import WeakHardwareProfiler

def test_homomorphism_primitive_commutativity():
    """Verify that addition and XOR commute, while ROTR breaks commutativity for k < 32."""
    engine = HomomorphismEngine()
    results = engine.test_primitive_commutativity(num_samples=200)
    
    # Under k=4, addition and XOR must commute (error rate = 0)
    assert results["k_4"]["add_error_rate"] == 0.0
    assert results["k_4"]["xor_error_rate"] == 0.0
    
    # Under k=4, ROTR must FAIL commutativity due to bit displacement
    assert results["k_4"]["rotr_error_rate"] > 0.5
    assert not results["k_4"]["commutes_exactly"]
    
    # Under full word k=32, everything commutes identically
    assert results["k_32"]["commutes_exactly"]

def test_homomorphism_soundness_failure():
    """Verify that low-width homomorphism produces false negatives when used as a filter."""
    engine = HomomorphismEngine()
    sound_results = engine.test_predicate_soundness(target=0x00000000FFFFFFFF, num_candidates=500)
    # Low-width filter k=4 must not be exact
    assert not sound_results["k_4"]["exact"]

def test_interval_word_arithmetic_and_wrap():
    """Verify interval arithmetic and full domain wrap-around collapse."""
    i1 = IntervalWord(10, 20)
    i2 = IntervalWord(30, 40)
    res = i1.add(i2)
    assert res.low == 40
    assert res.high == 60
    assert not res.is_full_domain

    # Modular overflow boundary wrap (straddles 2^32)
    i_overflow = IntervalWord(0xFFFFFFF0, 0xFFFFFFFF)
    i_straddle = IntervalWord(0x00000005, 0x00000020)
    res_overflow = i_overflow.add(i_straddle)
    assert res_overflow.is_full_domain

def test_interval_rotation_scattering():
    """Verify that rotating a non-trivial interval immediately collapses to full domain."""
    singleton = IntervalWord(100, 100)
    rot_single = singleton.rotr(7)
    assert not rot_single.is_full_domain
    assert rot_single.low == rot_single.high

    interval = IntervalWord(100, 105)
    rot_interval = interval.rotr(7)
    assert rot_interval.is_full_domain
    assert rot_interval.width == 0x100000000

def test_collective_interval_trace_and_soundness():
    """Verify that collective interval trace collapses at round 4 and preserves FN=0."""
    engine = CollectiveIntervalEngine()
    trace_res = engine.trace_interval_expansion(base_nonce=0x10000000, interval_size=16)
    assert trace_res["collapse_round"] == 4
    assert trace_res["retained_precision_beyond_round_4"] == 0.0

    sound_res = engine.evaluate_collective_certificate_soundness(num_intervals=50, interval_size=16)
    assert sound_res["sound"]
    assert sound_res["false_negatives"] == 0
    assert sound_res["pruning_coverage"] == 0.0

def test_many_input_work_quantum_accounting():
    """Verify that Many-Input Work Quantum strictly preserves 3,346 baseline operations."""
    wq = ManyInputWorkQuantum()
    res = wq.evaluate_ensemble_cost(n=64)
    assert res["c_independent"] == 64 * 3346
    assert res["c_total_physical"] == 64 * 3346
    assert res["ccr"] == 1.0000
    assert res["c_new_shared_credit"] == 0
    assert res["status"] == "BASELINE_INTEGRATED_NO_NEW_SAVINGS"

def test_many_input_scaling_and_power_law():
    """Verify scaling across ensemble sizes and strict linear exponent alpha = 1.0000."""
    wq = ManyInputWorkQuantum()
    scaling = wq.run_scaling_suite(sizes=[2, 4, 16, 256, 1024])
    fit = wq.fit_power_law_exponent(scaling)
    assert fit["alpha"] == 1.0000
    assert not fit["is_sublinear"]

def test_weak_hardware_profiler_specs():
    """Verify that hardware specifications are captured cleanly without error."""
    profiler = WeakHardwareProfiler()
    specs = profiler.get_hardware_specifications()
    assert "cpu_model" in specs
    assert specs["physical_cores"] > 0
    assert specs["total_ram_gb"] > 0

def test_bitcoin_genesis_exactness():
    """Verify bitwise exactness against the Bitcoin Genesis block header."""
    genesis_hex = (
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        "29ab5f49ffff001d1dac2b7c"
    )
    hdr = bytes.fromhex(genesis_hex)
    d = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()[::-1].hex()
    assert d.startswith("000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")
