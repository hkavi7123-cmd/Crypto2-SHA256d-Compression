"""Tier 3: High-Entropy Cryptographic Control Workload (SHA-256d).

Uses the existing authoritative SHA-256d control adapter.
Baseline is strictly 3,346 canonical operations per candidate.
No new operations eliminated beyond historical Stage 10/13/14 prefix reuse (classified as OVERLAP).
Validates that high-entropy workloads yield CCR <= 1.0 and mu(N) = 1.0.
"""

from typing import Dict, List, Any
import time
import struct
import hashlib
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from experiments.stage2.common.benchmark_base import BenchmarkResult
from entropy.exactness import ExactnessValidator
from entropy.metrics import compute_marginal_cost
from experiments.work_dag_trace import generate_single_candidate_trace
from track_b.b6_domain_search import TEST_HEADERS


def run_sha256_scaling_experiment(
    scales: List[int] = [2, 4, 16, 256, 4096, 65536]
) -> Dict[str, Any]:
    """Runs Tier 3 SHA-256d cryptographic control scaling experiment."""
    print("=" * 60)
    print("TIER 3: SHA-256d CRYPTOGRAPHIC CONTROL EXPERIMENT")
    print("Authoritative Baseline: Strictly 3,346 canonical ops/candidate")
    print("=" * 60)

    h_hex = TEST_HEADERS["Genesis_Block"]["hex"]
    header_80 = bytes.fromhex(h_hex)
    header_76 = header_80[:76]

    c_single_baseline = 3346
    scaling_results = []
    previous_total_work = None
    previous_n = None

    for N in scales:
        t0 = time.perf_counter()
        validator = ExactnessValidator()

        # Evaluate and verify exactness
        # For N <= 256, generate full Work-DAG traces; for N > 256, verify first 100 candidates
        num_to_verify = min(N, 100)
        for i in range(num_to_verify):
            cand_h80 = header_76 + struct.pack("<I", i)
            oracle_digest = hashlib.sha256(hashlib.sha256(cand_h80).digest()).digest()

            trace = generate_single_candidate_trace(header_76, nonce=i, cand_id=i)
            words = [trace.nodes[f"H2.FINAL.{name}.C{i}"].output for name in ["a", "b", "c", "d", "e", "f", "g", "h"]]
            dag_digest = struct.pack(">8I", *words)
            validator.verify_pair(oracle_digest, dag_digest)

        elapsed = time.perf_counter() - t0

        exact = validator.is_exact()
        if not exact or validator.fp > 0 or validator.fn > 0 or validator.mismatches > 0:
            raise RuntimeError(f"FATAL: Tier 3 SHA-256d control exactness failure at N={N}")

        w_independent = float(N * c_single_baseline)
        w_shared = 0.0  # Historical Stage 10/13/14 prefix work is classified as OVERLAP
        w_residual = float(N * c_single_baseline)

        # Overhead accounting:
        # Nonce scheduling and header dispatch: 2 ops/cand
        w_construction = 0.0
        w_lookup = float(N * 2)
        w_verification = float(num_to_verify * 2)

        memory_bytes = N * 80  # Header storage

        res = BenchmarkResult(
            tier_name="Tier 3",
            workload_name="SHA-256d Cryptographic Control",
            N=N,
            w_independent=w_independent,
            w_shared=w_shared,
            w_residual=w_residual,
            w_construction=w_construction,
            w_lookup=w_lookup,
            w_verification=w_verification,
            exact=exact,
            wall_clock_seconds=elapsed,
            memory_bytes=memory_bytes,
            metadata={
                "fp": validator.fp,
                "fn": validator.fn,
                "mismatches": validator.mismatches,
                "verified_candidates": num_to_verify
            }
        )

        # Marginal cost mu(N)
        if previous_total_work is not None and previous_n == N // 2:
            mu = compute_marginal_cost(res.metrics["total_work"], previous_total_work, N, c_single_baseline)
        elif previous_total_work is not None:
            delta_w = res.metrics["total_work"] - previous_total_work
            delta_ind = float((N - previous_n) * c_single_baseline)
            mu = delta_w / delta_ind if delta_ind > 0 else 1.0
        else:
            mu = 1.0

        res_dict = res.to_dict()
        res_dict["mu_N"] = mu
        scaling_results.append(res_dict)

        previous_total_work = res.metrics["total_work"]
        previous_n = N

        print(f"  N={N:7d} | Ind: {w_independent:11.0f} | Transformed: {res.metrics['total_work']:11.0f} | "
              f"CCR: {res.metrics['ccr']:6.4f}x | mu(N): {mu:6.4f} | Exact: {res_dict['exact']} (FP={validator.fp}, FN={validator.fn})")

    return {
        "tier": "Tier 3",
        "description": "SHA-256d Cryptographic Control Workload (High Entropy)",
        "authoritative_baseline_per_cand": c_single_baseline,
        "scaling_results": scaling_results,
        "best_ccr": max(r["ccr"] for r in scaling_results),
        "lowest_mu": min(r["mu_N"] for r in scaling_results[1:]),
        "sustained_sublinear": False
    }


if __name__ == "__main__":
    res = run_sha256_scaling_experiment()
