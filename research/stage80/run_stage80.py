"""Runner for Stage 80 — Empirical Compression Floor Analysis."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage80.stage80_compression_floor_proof import run_stage80


def main() -> None:
    res = run_stage80()
    out = Path(__file__).parent
    (out / "stage80_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (out / "stage80_operation_ledger.json").write_text(json.dumps(res["empirical_progression_primitive_model"], indent=2), encoding="utf-8")
    (out / "stage80_report.md").write_text(f"# Stage 80: Empirical Exact Arithmetic Compression Floor Analysis\n\n- **Outcome:** `{res['outcome']}`\n- **Hypothesis Status:** `{res['hypothesis_status']}`\n- **Universal Theorem Claimed:** `False`\n\n{res['interpretation']}\n", encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
