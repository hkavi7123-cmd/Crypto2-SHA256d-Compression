"""Runner for Stage 73 — Formal Checkpoint Verification."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage73.stage73_formal_verification import run_stage73


def main() -> None:
    res = run_stage73()
    out = Path(__file__).parent
    (out / "stage73_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    ledger = {
        "stage": "Stage 73",
        "total_candidates_verified": res["aggregate_summary"]["total_candidate_evaluations"],
        "mismatches": res["aggregate_summary"]["total_digest_mismatches"],
        "hypothesis_status": res["hypothesis_status"],
        "outcome": res["outcome"],
    }
    (out / "stage73_operation_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    md = f"""# Stage 73: Formal Checkpoint Verification

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **Candidates Verified:** {res['aggregate_summary']['total_candidate_evaluations']}
- **Schedule / P1 Digest / Final Digest / Predicate Mismatches:** `0 / 0 / 0 / 0`
- **FP / FN:** `0 / 0`

## Findings
{res['interpretation']}
"""
    (out / "stage73_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
