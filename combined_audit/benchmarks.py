"""Combined Audit: Benchmark Suite for Wall-Clock Runtime, Memory & Throughput."""

import time
import tracemalloc
from typing import Dict, Any, List
import hashlib
from .combined_pipeline import CombinedReductionPipeline
from stage14.oracle.oracle_vectors import GENESIS_HEADER_76, GENESIS_TARGET_INT, GENESIS_NONCE


def run_benchmarks(num_candidates: int = 10000) -> Dict[str, Any]:
    """Runs comprehensive benchmark measuring runtime, memory, throughput, and setup cost."""
    # 1. Setup / Construction Cost Benchmark
    t0 = time.perf_counter()
    pipeline = CombinedReductionPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)
    t_setup = time.perf_counter() - t0

    # 2. Reference Naive Loop Benchmark (hashlib baseline)
    t0 = time.perf_counter()
    for i in range(num_candidates):
        hdr = GENESIS_HEADER_76 + i.to_bytes(4, 'little')
        d = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()
        _ = int.from_bytes(d, 'little') <= GENESIS_TARGET_INT
    t_naive = time.perf_counter() - t0

    # 3. Combined Pipeline Benchmark & Memory Profiling
    tracemalloc.start()
    t0 = time.perf_counter()
    valid_nonces, survived, total = pipeline.scan_range(0, num_candidates)
    t_combined = time.perf_counter() - t0
    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Verify winning nonce included
    survived_win, is_valid_win, _ = pipeline.evaluate_candidate(GENESIS_NONCE)

    throughput_naive = num_candidates / max(1e-9, t_naive)
    throughput_combined = num_candidates / max(1e-9, t_combined)
    wall_clock_speedup = t_naive / max(1e-9, t_combined)

    return {
        "num_candidates": num_candidates,
        "precomputation_setup_seconds": t_setup,
        "naive_runtime_seconds": t_naive,
        "combined_runtime_seconds": t_combined,
        "naive_throughput_cands_per_sec": throughput_naive,
        "combined_throughput_cands_per_sec": throughput_combined,
        "measured_wall_clock_speedup": wall_clock_speedup,
        "peak_memory_bytes": peak_mem,
        "peak_memory_kb": peak_mem / 1024.0,
        "winning_nonce_correctly_identified": (survived_win and is_valid_win),
        "survived_count": survived,
        "rejected_count": total - survived,
        "rejection_rate": (total - survived) / max(1, total)
    }


if __name__ == "__main__":
    res = run_benchmarks(5000)
    import json
    print(json.dumps(res, indent=2))
