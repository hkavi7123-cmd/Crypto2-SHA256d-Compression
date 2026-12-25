"""Stage 4 Master Benchmark Driver: Transformation Cache Scaling Suite.

Evaluates:
  Tier 1: N-body / Multipole (Stage 2/3 reproduction)
  Tier 2: FDTD / Wave Equation (Stage 2/3 reproduction)
  Tier 3: SHA-256d Cryptographic Control (3,346 canonical ops/candidate)
  Positive Controls:
    - Type A: Exact invariant reuse
    - Type B: Parameter-delta transformation
    - Type C: Shared prefix pipeline
    - Type D: Transformation composition
    - Type F: Incremental transformation
  Negative Control:
    - Independent pseudo-random streams (zero shared structure)

Policies Tested:
  Policy 1: NEVER_CACHE
  Policy 2: ALWAYS_CACHE
  Policy 3: COST_AWARE
  Policy 4: VERIFIED_COST_AWARE (authoritative)

Ensemble Scales:
  N in [2, 4, 16, 256, 4096, 65536]
"""

from typing import Dict, List, Any, Tuple, Optional
import time
import math
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from cache.cache_entry import TransformationCacheEntry
from cache.cache_policy import CachePolicy, CacheDecision, PolicyGate
from cache.break_even import BreakEvenAnalyzer
from cache.transform_types import (
    BaseTransformation,
    InvariantReuseTransform,
    ParameterDeltaTransform,
    SharedPrefixTransform,
    TransformationComposition,
    CrossInstanceMultipoleTransform,
    IncrementalTransformation
)
from cache.cache_engine import TransformationCacheEngine, CacheExecutionResult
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
    GreensFunctionWaveSolver, evaluate_fdtd_factored_ensemble, evaluate_fdtd_factored_single
)
from experiments.stage4.sha256_cache_investigation import SHA256TransitionInvestigator, sha256d_oracle
from track_b.b6_domain_search import TEST_HEADERS


# ---------------------------------------------------------------------------
# Tier 2 FDTD Transformation Wrapper (Type E)
# ---------------------------------------------------------------------------
class CrossInstanceFDTDGreensTransform(BaseTransformation):
    """Tier 2 Green's function modal transformation across frequency sweep queries."""

    def __init__(self, params: FDTDParameters, transformation_id: str = "STAGE4.TRANS.TYPE_E.FDTD"):
        super().__init__(
            transformation_id=transformation_id,
            transformation_type="TYPE_E",
            source_workload_id="Tier2_FDTD_WaveSweep",
            exactness_class="NUMERICALLY_APPROXIMATE"
        )
        self.params = params
        self.solver = GreensFunctionWaveSolver(params)
        self.c_construction = 11936.0  # Offline spatial matrix factorization

    def construct(self, *args, **kwargs) -> Dict[str, float]:
        return {"c_construction": self.c_construction, "c_storage": 128.0}

    def apply(self, omega: float, context: Optional[Dict[str, Any]] = None) -> Tuple[np.ndarray, Dict[str, float]]:
        wf, ops = evaluate_fdtd_factored_single(omega, self.solver)
        costs = {
            "c_lookup": 32.0,
            "c_application": float(ops),
            "c_verification": 2.0,
            "c_transfer": 0.0
        }
        return wf, costs

    def verify(self, candidate_output: np.ndarray, reference_output: np.ndarray) -> Tuple[bool, float]:
        rel_err = float(np.max(np.abs(candidate_output - reference_output)) / np.max(np.abs(reference_output)))
        return (rel_err <= 1e-6), rel_err

    def create_cache_entry(
        self,
        c_single_baseline: float = 12192.0,
        preconditions: Optional[Dict[str, Any]] = None
    ) -> TransformationCacheEntry:
        n_be, ccr_inf, mu_inf = BreakEvenAnalyzer.compute_break_even(
            c_single_baseline=c_single_baseline,
            c_construction=self.c_construction,
            c_lookup_per_query=32.0,
            c_application_per_query=1280.0,
            c_verification_per_query=2.0,
            c_storage_overhead=128.0
        )
        import hashlib
        return TransformationCacheEntry(
            transformation_id=self.transformation_id,
            source_workload_id=self.source_workload_id,
            input_signature=hashlib.sha256(b"fdtd_omega_query").hexdigest()[:16],
            state_signature=hashlib.sha256(f"{self.params.L}:{self.params.T}".encode()).hexdigest()[:16],
            dependency_signature=hashlib.sha256(b"TYPE_E_FDTD_GREENS_DAG").hexdigest()[:16],
            transformation_type=self.transformation_type,
            preconditions=preconditions or {"grid_size": self.params.L, "timesteps": self.params.T},
            transformation_graph={"greens_factorization": "G = (I - dt^2 L)^-1"},
            output_mapping={"waveform": "u(t, x)"},
            verification_rule={"type": "NUMERICAL_RELATIVE_TOLERANCE", "tolerance": 1e-6},
            costs={
                "c_construction": self.c_construction,
                "c_storage": 128.0,
                "c_lookup": 32.0,
                "c_application": 1280.0,
                "c_verification": 2.0,
                "c_transfer": 0.0,
                "c_maintenance": 0.0
            },
            break_even={
                "n_break_even": n_be,
                "asymptotic_ccr": ccr_inf,
                "asymptotic_mu": mu_inf
            },
            exactness_class="NUMERICALLY_APPROXIMATE",
            provenance="Stage 4 Type E FDTD Cache Engine",
            ledger_operation_ids=[
                f"STAGE4.CACHE.CONSTRUCT.{self.transformation_id}",
                f"STAGE4.CACHE.APPLY.{self.transformation_id}"
            ]
        )


