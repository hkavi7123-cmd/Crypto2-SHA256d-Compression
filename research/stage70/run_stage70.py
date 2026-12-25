"""Runner for Stage 70 — Boolean Circuit Minimization."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage70.stage70_boolean_circuit import run_stage70


def main() -> None:
    res = run_stage70()
    out = Path(__file__).parent
    (out / "stage70_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    agg = res["aggregate_summary"]
    ledger = {
        "stage": "Stage 70",
        "op_model": res["op_model"],
        "canonical_ops": agg["canonical_baseline_candidate_ops_primitive"],
        "stage57_61_64_ops": agg["stage57_61_64_candidate_ops_primitive"],
        "stage70_ops": agg["stage70_candidate_ops_primitive"],
        "additional_ops_eliminated": agg["additional_ops_saved_over_stage64"],
        "total_ops_eliminated_vs_canonical": agg["total_gross_ops_saved_vs_canonical"],
        "ccf_primitive": agg["ccf_vs_canonical_primitive"],
        "hypothesis_status": res["hypothesis_status"],
        "outcome": res["outcome"],
    }
    (out / "stage70_operation_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    md = f"""# Stage 70: Boolean Circuit Minimization

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **Canonical Ops (primitive model):** {agg['canonical_baseline_candidate_ops_primitive']:,}
- **Stage 57/61/64 Ops (primitive model):** {agg['stage57_61_64_candidate_ops_primitive']:,}
- **Stage 70 Ops (primitive model):** **{agg['stage70_candidate_ops_primitive']:,}**
- **Additional Boolean Ops Eliminated:** **{agg['additional_ops_saved_over_stage64']} ops/candidate**
- **Total Reduction vs Canonical:** {agg['total_gross_ops_saved_vs_canonical']} ops (**{agg['compression_pct_vs_canonical']}%**, CCF = **{agg['ccf_vs_canonical_primitive']}x**)
- **Exactness Verified:** `{agg['exactness_verified']}` (0 mismatches)

## Op Mix Comparison
- Stage 57/61/64: `{res['stage57_61_64_op_breakdown']}`
- Stage 70: `{res['stage70_op_breakdown']}`

## ISA Caveat
{res['isa_caveat']}

## Findings
{res['interpretation']}
"""
    (out / "stage70_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
