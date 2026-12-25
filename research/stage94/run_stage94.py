"""Runner for Stage 94 — Critical-Path & Roofline Model."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage94.stage94_pipeline_bound import run_stage94


def main() -> None:
    res = run_stage94()
    out = Path(__file__).parent
    (out / "stage94_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage94_operation_ledger.json").write_text(json.dumps({"stage": "Stage 94", "roofline_metrics": res["roofline_metrics"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage94_report.md").write_text(f"# Stage 94: Critical-Path & Roofline Model\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
