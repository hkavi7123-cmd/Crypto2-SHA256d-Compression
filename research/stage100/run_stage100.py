"""Runner for Stage 100 — Final 100-Stage Research Synthesis & Honest Audit."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage100.stage100_final_audit import run_stage100


def main() -> None:
    res = run_stage100()
    out = Path(__file__).parent
    (out / "stage100_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage100_operation_ledger.json").write_text(
        json.dumps(
            {
                "stage": "Stage 100",
                "primitive_model": res["verified_operation_counts_primitive_model"],
                "legacy_reconciliation": res["legacy_model_reconciliation"],
                "outcome_counts": res["stages_67_to_99_outcome_counts"],
                "outcome": res["outcome"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    pm = res["verified_operation_counts_primitive_model"]
    lm = res["legacy_model_reconciliation"]
    rows = "\n".join(
        f"| {r['stage']} | {r.get('title','')} | `{r['outcome']}` | `{r['hypothesis_status']}` |"
        for r in res["stages_67_to_99_summary"]
    )
    md = f"""# Stage 100: Final 100-Stage Research Synthesis & Honest Platform Audit

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **Exponential Scaling Demonstrated:** `{res['exponential_scaling_demonstrated']}`
- **Physical Energy Measured on Host:** `{res['physical_energy_measured_on_host']}`

## Verified Operation Counts
| Model | Canonical | Stage 57/61/64 | Stage 70 (Boolean-Min) | Saved | CCF |
|---|---:|---:|---:|---:|---:|
| Historical claimed (manual) | 4,688 | {lm['historical_claimed_ops']:,} (claimed) | — | {lm['historical_claimed_saved']} (claimed) | 1.0994x (claimed) |
| Reconciled legacy (14/word sched) | 4,688 | {lm['reconciled_legacy_14_per_word_ops']:,} | — | {lm['reconciled_legacy_saved']} ({lm['reconciled_legacy_pct']}%) | {lm['reconciled_legacy_ccf']}x |
| **Strict primitive (OpCounter)** | **{pm['canonical_fips_180_4_ops']:,}** | **{pm['stage57_61_64_factorized_ops']:,}** | **{pm['stage70_boolean_min_ops']:,}** | **{pm['stage70_saved_vs_canonical']} ({pm['stage70_pct_vs_canonical']}%)** | **{pm['stage70_ccf_vs_canonical']}x** |

Modular additions (`add32`): {pm['add32_canonical']:,} → **{pm['add32_optimized']:,}** (**{pm['add32_eliminated']} eliminated**, 9.00%).

## Stages 67–99 Summary
| Stage | Title | Outcome | Status |
|---|---|---|---|
{rows}

## Findings
{res['interpretation']}
"""
    (out / "stage100_report.md").write_text(md, encoding="utf-8")

    final_dir = out.parent / "final"
    final_dir.mkdir(parents=True, exist_ok=True)
    (final_dir / "stage100_final_report.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (final_dir / "STAGE_100_FINAL_REPORT.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