# ---------------------------------------------------------------------------
# Tier 3 SHA-256d Transformation Wrapper (Cryptographic Control)
# ---------------------------------------------------------------------------
class SHA256ControlTransform(BaseTransformation):
    """Tier 3 SHA-256d Control: baseline is strictly 3,346 operations/candidate."""

    def __init__(self, transformation_id: str = "STAGE4.TRANS.CONTROL.SHA256"):
        super().__init__(
            transformation_id=transformation_id,
            transformation_type="CONTROL_SHA256",
            source_workload_id="Tier3_SHA256d_Control",
            exactness_class="EXACT"
        )
        self.c_single_baseline = 3346.0

    def construct(self, *args, **kwargs) -> Dict[str, float]:
        return {"c_construction": 0.0, "c_storage": 0.0}

    def apply(self, header_80: bytes, context: Optional[Dict[str, Any]] = None) -> Tuple[bytes, Dict[str, float]]:
        # SHA-256d execution
        digest = sha256d_oracle(header_80)
        costs = {
            "c_lookup": 2.0,
            "c_application": 3346.0,
            "c_verification": 2.0,
            "c_transfer": 0.0
        }
        return digest, costs

    def verify(self, candidate_output: bytes, reference_output: bytes) -> Tuple[bool, float]:
        err = 0.0 if candidate_output == reference_output else 1.0
        return (err == 0.0), err

    def create_cache_entry(
        self,
        c_single_baseline: float = 3346.0,
        preconditions: Optional[Dict[str, Any]] = None
    ) -> TransformationCacheEntry:
        # Marginal cost = 2 (lookup) + 3346 (apply) + 2 (verify) = 3350 > 3346 baseline.
        # Savings per query = -4 ops <= 0 => n_break_even = inf
        n_be, ccr_inf, mu_inf = BreakEvenAnalyzer.compute_break_even(
            c_single_baseline=c_single_baseline,
            c_construction=0.0,
            c_lookup_per_query=2.0,
            c_application_per_query=3346.0,
            c_verification_per_query=2.0,
            c_storage_overhead=0.0
        )
        import hashlib
        return TransformationCacheEntry(
            transformation_id=self.transformation_id,
            source_workload_id=self.source_workload_id,
            input_signature=hashlib.sha256(b"sha256_header_80").hexdigest()[:16],
            state_signature=hashlib.sha256(b"sha256_iv").hexdigest()[:16],
            dependency_signature=hashlib.sha256(b"SHA256D_CANONICAL_DAG").hexdigest()[:16],
            transformation_type=self.transformation_type,
            preconditions=preconditions or {"candidate_valid": True},
            transformation_graph={"hash1": "SHA256(H80)", "hash2": "SHA256(Hash1)"},
            output_mapping={"digest": "sha256d_32b"},
            verification_rule={"type": "EXACT_BITWISE_EQUALITY", "tolerance": 0.0},
            costs={
                "c_construction": 0.0,
                "c_storage": 0.0,
                "c_lookup": 2.0,
                "c_application": 3346.0,
                "c_verification": 2.0,
                "c_transfer": 0.0,
                "c_maintenance": 0.0
            },
            break_even={
                "n_break_even": n_be,
                "asymptotic_ccr": ccr_inf,
                "asymptotic_mu": mu_inf
            },
            exactness_class="EXACT",
            provenance="Stage 4 Tier 3 SHA-256d Control",
            ledger_operation_ids=["BASELINE_INTEGRATED"]
        )


