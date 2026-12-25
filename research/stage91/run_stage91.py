"""Runner for Stage 91 — Memory Footprint Profiling."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage91.stage91_cache_footprint import run_stage91


def main() -> None:
    res = run_stage91()
    out = Path(__file__).parent
    (out / "stage91_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage91_operation_ledger.json").write_text(json.dumps({"stage": "Stage 91", "batch_memory_profiles": res["batch_memory_profiles"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage91_report.md").write_text(f"# Stage 91: Memory Footprint & Working Set Profiling\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
