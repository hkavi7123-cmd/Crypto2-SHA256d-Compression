"""Runner for Stage 89 — Vector/Scalar Crossover."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage89.stage89_vector_scalar_crossover import run_stage89


def main() -> None:
    res = run_stage89()
    out = Path(__file__).parent
    (out / "stage89_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage89_operation_ledger.json").write_text(json.dumps({"stage": "Stage 89", "crossover_batch_size": res["measured_crossover_batch_size"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage89_report.md").write_text(f"# Stage 89: Vector vs Scalar Crossover\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