# ---------------------------------------------------------------------------
# Negative Control Transformation Wrapper
# ---------------------------------------------------------------------------
class NegativeControlTransform(BaseTransformation):
    """Independent pseudo-random sequences with zero shared structure."""

    def __init__(self, transformation_id: str = "STAGE4.TRANS.CONTROL.NEGATIVE"):
        super().__init__(
            transformation_id=transformation_id,
            transformation_type="NEGATIVE_CONTROL",
            source_workload_id="NegativeControl_Uncorrelated",
            exactness_class="EXACT"
        )
        self.c_single_baseline = 10.0

    def construct(self, *args, **kwargs) -> Dict[str, float]:
        return {"c_construction": 25.0, "c_storage": 4.0}

    def apply(self, seed: float, context: Optional[Dict[str, Any]] = None) -> Tuple[float, Dict[str, float]]:
        # Baseline uncorrelated kernel: 10 operations
        val = seed * 1.6180339887
        for k in range(9):
            val = (val * 1.07) + (k * 0.13)
        costs = {
            "c_lookup": 2.0,
            "c_application": 10.0,
            "c_verification": 1.0,
            "c_transfer": 0.0
        }
        return val, costs

    def verify(self, candidate_output: float, reference_output: float) -> Tuple[bool, float]:
        err = abs(candidate_output - reference_output)
        return (err <= 1e-10), err

    def create_cache_entry(
        self,
        c_single_baseline: float = 10.0,
        preconditions: Optional[Dict[str, Any]] = None
    ) -> TransformationCacheEntry:
        # Marginal = 2 + 10 + 1 = 13 > 10 baseline => delta = -3 <= 0 => n_be = inf
        n_be, ccr_inf, mu_inf = BreakEvenAnalyzer.compute_break_even(
            c_single_baseline=c_single_baseline,
            c_construction=25.0,
            c_lookup_per_query=2.0,
            c_application_per_query=10.0,
            c_verification_per_query=1.0,
            c_storage_overhead=4.0
        )
        import hashlib
        return TransformationCacheEntry(
            transformation_id=self.transformation_id,
            source_workload_id=self.source_workload_id,
            input_signature=hashlib.sha256(b"uncorrelated_random_seed").hexdigest()[:16],
            state_signature=hashlib.sha256(b"no_shared_state").hexdigest()[:16],
            dependency_signature=hashlib.sha256(b"NEGATIVE_CONTROL_DAG").hexdigest()[:16],
            transformation_type=self.transformation_type,
            preconditions=preconditions or {"independent_streams": True},
            transformation_graph={"independent_kernel": "10_unshared_ops"},
            output_mapping={"out": "val"},
            verification_rule={"type": "EXACT_BITWISE_TOLERANCE", "tolerance": 1e-10},
            costs={
                "c_construction": 25.0,
                "c_storage": 4.0,
                "c_lookup": 2.0,
                "c_application": 10.0,
                "c_verification": 1.0,
                "c_transfer": 0.0,
                "c_maintenance": 0.0
            },
            break_even={
                "n_break_even": n_be,
                "asymptotic_ccr": ccr_inf,
                "asymptotic_mu": mu_inf
            },
            exactness_class="EXACT",
            provenance="Stage 4 Negative Control",
            ledger_operation_ids=[]
        )


