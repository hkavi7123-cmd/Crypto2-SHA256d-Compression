"""Runner for Stage 74 — Independent 3-Way Implementation Cross-Check."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage74.stage74_independent_crosscheck import run_stage74


def main() -> None:
    res = run_stage74()
    out = Path(__file__).parent
    (out / "stage74_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    ledger = {
        "stage": "Stage 74",
        "total_3way_candidates_verified": res["aggregate_summary"]["total_candidate_evaluations"],
        "standard_vector_mismatches": res["aggregate_summary"]["standard_vector_mismatches"],
        "three_way_mismatches": res["aggregate_summary"]["total_cleanroom_3way_mismatches"],
        "hypothesis_status": res["hypothesis_status"],
        "outcome": res["outcome"],
    }
    (out / "stage74_operation_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    md = f"""# Stage 74: Independent 3-Way Implementation Cross-Check

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **Bug Fixed:** {res['bug_fixed_from_prior_version']}
- **Candidates Verified:** {res['aggregate_summary']['total_candidate_evaluations']}
- **3-Way Mismatches:** `{res['aggregate_summary']['total_cleanroom_3way_mismatches']}`

## Findings
{res['interpretation']}
"""
    (out / "stage74_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
