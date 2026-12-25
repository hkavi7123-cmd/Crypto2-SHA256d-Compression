"""Runner for Stage 77 — Non-Linear Carry-Propagation Bound Analysis."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage77.stage77_carry_bound_proof import run_stage77


def main() -> None:
    res = run_stage77()
    out = Path(__file__).parent
    (out / "stage77_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage77_operation_ledger.json").write_text(json.dumps({"stage": "Stage 77", "additional_ops_eliminated": 0, "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage77_report.md").write_text(f"# Stage 77: Non-Linear Carry-Propagation Bound Analysis\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
