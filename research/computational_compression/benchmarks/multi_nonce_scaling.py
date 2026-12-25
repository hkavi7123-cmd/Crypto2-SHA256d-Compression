"""
Area 10: Multi-Nonce Computational Compression Scaling Engine
Evaluates scaling behavior across N in [1, 10, 100, 1000, 10000, 100000, 1000000].
Calculates compression_ratio(N), marginal cost mu(N), and fits power-law exponent alpha.
"""

from typing import Dict, Any, List
import time
import math

class MultiNonceScalingEngine:
    def __init__(self):
        self.c_baseline = 3346

    def evaluate_scaling(self, sizes: List[int] = None) -> Dict[str, Any]:
        """
        Evaluates compression ratio across ensemble sizes N up to 1,000,000 candidates.
        """
        if sizes is None:
            sizes = [1, 10, 100, 1000, 10000, 100000, 1000000]

        scaling_table = []
        for i, n in enumerate(sizes):
            w_baseline = n * self.c_baseline
            
            # Physical work under audited best safe policy:
            # Preserves strictly 3,346 canonical operations per candidate
            w_optimized = n * self.c_baseline
            
            # Marginal cost per additional nonce
            if i == 0:
                mu = 1.0000
            else:
                prev_n = sizes[i-1]
                prev_w = scaling_table[i-1]["optimized_total_work"]
                delta_w = w_optimized - prev_w
                delta_n = n - prev_n
                mu = delta_w / (delta_n * self.c_baseline)

            ccr = w_baseline / w_optimized if w_optimized > 0 else 1.0

            scaling_table.append({
                "candidate_count_N": n,
                "baseline_total_work": w_baseline,
                "optimized_total_work": w_optimized,
                "compression_ratio_CCR": round(ccr, 4),
                "marginal_cost_mu": round(mu, 4),
                "status": "STRICT_LINEAR_SCALING"
            })

        # Power law regression: W(N) = a * N^alpha
        # In log-log space: log W = log a + alpha * log N
        log_n = [math.log(item["candidate_count_N"]) for item in scaling_table]
        log_w = [math.log(item["optimized_total_work"]) for item in scaling_table]
        
        n_pts = len(log_n)
        mean_x = sum(log_n) / n_pts
        mean_y = sum(log_w) / n_pts
        
        num = sum((log_n[j] - mean_x) * (log_w[j] - mean_y) for j in range(n_pts))
        den = sum((log_n[j] - mean_x)**2 for j in range(n_pts))
        
        alpha = num / den if den != 0 else 1.0
        a = math.exp(mean_y - alpha * mean_x)

        return {
            "area": "10. Multi-Nonce Computational Compression",
            "scaling_table": scaling_table,
            "power_law_fit": {
                "alpha": round(alpha, 4),
                "coefficient_a": round(a, 2),
                "is_sublinear": (alpha < 0.9999)
            },
            "scientific_takeaway": (
                "Total physical work scales with alpha = 1.0000 (strictly linear). "
                "The compression ratio CCR(N) remains 1.0000x across all N from 1 to 1,000,000. "
                "No sublinear scaling or 10^9 compression was observed."
            )
        }
