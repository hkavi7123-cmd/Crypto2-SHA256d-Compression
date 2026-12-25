"""Runner for Stage 82 — Loop Unrolling & Instruction Scheduling."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage82.stage82_loop_unrolling import run_stage82


def main() -> None:
    res = run_stage82()
    out = Path(__file__).parent
    (out / "stage82_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage82_operation_ledger.json").write_text(json.dumps({"stage": "Stage 82", "additional_ops_eliminated": 0, "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage82_report.md").write_text(f"# Stage 82: Loop Unrolling & Instruction Scheduling\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
