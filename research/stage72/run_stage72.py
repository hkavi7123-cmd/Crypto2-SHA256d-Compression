"""Runner for Stage 72 — Multi-Header Transformation Reuse."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage72.stage72_multi_header_reuse import run_stage72


def main() -> None:
    res = run_stage72()
    out = Path(__file__).parent
    (out / "stage72_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    ledger = {
        "stage": "Stage 72",
        "additional_ops_eliminated": 0,
        "cross_header_reuse_mismatches_rejected": res["total_cross_header_reuse_mismatches"],
        "own_header_mismatches": res["aggregate_summary"]["total_own_header_mismatches"],
        "hypothesis_status": res["hypothesis_status"],
        "outcome": res["outcome"],
    }
    (out / "stage72_operation_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    md = f"""# Stage 72: Multi-Header Transformation Reuse

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **Cross-Header Reuse Mismatches (Rejected):** {res['total_cross_header_reuse_mismatches']}
- **Partial k_r3 Reuse Mismatches (Rejected):** {res['partial_k_r3_reuse_mismatches']}
- **Own-Header Setup Mismatches:** {res['aggregate_summary']['total_own_header_mismatches']}
- **Additional Ops Saved:** `0`

## Findings
{res['interpretation']}
"""
    (out / "stage72_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
