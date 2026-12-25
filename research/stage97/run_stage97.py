"""Runner for Stage 97 — Thermal Stability Assessment."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage97.stage97_thermal_stability import run_stage97


def main() -> None:
    res = run_stage97()
    out = Path(__file__).parent
    (out / "stage97_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage97_operation_ledger.json").write_text(json.dumps({"stage": "Stage 97", "temperature_measured": False, "window_results": res["window_results"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage97_report.md").write_text(f"# Stage 97: Thermal Stability Assessment\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
