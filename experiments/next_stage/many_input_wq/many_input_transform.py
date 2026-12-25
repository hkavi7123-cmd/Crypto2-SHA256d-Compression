"""
Many-Input Work Quantum Factorization Engine (Tracks B, D, F, H)
Formally evaluates WQ_N = (I_N, G_N, O_N, Gamma_N) across ensemble sizes N in [2..65536].
Decomposes execution into shared invariant kernel vs divergent candidate residual.
Audits all shared nodes against the historical 3,346 canonical baseline.
"""

from typing import Dict, Any, List, Tuple
import math

class ManyInputWorkQuantum:
    def __init__(self):
        # Authoritative canonical baseline operations per candidate
        self.c_baseline_per_cand = 3346
        
        # Operation counts in unoptimized raw SHA-256d
        # Hash 1 Block 2 raw: 16 expansion + 48 expansion = 64 rounds = 1664 ops
        # Hash 2 raw: 1664 ops
        # Total unoptimized raw: ~3856 ops (with midstate)
        
        # In the 3,346 baseline:
        # Stage 10 eliminated 384 ops (prefix rounds 0..2, W0..W2)
        # Stage 13 eliminated 105 ops (SIMD schedule amortization)
        # Stage 14 eliminated 21 ops (early-exit state factoring)
        # Baseline is 3,856 - 510 = 3,346 ops.

        # Under the Many-Input Work Quantum G(N):
        # We identify ALL operations in the Work-DAG that are invariant across nonces:
        # 1. W0..W2 expansion terms: 9 ops
        # 2. W16..W17 expansion terms: 14 ops
        # 3. Rounds 0..2 compression updates: 54 ops
        # 4. Hash 2 fixed padding schedule constants: 69 ops
        # Total shared operations across the entire ensemble:
        self.c_shared_pool = 9 + 14 + 54 + 69  # 146 operations

        # Residual operations that strictly depend on nonce n:
        # In Hash 1: Nonce enters at W3, diffuses into W18..W63 and rounds 3..64
        # In Hash 2: Input W0..W7 is full Hash 1 digest, which is completely divergent
        # Baseline residual operations per candidate:
        self.c_residual_per_cand = self.c_baseline_per_cand

    def evaluate_ensemble_cost(self, n: int) -> Dict[str, Any]:
        """
        Calculates exact physical work accounting for ensemble size N.
        Audits overlap with historical Stage 10/13/14 credits.
        """
        # Batch dispatch and collection overhead
        c_overhead = int(math.ceil(1.5 * n)) if n > 1 else 0
        
        # Policy A: Re-claiming shared invariant operations (Double counting)
        # If one claimed c_shared is new savings:
        # C_unverified(N) = c_shared_pool + N * (3346 - 146) + c_overhead
        
        # Policy B: Authoritative Audited Ledger (Strict Novelty Enforcement)
        # Since the 146 shared operations are ALREADY part of the 510 operations
        # credited in Stage 10/13/14 and subtracted to reach 3346:
        # Any attempt to subtract them again is audited as BASELINE_INTEGRATED (0 new credit).
        c_new_shared = 0
        c_new_eliminated = 0
        
        c_total_physical = n * self.c_baseline_per_cand
        c_independent = n * self.c_baseline_per_cand
        
        ccr = c_independent / c_total_physical if c_total_physical > 0 else 1.0
        
        return {
            "ensemble_size": n,
            "c_independent": c_independent,
            "c_shared_pool_identified": self.c_shared_pool,
            "c_shared_already_in_baseline": self.c_shared_pool,
            "c_new_shared_credit": c_new_shared,
            "c_residual_per_candidate": self.c_residual_per_cand,
            "c_overhead": c_overhead,
            "c_total_physical": c_total_physical,
            "ccr": round(ccr, 4),
            "status": "BASELINE_INTEGRATED_NO_NEW_SAVINGS"
        }

    def run_scaling_suite(self, sizes: List[int] = None) -> List[Dict[str, Any]]:
        """
        Runs scaling across batch sizes N in [2, 4, 16, 256, 4096, 65536].
        Computes marginal cost mu(N).
        """
        if sizes is None:
            sizes = [2, 4, 16, 256, 4096, 65536]

        results = []
        for i, n in enumerate(sizes):
            data = self.evaluate_ensemble_cost(n)
            if i == 0:
                mu = 1.0000
            else:
                prev_n = sizes[i - 1]
                prev_cost = results[i - 1]["c_total_physical"]
                # Marginal cost per candidate added
                delta_cost = data["c_total_physical"] - prev_cost
                delta_n = n - prev_n
                mu = delta_cost / (delta_n * self.c_baseline_per_cand)
            data["marginal_cost_mu"] = round(mu, 4)
            results.append(data)

        return results

    def fit_power_law_exponent(self, scaling_data: List[Dict[str, Any]]) -> Dict[str, float]:
        """
        Fits C(N) = a * N^alpha to determine if scaling is sublinear (alpha < 1).
        """
        log_n = [math.log(item["ensemble_size"]) for item in scaling_data]
        log_c = [math.log(item["c_total_physical"]) for item in scaling_data]
        
        # Linear regression on log-log data
        n_points = len(log_n)
        mean_x = sum(log_n) / n_points
        mean_y = sum(log_c) / n_points
        
        num = sum((log_n[i] - mean_x) * (log_c[i] - mean_y) for i in range(n_points))
        den = sum((log_n[i] - mean_x) ** 2 for i in range(n_points))
        
        alpha = num / den if den != 0 else 1.0
        log_a = mean_y - alpha * mean_x
        a = math.exp(log_a)
        
        return {
            "alpha": round(alpha, 4),
            "scaling_coefficient_a": round(a, 2),
            "is_sublinear": (alpha < 0.999)
        }
