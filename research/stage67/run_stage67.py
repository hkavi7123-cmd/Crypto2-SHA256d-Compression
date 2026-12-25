"""Runner for Stage 67 — Cross-Header Invariant Discovery."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage67.stage67_cross_header_invariants import run_stage67


def main() -> None:
    res = run_stage67()
    out = Path(__file__).parent
    (out / "stage67_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    ledger = {
        "stage": "Stage 67",
        "op_model": "strict_primitive_32bit (add32=xor=and=or=not=shr=rotr=1)",
        "canonical_ops": res["aggregate_summary"]["canonical_baseline_candidate_ops_primitive"],
        "stage57_61_64_ops": res["aggregate_summary"]["stage57_61_64_candidate_ops_primitive"],
        "additional_ops_eliminated": 0,
        "setup_ops_per_header": res["setup_ops_per_header_primitive"],
        "hypothesis_status": res["hypothesis_status"],
        "outcome": res["outcome"],
    }
    (out / "stage67_operation_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    md = f"""# Stage 67: Cross-Header Invariant Discovery

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **Headers Tested:** {res['aggregate_summary']['headers_tested']}
- **Candidates Verified:** {res['aggregate_summary']['total_candidate_evaluations']}
- **Exactness Verified:** `{res['aggregate_summary']['exactness_verified']}` (0 digest mismatches, 0 schedule mismatches)
- **Additional Ops Saved Beyond Stage 57/61/64:** `0`

## Findings
{res['interpretation']}

### Pairwise Midstate Hamming Ratio
- Pairs: {res['midstate_pairwise_hamming_ratio']['pairs']}
- Mean: {res['midstate_pairwise_hamming_ratio']['mean']}
- Range: [{res['midstate_pairwise_hamming_ratio']['min']}, {res['midstate_pairwise_hamming_ratio']['max']}]
"""
    (out / "stage67_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
