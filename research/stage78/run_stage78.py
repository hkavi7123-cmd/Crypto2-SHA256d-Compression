"""Runner for Stage 78 — High-Order Differential Bit-Invariance."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage78.stage78_bit_invariance import run_stage78


def main() -> None:
    res = run_stage78()
    out = Path(__file__).parent
    (out / "stage78_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage78_operation_ledger.json").write_text(json.dumps({"stage": "Stage 78", "additional_ops_eliminated": 0, "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage78_report.md").write_text(f"# Stage 78: High-Order Differential Bit-Invariance\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
