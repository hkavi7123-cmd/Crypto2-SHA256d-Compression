"""Runner for Stage 81 — Byte-Order & Register Allocation."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage81.stage81_register_allocation import run_stage81


def main() -> None:
    res = run_stage81()
    out = Path(__file__).parent
    (out / "stage81_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage81_operation_ledger.json").write_text(json.dumps({"stage": "Stage 81", "additional_ops_eliminated": 0, "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage81_report.md").write_text(f"# Stage 81: Byte-Order & Register Allocation\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
