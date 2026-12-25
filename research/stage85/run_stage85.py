"""Runner for Stage 85 — Compiler Assembly & ILP Analysis."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage85.stage85_ilp_bound import run_stage85


def main() -> None:
    res = run_stage85()
    out = Path(__file__).parent
    (out / "stage85_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage85_operation_ledger.json").write_text(json.dumps({"stage": "Stage 85", "ilp_model": res["ilp_critical_path_model"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage85_report.md").write_text(f"# Stage 85: Compiler Assembly & ILP Analysis\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
