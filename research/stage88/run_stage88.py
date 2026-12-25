"""Runner for Stage 88 — Multicore Parallel Work Distribution."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage88.stage88_multicore_affinity import run_stage88


def main() -> None:
    res = run_stage88()
    out = Path(__file__).parent
    (out / "stage88_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage88_operation_ledger.json").write_text(json.dumps({"stage": "Stage 88", "scaling_results": res["scaling_results"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage88_report.md").write_text(f"# Stage 88: Multicore Parallel Work Distribution\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
