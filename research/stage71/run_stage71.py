"""Runner for Stage 71 — Bit-Level Algebraic Decomposition."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage71.stage71_bit_algebra import run_stage71


def main() -> None:
    res = run_stage71()
    out = Path(__file__).parent
    (out / "stage71_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    ledger = {
        "stage": "Stage 71",
        "additional_ops_eliminated": 0,
        "hypothesis_status": res["hypothesis_status"],
        "outcome": res["outcome"],
    }
    (out / "stage71_operation_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    md = f"""# Stage 71: Bit-Level Algebraic Decomposition

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **ANF Degrees:** Ch={res['reduced_width_anf']['ch_anf_degree']}, Maj={res['reduced_width_anf']['maj_anf_degree']}, Add MSB={res['reduced_width_anf']['modular_add_msb_degrees']}
- **P1 Avalanche (% bits flipped):** `{res['full_32bit_avalanche_p1_pct']}`
- **P2 Avalanche (% bits flipped):** `{res['full_32bit_avalanche_p2_pct']}`
- **Additional Ops Saved:** `0`

## Findings
{res['interpretation']}
"""
    (out / "stage71_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
