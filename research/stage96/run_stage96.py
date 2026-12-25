"""Runner for Stage 96 — DVFS Assessment."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage96.stage96_frequency_scaling import run_stage96


def main() -> None:
    res = run_stage96()
    out = Path(__file__).parent
    (out / "stage96_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage96_operation_ledger.json").write_text(json.dumps({"stage": "Stage 96", "dvfs_controlled": False, "timing_variance": res["timing_variance_1024_candidates"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage96_report.md").write_text(f"# Stage 96: DVFS Assessment\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
