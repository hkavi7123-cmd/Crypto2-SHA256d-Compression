"""Runner for Stage 99 — Statistical Validation."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage99.stage99_statistical_validation import run_stage99


def main() -> None:
    res = run_stage99()
    out = Path(__file__).parent
    (out / "stage99_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage99_operation_ledger.json").write_text(json.dumps({"stage": "Stage 99", "sample_size_n": res["sample_size_n"], "errors": res["observed_errors"], "cp_95_upper": res["clopper_pearson_upper_error_bound_95"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage99_report.md").write_text(f"# Stage 99: Statistical Validation & Confidence Bounds\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
