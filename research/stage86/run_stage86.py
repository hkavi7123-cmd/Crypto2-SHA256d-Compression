"""Runner for Stage 86 — Multi-Lane Vectorized SHA-256d."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage86.stage86_bitsliced_simd import run_stage86


def main() -> None:
    res = run_stage86()
    out = Path(__file__).parent
    (out / "stage86_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage86_operation_ledger.json").write_text(json.dumps({"stage": "Stage 86", "lane_benchmarks": res["lane_benchmarks"], "additional_ops_eliminated": 0, "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage86_report.md").write_text(f"# Stage 86: Multi-Lane Vectorized SHA-256d\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
