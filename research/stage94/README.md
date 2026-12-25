# Stage 94 — Instruction Pipeline Depth & Latency-Bound Roofline Model

This module constructs a micro-architectural Roofline Model proving latency bounds vs throughput bounds for SHA-256d.

## Files
- `stage94_pipeline_bound.py`: Primary Roofline model evaluation module.
- `run_stage94.py`: Stage runner generating JSON results and report.
- `stage94_results.json`: Full experiment dataset.
- `stage94_operation_ledger.json`: Exact operation ledger.
- `stage94_report.md`: Formal summary report.
