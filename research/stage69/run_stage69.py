"""Runner for Stage 69 — Carry-Chain Algebra."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage69.stage69_carry_algebra import run_stage69


def main() -> None:
    res = run_stage69()
    out = Path(__file__).parent
    (out / "stage69_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    ledger = {
        "stage": "Stage 69",
        "additional_ops_eliminated": 0,
        "false_grouping_classes": res["total_false_grouping_classes"],
        "hypothesis_status": res["hypothesis_status"],
        "outcome": res["outcome"],
    }
    (out / "stage69_operation_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    md = f"""# Stage 69: Carry-Chain Algebra

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **Candidates Evaluated:** {res['aggregate_summary']['total_candidate_evaluations']}
- **False Grouping Classes:** {res['total_false_grouping_classes']} / {res['total_coarse_classes']}
- **Exact R3 Carry -> Divergent R5 States:** {res['exact_r3_carry_divergent_r5_states']}
- **Additional Ops Saved:** `0`

## Findings
{res['interpretation']}
"""
    (out / "stage69_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
