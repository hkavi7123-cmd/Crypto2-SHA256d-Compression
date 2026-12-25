"""Stage 19: Scaling Benchmark Suite & Power-Law Fitting.

Executes the scaling experiments across domain sizes N in [2^10 ... 2^20]:
- Compares C_baseline(N) vs C_shared_total(N)
- Computes reduction factor R_C(N)
- Fits power-law exponent alpha via log-log linear regression
- Measures marginal computational cost mu(N) = [C(N + delta_N) - C(N)] / delta_N
- Evaluates against killer test decision gates
"""

from __future__ import annotations
import math
from typing import Dict, List, Any, Sequence

from stage19_eseg.baselines import fit_power_law_alpha, compute_marginal_cost
from stage19_eseg.workloads import (
    execute_workload_a,
    execute_workload_b,
    execute_workload_c,
    execute_workload_d,
    execute_workload_e,
    execute_workload_f,
    execute_workload_g,
    execute_workload_h,
    execute_workload_i,
    execute_workload_j
)

BENCHMARK_BATCH_SIZES: Tuple[int, ...] = (
    2**10,  # 1,024
    2**12,  # 4,096
    2**14,  # 16,384
    2**16,  # 65,536
    2**18,  # 262,144
    2**20   # 1,048,576
)


def run_scaling_benchmark(workload_func, batch_sizes: Sequence[int] = BENCHMARK_BATCH_SIZES) -> Dict[str, Any]:
    """Runs a workload across multiple batch sizes and computes alpha and mu(N)."""
    points = []
    for n in batch_sizes:
        res = workload_func(n)
        points.append({
            "N": n,
            "c_baseline": res["c_baseline"],
            "c_shared_total": res["c_shared_total"],
            "ratio_rc": res["ratio_rc"]
        })

    # Compute marginal cost mu(N)
    for i in range(len(points)):
        if i == 0:
            points[i]["marginal_cost_mu"] = points[i]["c_shared_total"] / points[i]["N"]
        else:
            prev = points[i-1]
            curr = points[i]
            points[i]["marginal_cost_mu"] = compute_marginal_cost(prev["c_shared_total"], curr["c_shared_total"], curr["N"] - prev["N"])

    ns = [p["N"] for p in points]
    costs = [p["c_shared_total"] for p in points]
    alpha = fit_power_law_alpha(ns, costs)

    return {
        "alpha_fit": alpha,
        "is_sublinear": alpha < 0.9999,
        "asymptotic_marginal_cost": points[-1]["marginal_cost_mu"],
        "asymptotic_rc": points[-1]["ratio_rc"],
        "points": points
    }


def run_all_workload_benchmarks(batch_sizes: Sequence[int] = (2**10, 2**12, 2**14, 2**16)) -> Dict[str, Any]:
    """Executes benchmarks across all 10 workloads."""
    return {
        "workload_a": run_scaling_benchmark(execute_workload_a, batch_sizes),
        "workload_b": run_scaling_benchmark(execute_workload_b, batch_sizes),
        "workload_c": run_scaling_benchmark(execute_workload_c, batch_sizes),
        "workload_d": run_scaling_benchmark(execute_workload_d, batch_sizes),
        "workload_e": run_scaling_benchmark(execute_workload_e, batch_sizes),
        "workload_f": run_scaling_benchmark(execute_workload_f, batch_sizes),
        "workload_g": run_scaling_benchmark(execute_workload_g, batch_sizes),
        "workload_h": run_scaling_benchmark(execute_workload_h, batch_sizes),
        "workload_i": run_scaling_benchmark(execute_workload_i, batch_sizes),
        "workload_j": run_scaling_benchmark(execute_workload_j, batch_sizes),
    }
