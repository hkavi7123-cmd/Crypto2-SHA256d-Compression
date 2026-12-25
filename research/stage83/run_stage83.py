"""Runner for Stage 83 — Branch Elimination."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage83.stage83_branch_elimination import run_stage83


def main() -> None:
    res = run_stage83()
    out = Path(__file__).parent
    (out / "stage83_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage83_operation_ledger.json").write_text(json.dumps({"stage": "Stage 83", "additional_ops_eliminated": 0, "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage83_report.md").write_text(f"# Stage 83: Branch Elimination\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
