"""Common benchmark utilities for Stage 2 Three-Tier Benchmark Suite."""

from typing import Dict, Any, List, Tuple
import time
import os

from entropy.metrics import compute_compression_metrics, compute_marginal_cost


class BenchmarkResult:
    def __init__(
        self,
        tier_name: str,
        workload_name: str,
        N: int,
        w_independent: float,
        w_shared: float,
        w_residual: float,
        w_construction: float,
        w_lookup: float,
        w_verification: float,
        w_transfer: float = 0.0,
        exact: bool = True,
        wall_clock_seconds: float = 0.0,
        memory_bytes: int = 0,
        metadata: Dict[str, Any] = None
    ):
        self.tier_name = tier_name
        self.workload_name = workload_name
        self.N = N
        self.w_independent = w_independent
        self.w_shared = w_shared
        self.w_residual = w_residual
        self.w_construction = w_construction
        self.w_lookup = w_lookup
        self.w_verification = w_verification
        self.w_transfer = w_transfer
        self.exact = exact
        self.wall_clock_seconds = wall_clock_seconds
        self.memory_bytes = memory_bytes
        self.metadata = metadata or {}

        # Compute formal metrics using ENTROPY-IR engine
        self.metrics = compute_compression_metrics(
            w_independent=w_independent,
            w_shared=w_shared,
            w_residual=w_residual,
            w_construction=w_construction,
            w_lookup=w_lookup,
            w_verification=w_verification,
            w_transfer=w_transfer,
            exact=exact
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tier": self.tier_name,
            "workload": self.workload_name,
            "N": self.N,
            "independent_work": self.w_independent,
            "shared_work": self.w_shared,
            "residual_work": self.w_residual,
            "construction_cost": self.w_construction,
            "lookup_cost": self.w_lookup,
            "verification_cost": self.w_verification,
            "transfer_cost": self.w_transfer,
            "total_work": self.metrics["total_work"],
            "ccr": self.metrics["ccr"],
            "exact": "YES" if self.exact else "NO",
            "classification": self.metrics["classification"],
            "wall_clock_seconds": self.wall_clock_seconds,
            "memory_bytes": self.memory_bytes,
            "metadata": self.metadata
        }
