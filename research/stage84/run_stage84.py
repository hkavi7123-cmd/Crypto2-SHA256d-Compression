"""Runner for Stage 84 — Bitwise Rotation & Bytecode Packing."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage84.stage84_bitwise_packing import run_stage84


def main() -> None:
    res = run_stage84()
    out = Path(__file__).parent
    (out / "stage84_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage84_operation_ledger.json").write_text(json.dumps({"stage": "Stage 84", "cpython_bytecode_counts": res["cpython_bytecode_counts"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage84_report.md").write_text(f"# Stage 84: Bitwise Rotation & Bytecode Packing\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
