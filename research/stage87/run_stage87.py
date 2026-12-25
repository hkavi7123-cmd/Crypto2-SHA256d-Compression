"""Runner for Stage 87 — Multi-Candidate Batch Nonce Vectorization."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage87.stage87_batch_vectorization import run_stage87


def main() -> None:
    res = run_stage87()
    out = Path(__file__).parent
    (out / "stage87_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage87_operation_ledger.json").write_text(json.dumps({"stage": "Stage 87", "batch_results": res["batch_results"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage87_report.md").write_text(f"# Stage 87: Batch Nonce Vectorization\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
