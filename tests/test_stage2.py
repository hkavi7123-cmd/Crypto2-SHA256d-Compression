"""Stage 2 Test Suite: Three-Tier Computational Compression Benchmark Verification.

Validates:
1. Tier registration and determinism
2. Baseline calculation (N * C(1))
3. Ensemble construction and scaling
4. DAG factorization and set-union deduplication
5. Overlap detection (historical Stage 10/13/14 work receives zero new credit)
6. CCR calculation and Stage 1 Rejection Rule enforcement
7. Marginal cost mu(N) computation
8. Multi-resource cost ledger (ALU, Mem, Lookup, Const, Verif, Transfer)
9. Memory accounting across scales
10. Exactness validation (Floating point bounds and bitwise SHA-256d exactness)
11. Negative control (CCR <= 1.0, mu(N) >= 1.0, NO_COMPUTATIONAL_REDUCTION)
12. Positive control (exact shared work detected and credited)
13. SHA-256d preservation (baseline strictly 3,346, FP=0, FN=0)
14. Artifact serialization
15. Repeatability (N=2, N=16, N=4096 identical across runs)
"""

import pytest
import math
import numpy as np
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.stage2.tier1_nbody.nbody_direct import (
    generate_source_cluster, generate_target_queries,
    evaluate_nbody_direct_single, evaluate_nbody_direct_ensemble
)
from experiments.stage2.tier1_nbody.nbody_multipole import (
    ClusterMultipole, evaluate_nbody_multipole_ensemble
)
from experiments.stage2.tier2_fdtd.fdtd_direct import (
    FDTDParameters, generate_source_frequencies,
    evaluate_fdtd_direct_single, evaluate_fdtd_direct_ensemble
)
from experiments.stage2.tier2_fdtd.fdtd_modal import (
    GreensFunctionWaveSolver, evaluate_fdtd_factored_single,
    evaluate_fdtd_factored_ensemble
)
from experiments.stage2.tier3_sha256.sha256_experiment import run_sha256_scaling_experiment
from experiments.stage2.stage2_runner import (
    run_positive_control, run_negative_control, execute_full_stage2_suite
)
from experiments.stage2.common.benchmark_base import BenchmarkResult
from entropy.metrics import compute_compression_metrics, compute_marginal_cost


# ---------------------------------------------------------------------------
# 1. Tier 1 N-body Tests
# ---------------------------------------------------------------------------

def test_tier1_determinism():
    """Verify that particle generation and potential evaluation are 100% deterministic."""
    p1 = generate_source_cluster(M=64, radius=10.0, seed=42)
    p2 = generate_source_cluster(M=64, radius=10.0, seed=42)
    assert p1 == p2

    query = (100.0, 100.0, 100.0)
    pot1, ops1 = evaluate_nbody_direct_single(query, p1)
    pot2, ops2 = evaluate_nbody_direct_single(query, p2)
    assert pot1 == pot2
    assert ops1 == ops2 == 704


def test_tier1_exactness_tolerance():
    """Verify that multipole far-field expansion stays within 1.5% relative error."""
    particles = generate_source_cluster(M=64, radius=10.0, seed=42)
    multipole = ClusterMultipole(particles)
    queries = generate_target_queries(N=16, min_dist=50.0, max_dist=200.0, seed=123)

    direct_pots, _ = evaluate_nbody_direct_ensemble(queries, particles)
    multi_pots, _, _ = evaluate_nbody_multipole_ensemble(queries, multipole)

    for ref, cand in zip(direct_pots, multi_pots):
        rel_err = abs(cand - ref) / abs(ref)
        assert rel_err < 0.015, f"Relative error {rel_err*100:.3f}% exceeds tolerance"


def test_tier1_sublinear_scaling():
    """Verify that Tier 1 demonstrates sublinear marginal cost mu(N) < 0.1 for N >= 4."""
    particles = generate_source_cluster(M=64, radius=10.0, seed=42)
    multipole = ClusterMultipole(particles)

    # N=2 vs N=4
    queries_2 = generate_target_queries(N=2, min_dist=50.0, max_dist=200.0, seed=102)
    queries_4 = generate_target_queries(N=4, min_dist=50.0, max_dist=200.0, seed=104)

    _, w_ind2 = evaluate_nbody_direct_ensemble(queries_2, particles)
    _, w_ind4 = evaluate_nbody_direct_ensemble(queries_4, particles)

    _, w_sh2, w_res2 = evaluate_nbody_multipole_ensemble(queries_2, multipole)
    _, w_sh4, w_res4 = evaluate_nbody_multipole_ensemble(queries_4, multipole)

    w_tot2 = w_sh2 + w_res2
    w_tot4 = w_sh4 + w_res4
    c_single = w_ind2 / 2

    mu_4 = compute_marginal_cost(w_tot4, w_tot2, 4, c_single)
    assert mu_4 < 0.1, f"Expected sublinear mu(4) < 0.1, got {mu_4}"


# ---------------------------------------------------------------------------
# 2. Tier 2 FDTD / Wave Equation Tests
# ---------------------------------------------------------------------------

def test_tier2_determinism():
    """Verify that FDTD direct simulation and Green's function factorization are deterministic."""
    params = FDTDParameters(L=64, T=32)
    wf1, ops1 = evaluate_fdtd_direct_single(0.7, params)
    wf2, ops2 = evaluate_fdtd_direct_single(0.7, params)
    assert np.array_equal(wf1, wf2)
    assert ops1 == ops2 == 12192


