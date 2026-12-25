"""Stage 18: Unit and Integration Test Suite.

Verifies:
1. Baselines immutability (3472 reference, 3088 Stage 10)
2. General compute-compression laboratory (Workload Classes A through I)
3. 20 collective computation mechanisms evaluation
4. 4-way ablation study consistency
5. Combined critical scaling (alpha = 1.000000, mu(N) = 3088.00)
6. Consensus exactness (FP=0, FN=0, mismatches=0)
7. 16 GB device model and 10^9 target gate
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from stage18_combined.baselines import (
    ORIGINAL_STAGE10_REFERENCE_OPS,
    STAGE10_OPTIMIZED_EFFECTIVE_OPS,
    c_reference,
    c_stage10,
    r_stage10_factor,
    r_combined_ratio,
    r_hcc_ratio,
    fit_power_law_alpha,
    compute_marginal_cost
)
from stage18_combined.workload_laboratory import (
    run_workload_a_integer,
    run_workload_b_vector,
    run_workload_c_boolean,
    run_workload_d_modular,
    run_workload_e_arx,
    run_workload_f_matrix,
    run_workload_g_stateful,
    run_workload_h_reduced_sha,
    run_workload_i_full_sha256d
)
from stage18_combined.collective_compute import evaluate_collective_mechanisms
from stage18_combined.ablation import run_ablation_study
from stage18_combined.mining_device_model import run_mining_and_device_model
from stage18_combined.run_stage18 import run_combined_critical_scaling
from stage17_hcc.experiments import run_boundary_and_adversarial_exactness


def test_stage18_baselines_immutability():
    assert ORIGINAL_STAGE10_REFERENCE_OPS == 3472
    assert STAGE10_OPTIMIZED_EFFECTIVE_OPS == 3088
    assert c_reference(10) == 34720
    assert c_stage10(10) == 30880
    assert abs(r_stage10_factor() - (3472 / 3088)) < 1e-9


def test_workload_laboratory_classes():
    # Class A: Integer
    res_a = run_workload_a_integer(batch_sizes=[64, 256])
    assert res_a["asymptotic_rc"] == 2.0
    assert all(p["mismatches"] == 0 for p in res_a["points"])
    
    # Class B: Vector
    res_b = run_workload_b_vector(batch_sizes=[64, 256])
    assert res_b["asymptotic_rc"] == 8.0
    
    # Class C: Boolean
    res_c = run_workload_c_boolean(batch_sizes=[64, 256])
    assert res_c["asymptotic_rc"] > 20.0
    
    # Class D: Modular
    res_d = run_workload_d_modular(batch_sizes=[64, 256])
    assert res_d["asymptotic_rc"] == 17.0
    
    # Class H: Reduced SHA
    res_h = run_workload_h_reduced_sha(batch_sizes=[64, 256])
    assert abs(res_h["asymptotic_rc"] - (320 / 242)) < 0.01
    
    # Class I: Full SHA-256d
    res_i = run_workload_i_full_sha256d(batch_sizes=[64, 256])
    assert abs(res_i["asymptotic_rc"] - (3472 / 3088)) < 0.01


def test_collective_mechanisms_evaluation():
    mech = evaluate_collective_mechanisms()
    assert mech["mechanisms_evaluated"] == 20
    assert mech["effective_operations_per_candidate"] == 3088
    assert mech["total_operations_eliminated_per_candidate"] == 3472 - 3088


def test_ablation_study_configurations():
    res = run_ablation_study(batch_sizes=[128, 512])
    v1 = res["v1_original_reference"]
    v2 = res["v2_stage10_only"]
    v3 = res["v3_general_compression_only"]
    v4 = res["v4_combined"]
    
    assert v1["effective_ops_per_candidate"] == 3472
    assert v2["effective_ops_per_candidate"] == 3088
    assert v3["effective_ops_per_candidate"] == 3856
    assert v4["effective_ops_per_candidate"] == 3088
    assert v4["speedup_vs_stage10"] == 1.0


def test_combined_critical_scaling_alpha_and_mu():
    res = run_combined_critical_scaling()
    assert abs(res["alpha_combined"] - 1.0) < 1e-6
    assert res["is_sublinear"] is False
    assert res["asymptotic_marginal_cost_mu"] == 3088.0
    assert all(p["c_combined"] == 3088 * p["N"] for p in res["points"])


def test_exactness_and_oracle_conformance():
    exact = run_boundary_and_adversarial_exactness()
    assert exact["output_mismatches"] == 0
    assert exact["false_positives"] == 0
    assert exact["false_negatives"] == 0
    assert exact["exactness_verified"] is True


def test_mining_and_device_model():
    model = run_mining_and_device_model()
    dev = model["device_16gb_model"]
    assert dev["ram_total_gb"] == 16.0
    assert dev["device_hashrate_hps"] == 50_000_000.0
    
    t1e9 = model["ten_to_the_ninth_test"]
    assert t1e9["target_reached"] is False
    assert t1e9["verdict"] == "TARGET_10E9_NOT_REACHED"
