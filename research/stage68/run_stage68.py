"""Runner for Stage 68 — Message-Schedule Dependency Graph Compression."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage68.stage68_dependency_graph import run_stage68


def main() -> None:
    res = run_stage68()
    out = Path(__file__).parent
    (out / "stage68_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    ledger = {
        "stage": "Stage 68",
        "p1_nonce_words": res["pass1_chunk2_dag"]["nonce_tainted_expanded"],
        "p1_header_words": res["pass1_chunk2_dag"]["header_invariant_expanded"],
        "p2_nonce_words": res["pass2_chunk1_dag"]["nonce_tainted_expanded"],
        "additional_cse_ops_eliminated": res["aggregate_summary"]["duplicate_sigma_cse_ops_saved"],
        "hypothesis_status": res["hypothesis_status"],
        "outcome": res["outcome"],
    }
    (out / "stage68_operation_ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    md = f"""# Stage 68: Message-Schedule Dependency Graph Compression

- **Outcome:** `{res['outcome']}`
- **Hypothesis Status:** `{res['hypothesis_status']}`
- **P1 Chunk 2 Taint:** {res['pass1_chunk2_dag']['nonce_tainted_expanded']} NONCE / {res['pass1_chunk2_dag']['header_invariant_expanded']} HEADER / {res['pass1_chunk2_dag']['constant_expanded']} CONST
- **P2 Chunk 1 Taint:** {res['pass2_chunk1_dag']['nonce_tainted_expanded']} NONCE / {res['pass2_chunk1_dag']['constant_expanded']} CONST
- **Duplicate sigma0/sigma1 CSE Ops Saved:** `{res['aggregate_summary']['duplicate_sigma_cse_ops_saved']}`
- **Exactness Verified:** `{res['aggregate_summary']['exactness_verified']}`

## Findings
{res['interpretation']}
"""
    (out / "stage68_report.md").write_text(md, encoding="utf-8")
    print(res["interpretation"])


if __name__ == "__main__":
    main()
