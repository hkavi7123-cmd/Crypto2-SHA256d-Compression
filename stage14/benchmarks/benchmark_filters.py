"""Stage 14 Benchmarks: Filter Efficiency and Exactness Benchmark."""

from typing import Dict, Any
from ..track04_threshold_filters.filter_composer import CascadedTargetPipeline
from ..oracle.oracle import GENESIS_HEADER_76
from ..oracle.oracle_vectors import GENESIS_TARGET_INT, GENESIS_NONCE


def benchmark_filters(count: int = 1000) -> Dict[str, Any]:
    pipeline = CascadedTargetPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)
    candidates = list(range(count)) + [GENESIS_NONCE]

    res = pipeline.evaluate_domain(candidates)
    return {
        "benchmark": "benchmark_filters",
        "pipeline_results": res
    }


if __name__ == "__main__":
    res = benchmark_filters(500)
    print(res)
