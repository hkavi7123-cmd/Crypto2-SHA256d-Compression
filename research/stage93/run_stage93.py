"""Runner for Stage 93 — Operation Mix & Port Contention."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage93.stage93_port_contention import run_stage93


def main() -> None:
    res = run_stage93()
    out = Path(__file__).parent
    (out / "stage93_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage93_operation_ledger.json").write_text(json.dumps({"stage": "Stage 93", "dynamic_op_mix": res["dynamic_op_mix"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage93_report.md").write_text(f"# Stage 93: Execution Port & Operation-Mix Analysis\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
