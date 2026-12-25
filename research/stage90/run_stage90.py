"""Runner for Stage 90 — Parallel Scheduling."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage90.stage90_parallel_scheduling import run_stage90


def main() -> None:
    res = run_stage90()
    out = Path(__file__).parent
    (out / "stage90_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage90_operation_ledger.json").write_text(json.dumps({"stage": "Stage 90", "chunk_benchmarks": res["chunk_benchmarks"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage90_report.md").write_text(f"# Stage 90: Parallel Scheduling\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
