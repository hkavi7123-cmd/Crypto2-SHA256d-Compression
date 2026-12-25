"""Runner for Stage 79 — Modular Arithmetic Subgraph Isomorphism Search."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage79.stage79_subgraph_isomorphism import run_stage79


def main() -> None:
    res = run_stage79()
    out = Path(__file__).parent
    (out / "stage79_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage79_operation_ledger.json").write_text(json.dumps({"stage": "Stage 79", "isomorphic_cse_hits": res["aggregate_summary"]["total_isomorphic_cse_hits"], "hypothesis_status": res["hypothesis_status"], "outcome": res["outcome"]}, indent=2), encoding="utf-8")
    (out / "stage79_report.md").write_text(f"# Stage 79: Modular Arithmetic Subgraph Isomorphism Search\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
