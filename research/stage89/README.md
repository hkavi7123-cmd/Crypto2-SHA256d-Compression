# Stage 89 — Vector/Scalar Execution Crossover Analysis

This module evaluates batch size crossover thresholds between scalar pipelines and SIMD vector execution (AVX2/AVX-512 lane utilization).

## Files
- `stage89_vector_scalar_crossover.py`: Primary crossover evaluation module.
- `run_stage89.py`: Stage runner generating JSON results and report.
- `stage89_results.json`: Full experiment dataset.
- `stage89_operation_ledger.json`: Exact operation ledger.
- `stage89_report.md`: Formal summary report.
