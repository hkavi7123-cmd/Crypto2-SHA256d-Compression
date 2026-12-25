"""Stage 14 Benchmarks: Master Benchmark Suite."""

from typing import Dict, Any
from .benchmark_oracle import benchmark_oracle
from .benchmark_filters import benchmark_filters
from .benchmark_scaling import benchmark_scaling


def run_all_benchmarks(count: int = 500) -> Dict[str, Any]:
    print("[+] Running Oracle benchmark...")
    res_oracle = benchmark_oracle(count)

    print("[+] Running Filter benchmark...")
    res_filter = benchmark_filters(count)

    print("[+] Running Scaling benchmark...")
    res_scaling = benchmark_scaling()

    return {
        "oracle_benchmark": res_oracle,
        "filter_benchmark": res_filter,
        "scaling_benchmark": res_scaling
    }


if __name__ == "__main__":
    res = run_all_benchmarks(200)
    print("All benchmarks finished.")
