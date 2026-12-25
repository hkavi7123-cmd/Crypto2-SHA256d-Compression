"""Runner for Stage 92 — Memory Alignment Benchmark."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage92.stage92_memory_alignment import run_stage92


def main() -> None:
    res = run_stage92()
    out = Path(__file__).parent
    (out / "stage92_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage92_operation_ledger.json").write_text(json.dumps({"stage": "Stage 92", "alignment_checks": res["alignment_checks"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage92_report.md").write_text(f"# Stage 92: Memory Alignment & Layout Benchmark\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
