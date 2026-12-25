"""Runner for Stage 75 — Final Compression-Bound Audit (Reconciled)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage75.stage75_final_audit import run_stage75


def main() -> None:
    res = run_stage75()
    out = Path(__file__).parent
    (out / "stage75_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage75_operation_ledger.json").write_text(json.dumps(res["reconciliation"], indent=2), encoding="utf-8")
    r = res["reconciliation"]
    sp = r["strict_primitive_32bit_model_instrumented"]
    lr = r["reconciled_legacy_14_per_word_model"]
    md = f"""# Stage 75: Final Compression-Bound Audit (Stages 1–75, Reconciled)

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **Exactness Verified:** `{res['aggregate_summary']['exactness_verified']}`

## Operation-Count Reconciliation
| Model | Canonical | Stage 57/61/64 | Stage 70 (Min Boolean) | Saved | CCF |
|---|---:|---:|---:|---:|---:|
| Historical claimed (manual) | 4,688 | 4,264 (claimed) | — | 424 (claimed) | 1.0994x (claimed) |
| Reconciled legacy (14/word sched) | 4,688 | {lr['stage57_61_64_ops']:,} | — | {lr['saved']} ({lr['compression_pct']}%) | {lr['ccf']}x |
| **Strict primitive (OpCounter)** | **{sp['canonical_ops']:,}** | **{sp['stage57_61_64_ops']:,}** | **{sp['stage70_boolean_min_ops']:,}** | **{sp['stage70_saved_vs_canonical']} ({sp['stage70_pct_vs_canonical']}%)** | **{sp['stage70_ccf_vs_canonical']}x** |

## Findings
{res['interpretation']}
"""
    (out / "stage75_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
