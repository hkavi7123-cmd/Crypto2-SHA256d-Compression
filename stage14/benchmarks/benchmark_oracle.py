"""Stage 14 Benchmarks: Oracle Validation Benchmark."""

import time
from typing import Dict, Any
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import GENESIS_TARGET_INT, GENESIS_NONCE


def benchmark_oracle(count: int = 1000) -> Dict[str, Any]:
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    nonces = list(range(count))

    t0 = time.perf_counter()
    for n in nonces:
        oracle.evaluate_pow_reference(n, GENESIS_TARGET_INT)
    t1 = time.perf_counter()

    # Also test winning nonce
    winning_valid = oracle.evaluate_pow_reference(GENESIS_NONCE, GENESIS_TARGET_INT)

    elapsed = t1 - t0
    rate = count / max(1e-6, elapsed)

    return {
        "benchmark": "benchmark_oracle",
        "candidates_evaluated": count,
        "elapsed_seconds": elapsed,
        "evaluations_per_second": rate,
        "winning_nonce_valid": winning_valid
    }


if __name__ == "__main__":
    res = benchmark_oracle(500)
    print(res)