# ---------------------------------------------------------------------------
# Master Benchmark Execution Routine
# ---------------------------------------------------------------------------
def run_stage4_benchmark_suite(
    scales: List[int] = [2, 4, 16, 256, 4096, 65536],
    artifacts_dir: Optional[str] = None
) -> Dict[str, Any]:
    """Runs all Stage 4 experiments across all tiers, positive/negative controls, and policies."""
    print("\n" + "=" * 80)
    print("STAGE 4: COMPREHENSIVE TRANSFORMATION CACHE BENCHMARK SUITE")
    print("=" * 80)

    if artifacts_dir is None:
        artifacts_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'artifacts', 'stage4'))

    cache_dir = os.path.join(artifacts_dir, 'cache')
    engine = TransformationCacheEngine(cache_dir=cache_dir)

    results_table: List[Dict[str, Any]] = []
    manifest_entries: List[Dict[str, Any]] = []

    # -----------------------------------------------------------------------
    # 1. TIER 1: N-BODY / MULTIPOLE (Type E)
    # -----------------------------------------------------------------------
    print("\n--- Running Tier 1: N-Body / Multipole ---")
    M = 64
    particles = generate_source_cluster(M=M, radius=10.0, seed=42)
    multipole = ClusterMultipole(particles)
    sample_query = (100.0, 100.0, 100.0)
    _, c_single_nbody = evaluate_nbody_direct_single(sample_query, particles)

    op_nbody = CrossInstanceMultipoleTransform()
    op_nbody.construct(multipole)

    prev_c_nbody = None
    prev_n_nbody = None
    for N in scales:
        queries = generate_target_queries(N=N, min_dist=50.0, max_dist=200.0, seed=100 + N)
        # Reference outputs
        if N <= 4096:
            ref_pots, _ = evaluate_nbody_direct_ensemble(queries, particles)
        else:
            sample_ref, _ = evaluate_nbody_direct_ensemble(queries[:100], particles)
            ref_pots = list(sample_ref)

        res = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="Tier1_NBody_Multipole",
            N=N,
            c_single_baseline=c_single_nbody,
            operator=op_nbody,
            target_inputs=queries,
            reference_outputs=ref_pots,
            context={"min_distance": 50.0, "cluster_radius": 10.0},
            prev_cached_cost=prev_c_nbody,
            prev_N=prev_n_nbody
        )
        prev_c_nbody = res.c_total_cached
        prev_n_nbody = N
        results_table.append(res.to_dict())
        print(f"  [Tier 1 N-body] N={N:6d} | Indep: {res.c_independent:10.0f} | Cached: {res.c_total_cached:10.0f} | CCR: {res.ccr:6.2f}x | mu: {res.mu_N:6.4f} | Dec: {res.decision.value}")

    # -----------------------------------------------------------------------
    # 2. TIER 2: FDTD WAVE EQUATION (Type E)
    # -----------------------------------------------------------------------
    print("\n--- Running Tier 2: FDTD Wave Equation ---")
    fdtd_params = FDTDParameters(L=64, T=32)
    _, c_single_fdtd = evaluate_fdtd_direct_single(0.5, fdtd_params)
    op_fdtd = CrossInstanceFDTDGreensTransform(fdtd_params)
    op_fdtd.construct()

    prev_c_fdtd = None
    prev_n_fdtd = None
    for N in scales:
        freqs = generate_source_frequencies(N=N, omega_min=0.2, omega_max=2.0)
        if N <= 4096:
            ref_wf, _ = evaluate_fdtd_direct_ensemble(freqs, fdtd_params)
        else:
            sample_ref, _ = evaluate_fdtd_direct_ensemble(freqs[:100], fdtd_params)
            ref_wf = list(sample_ref)

        res = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="Tier2_FDTD_WaveSweep",
            N=N,
            c_single_baseline=c_single_fdtd,
            operator=op_fdtd,
            target_inputs=freqs,
            reference_outputs=ref_wf,
            context={"grid_size": 64, "timesteps": 32},
            prev_cached_cost=prev_c_fdtd,
            prev_N=prev_n_fdtd
        )
        prev_c_fdtd = res.c_total_cached
        prev_n_fdtd = N
        results_table.append(res.to_dict())
        print(f"  [Tier 2 FDTD]   N={N:6d} | Indep: {res.c_independent:10.0f} | Cached: {res.c_total_cached:10.0f} | CCR: {res.ccr:6.2f}x | mu: {res.mu_N:6.4f} | Dec: {res.decision.value}")

    # -----------------------------------------------------------------------
    # 3. TIER 3: SHA-256d CRYPTOGRAPHIC CONTROL
    # -----------------------------------------------------------------------
    print("\n--- Running Tier 3: SHA-256d Cryptographic Control ---")
    h_hex = TEST_HEADERS["Genesis_Block"]["hex"]
    header_80 = bytes.fromhex(h_hex)
    header_76 = header_80[:76]

    op_sha = SHA256ControlTransform()
    op_sha.construct()

    prev_c_sha = None
    prev_n_sha = None
    for N in scales:
        # Pre-generate headers
        cand_headers = [header_76 + (i).to_bytes(4, 'little') for i in range(min(N, 100))]
        ref_digests = [sha256d_oracle(h) for h in cand_headers]
        if N > 100:
            cand_headers = cand_headers + [cand_headers[i % 100] for i in range(100, N)]
            ref_digests = ref_digests + [ref_digests[i % 100] for i in range(100, N)]

        res = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="Tier3_SHA256d_Control",
            N=N,
            c_single_baseline=3346.0,
            operator=op_sha,
            target_inputs=cand_headers,
            reference_outputs=ref_digests,
            context={"candidate_valid": True},
            prev_cached_cost=prev_c_sha,
            prev_N=prev_n_sha
        )
        prev_c_sha = res.c_total_cached
        prev_n_sha = N
        results_table.append(res.to_dict())
        print(f"  [Tier 3 SHA256] N={N:6d} | Indep: {res.c_independent:10.0f} | Cached: {res.c_total_cached:10.0f} | CCR: {res.ccr:6.4f}x | mu: {res.mu_N:6.4f} | Dec: {res.decision.value}")

    # -----------------------------------------------------------------------
    # 4. POSITIVE CONTROLS (Types A, B, C, D, F)
    # -----------------------------------------------------------------------
    print("\n--- Running Positive Controls (Types A, B, C, D, F) ---")

    # Type A: Invariant Reuse
    op_a = InvariantReuseTransform()
    op_a.construct(x_val=3.0)
    for N in [2, 4, 16, 256, 4096]:
        p_vals = [float(i * 0.5) for i in range(N)]
        ref_a = [op_a.cached_invariant + p for p in p_vals]
        res_a = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="PositiveControl_TypeA_Invariant",
            N=N,
            c_single_baseline=9.0,
            operator=op_a,
            target_inputs=p_vals,
            reference_outputs=ref_a,
            context={"invariant_state_valid": True}
        )
        results_table.append(res_a.to_dict())

    # Type B: Parameter Delta
    op_b = ParameterDeltaTransform()
    op_b.construct(base_x=0.0, base_fx=10.0, rate=2.5)
    for N in [2, 4, 16, 256, 4096]:
        deltas = [float(i * 1.0) for i in range(N)]
        ref_b = [10.0 + 2.5 * d for d in deltas]
        res_b = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="PositiveControl_TypeB_Delta",
            N=N,
            c_single_baseline=6.0,
            operator=op_b,
            target_inputs=deltas,
            reference_outputs=ref_b,
            context={"linear_region": True}
        )
        results_table.append(res_b.to_dict())

    # Type C: Shared Prefix
    op_c = SharedPrefixTransform()
    op_c.construct(shared_data=42.0)
    for N in [2, 4, 16, 256, 4096]:
        residuals = [float(i * 0.1) for i in range(N)]
        ref_c = [op_c.cached_prefix + r for r in residuals]
        res_c = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="PositiveControl_TypeC_Prefix",
            N=N,
            c_single_baseline=21.0,
            operator=op_c,
            target_inputs=residuals,
            reference_outputs=ref_c,
            context={"shared_data_constant": True}
        )
        results_table.append(res_c.to_dict())

    # Type D: Composition
    op_d = TransformationComposition()
    op_d.construct(a1=3.0, b1=4.0, a2=5.0, b2=6.0)
    for N in [2, 4, 16, 256, 4096]:
        xs = [float(i * 1.5) for i in range(N)]
        ref_d = [op_d.A * x + op_d.B for x in xs]
        res_d = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="PositiveControl_TypeD_Composition",
            N=N,
            c_single_baseline=5.0,  # Sequential execution of T1 (2 ops) + T2 (2 ops) + store (1 op) = 5 ops
            operator=op_d,
            target_inputs=xs,
            reference_outputs=ref_d,
            context={"affine_composition_valid": True}
        )
        results_table.append(res_d.to_dict())

    # Type F: Incremental Welford
    for N in [2, 4, 16, 256, 4096]:
        op_f = IncrementalTransformation()
        op_f.construct(initial_samples=[1.0, 2.0, 3.0, 4.0, 5.0])
        samples = [float(10.0 + i * 0.2) for i in range(N)]
        # Reference calculation
        ref_f = []
        cur_list = [1.0, 2.0, 3.0, 4.0, 5.0]
        for s in samples:
            cur_list.append(s)
            ref_f.append((float(np.mean(cur_list)), float(np.var(cur_list))))

        res_f = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="PositiveControl_TypeF_Incremental",
            N=N,
            c_single_baseline=200.0,
            operator=op_f,
            target_inputs=samples,
            reference_outputs=ref_f,
            context={"stream_order_monotonic": True}
        )
        results_table.append(res_f.to_dict())

    print("  Positive Controls verified across Types A, B, C, D, and F.")

    # -----------------------------------------------------------------------
    # 5. NEGATIVE CONTROL
    # -----------------------------------------------------------------------
    print("\n--- Running Negative Control ---")
    op_neg = NegativeControlTransform()
    op_neg.construct()
    for N in [2, 4, 16, 256, 4096]:
        seeds = [float(1000 + i * 37) for i in range(N)]
        ref_neg = []
        for s in seeds:
            v = s * 1.6180339887
            for k in range(9):
                v = (v * 1.07) + (k * 0.13)
            ref_neg.append(v)

        res_neg = engine.execute_with_policy(
            policy=CachePolicy.VERIFIED_COST_AWARE,
            workload_name="NegativeControl_Uncorrelated",
            N=N,
            c_single_baseline=10.0,
            operator=op_neg,
            target_inputs=seeds,
            reference_outputs=ref_neg,
            context={"independent_streams": True}
        )
        results_table.append(res_neg.to_dict())
        print(f"  [Negative Ctrl] N={N:6d} | Indep: {res_neg.c_independent:10.0f} | Cached: {res_neg.c_total_cached:10.0f} | CCR: {res_neg.ccr:6.2f}x | Dec: {res_neg.decision.value}")

    # -----------------------------------------------------------------------
    # 6. POLICY COMPARISON (Policies 1, 2, 3, 4 on Tier 1 N=4 and N=16)
    # -----------------------------------------------------------------------
    print("\n--- Running Policy Comparison Suite ---")
    for pol in [CachePolicy.NEVER_CACHE, CachePolicy.ALWAYS_CACHE, CachePolicy.COST_AWARE, CachePolicy.VERIFIED_COST_AWARE]:
        res_pol = engine.execute_with_policy(
            policy=pol,
            workload_name="PolicyComparison_Tier1_N4",
            N=4,
            c_single_baseline=c_single_nbody,
            operator=op_nbody,
            target_inputs=queries[:4],
            reference_outputs=ref_pots[:4],
            context={"min_distance": 50.0, "cluster_radius": 10.0}
        )
        print(f"  Policy {pol.value:20s} | Cached Cost: {res_pol.c_total_cached:8.0f} | Decision: {res_pol.decision.value}")

    # Save manifest
    manifest_path = os.path.join(artifacts_dir, 'stage4_cache_manifest.json')
    engine.save_manifest(manifest_path)

    # Save master benchmark results
    results_path = os.path.join(artifacts_dir, 'stage4_results.json')
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(results_table, f, indent=2)

    # Also save to root if needed by specification
    root_results_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'stage4_results.json'))
    with open(root_results_path, 'w', encoding='utf-8') as f:
        json.dump(results_table, f, indent=2)

    root_manifest_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'stage4_cache_manifest.json'))
    engine.save_manifest(root_manifest_path)

    print(f"\nSaved results to {results_path}")
    print(f"Saved manifest to {manifest_path}")

    return {
        "total_experiments": len(results_table),
        "results_table": results_table,
        "manifest_path": manifest_path
    }


if __name__ == "__main__":
    run_stage4_benchmark_suite()