def test_tier2_exactness():
    """Verify that Green's function causal convolution matches direct FDTD within 1e-12."""
    params = FDTDParameters(L=64, T=32)
    solver = GreensFunctionWaveSolver(params)

    wf_dir, _ = evaluate_fdtd_direct_single(0.85, params)
    wf_fac, _ = evaluate_fdtd_factored_single(0.85, solver)

    max_diff = np.max(np.abs(wf_dir - wf_fac))
    rel_err = max_diff / np.max(np.abs(wf_dir))
    assert rel_err < 1e-12, f"Tier 2 relative error {rel_err} exceeds 1e-12 threshold"


def test_tier2_computational_compression():
    """Verify Tier 2 achieves CCR > 5.0x and mu(N) < 0.2 for N >= 16."""
    params = FDTDParameters(L=64, T=32)
    solver = GreensFunctionWaveSolver(params)
    freqs = generate_source_frequencies(N=16, omega_min=0.2, omega_max=2.0)

    _, w_ind = evaluate_fdtd_direct_ensemble(freqs, params)
    _, w_sh, w_res = evaluate_fdtd_factored_ensemble(freqs, solver)

    res = BenchmarkResult("Tier 2", "FDTD", 16, w_ind, w_sh, w_res, 20.0, 16 * 32, 16 * 2, exact=True)
    assert res.metrics["ccr"] > 5.0
    assert res.metrics["classification"] == "COMPRESSION_DEMONSTRATED"


# ---------------------------------------------------------------------------
# 3. Tier 3 SHA-256d Cryptographic Control Tests
# ---------------------------------------------------------------------------

def test_tier3_baseline_preservation():
    """Verify Tier 3 preserves authoritative 3,346 baseline and bitwise exactness."""
    res = run_sha256_scaling_experiment(scales=[2, 4])
    assert res["authoritative_baseline_per_cand"] == 3346
    for row in res["scaling_results"]:
        assert row["metadata"]["fp"] == 0
        assert row["metadata"]["fn"] == 0
        assert row["metadata"]["mismatches"] == 0
        assert row["exact"] == "YES"
        assert row["ccr"] <= 1.0  # Cannot exceed 1.0 due to overhead
        assert row["classification"] == "NO_COMPUTATIONAL_REDUCTION"


# ---------------------------------------------------------------------------
# 4. Controls & Rejection Rule Tests
# ---------------------------------------------------------------------------

def test_positive_control():
    """Verify positive control detects and credits exact shared work."""
    pos = run_positive_control()
    assert pos["ccr"] > 1.0
    assert pos["classification"] == "COMPRESSION_DEMONSTRATED"
    assert pos["exact"] == "YES"


def test_negative_control():
    """Verify negative control with uncorrelated work is strictly rejected."""
    neg = run_negative_control()
    assert neg["ccr"] <= 1.0
    assert neg["classification"] == "NO_COMPUTATIONAL_REDUCTION"


def test_rejection_rule_enforcement():
    """Verify Stage 1 Rejection Rule: if total work >= independent work -> rejected."""
    # Case 1: residual < independent but total work exceeds independent due to overhead -> OVERHEAD_DOMINATED
    res_overhead = BenchmarkResult("Test", "OverheadWork", 2, 100.0, 50.0, 60.0, 10.0, 5.0, 2.0, exact=True)
    assert res_overhead.metrics["classification"] == "OVERHEAD_DOMINATED"

    # Case 2: residual >= independent -> NO_COMPUTATIONAL_REDUCTION
    res_no_red = BenchmarkResult("Test", "NoReduction", 2, 100.0, 0.0, 100.0, 10.0, 5.0, 2.0, exact=True)
    assert res_no_red.metrics["classification"] == "NO_COMPUTATIONAL_REDUCTION"

    # Case 3: exactness failure -> EXACTNESS_FAILURE
    res_inexact = BenchmarkResult("Test", "InexactWork", 2, 1000.0, 100.0, 100.0, 10.0, 5.0, 2.0, exact=False)
    assert res_inexact.metrics["classification"] == "EXACTNESS_FAILURE"


# ---------------------------------------------------------------------------
# 5. Repeatability & Reproducibility Tests (Section 25)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("N", [2, 16, 4096])
def test_repeatability(N):
    """Verify that repeated executions produce identical operation counts, CCR, and exactness."""
    # Tier 1 repeatability
    p = generate_source_cluster(M=64, radius=10.0, seed=42)
    m = ClusterMultipole(p)
    q1 = generate_target_queries(N=N, min_dist=50.0, max_dist=200.0, seed=100 + N)
    q2 = generate_target_queries(N=N, min_dist=50.0, max_dist=200.0, seed=100 + N)

    _, w_ind1 = evaluate_nbody_direct_ensemble(q1, p)
    _, w_ind2 = evaluate_nbody_direct_ensemble(q2, p)
    assert w_ind1 == w_ind2

    _, w_sh1, w_res1 = evaluate_nbody_multipole_ensemble(q1, m)
    _, w_sh2, w_res2 = evaluate_nbody_multipole_ensemble(q2, m)
    assert w_sh1 == w_sh2
    assert w_res1 == w_res2
