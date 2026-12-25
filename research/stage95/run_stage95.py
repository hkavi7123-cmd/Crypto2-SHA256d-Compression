"""Runner for Stage 95 — Energy Efficiency Assessment."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage95.stage95_joules_per_hash import run_stage95


def main() -> None:
    res = run_stage95()
    out = Path(__file__).parent
    (out / "stage95_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage95_operation_ledger.json").write_text(json.dumps({"stage": "Stage 95", "physical_energy_measured": False, "analytical_op_ratio": res["analytical_op_ratio_not_energy"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage95_report.md").write_text(f"# Stage 95: Energy Efficiency Assessment\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n- **Physical Energy Measured:** `False`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
