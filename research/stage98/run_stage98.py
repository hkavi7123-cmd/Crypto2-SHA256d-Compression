"""Runner for Stage 98 — Cleanroom 3-Way Cross-Verification."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage98.stage98_cleanroom_3way import run_stage98


def main() -> None:
    res = run_stage98()
    out = Path(__file__).parent
    (out / "stage98_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage98_operation_ledger.json").write_text(json.dumps({"stage": "Stage 98", "total_verified": res["aggregate_summary"]["total_candidate_evaluations"], "mismatches": res["aggregate_summary"]["total_cleanroom_mismatches"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage98_report.md").write_text(f"# Stage 98: Cleanroom 3-Way Cross-Verification\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n- **Bug Fixed:** {res['bug_fixed_from_prior_version']}\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
