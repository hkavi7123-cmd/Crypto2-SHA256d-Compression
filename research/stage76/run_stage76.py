"""Runner for Stage 76 — Inter-Block State Reuse Analysis."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage76.stage76_inter_block_reuse import run_stage76


def main() -> None:
    res = run_stage76()
    out = Path(__file__).parent
    (out / "stage76_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage76_operation_ledger.json").write_text(json.dumps({"stage": "Stage 76", "additional_ops_eliminated": 0, "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage76_report.md").write_text(f"# Stage 76: Inter-Block State Reuse Analysis\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
