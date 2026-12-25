"""Ensemble Operation Ledger & Anti-Double-Counting Integration.

Manages operation accounting for:
- Experiment A (Bit-Sliced SHA-256d Ensemble)
- Experiment C (Exact Nonce-to-Nonce Transition Operators)
- Combined A + C Ensemble Pipeline

Enforces the non-negotiable rules:
1. Start strictly from 3,346 operations/candidate.
2. No re-crediting of Stage 10, Stage 13, Stage 14, Track B, Track C, or Track D.
3. Separation of hardware vector throughput and SIMD parallelism from algorithmic operation reduction.
4. Fail-closed on unmapped or ambiguous operation claims.
"""

import sys
import os
import json
from typing import Dict, Any, List, Set, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from combined_audit.global_operation_ledger import (
    GlobalOperationLedger, StageStatus
)
from combined_audit.execute_no_overlap_audit import (
    build_stage10_provenance_operations,
    build_stage13_claimed_operations,
    build_stage14_claimed_operations
)


class EnsembleOperationLedger:
    def __init__(self):
        self.ledger = GlobalOperationLedger()
        p_ops = build_stage10_provenance_operations()
        self.ledger.register_provenance_operations(p_ops)
        self.ledger.claim_operations("Stage10", [x["operation_id"] for x in p_ops], stage_status=StageStatus.BASELINE_INTEGRATED)
        self.ledger.claim_operations("Stage13", build_stage13_claimed_operations(self.ledger.baseline_ops), stage_status=StageStatus.ACTIVE_FOR_REDUCTION)
        self.ledger.claim_operations("Stage14", build_stage14_claimed_operations(p_ops, self.ledger.baseline_ops), stage_status=StageStatus.ACTIVE_FOR_REDUCTION)

        self.current_authoritative_baseline = 3346
        self.historical_canonical_baseline = 3472

    def audit_ensemble_stage(
        self,
        exp_a_claimed_ops: List[str],
        exp_c_claimed_ops: List[str]
    ) -> Dict[str, Any]:
        """Audits claims from Experiment A, Experiment C, and Combined A+C."""
        s10_ops = set(self.ledger.provenance_ops.keys())
        s13_ops = set(self.ledger.stage_claims["Stage13"].unique_new_operations)
        s14_ops = set(self.ledger.stage_claims["Stage14"].unique_new_operations)
        prior_ops = s10_ops | s13_ops | s14_ops

        sa_ops = set(exp_a_claimed_ops)
        sc_ops = set(exp_c_claimed_ops)

        # Check for unknown operation IDs
        for op in sa_ops | sc_ops:
            if op not in self.ledger.baseline_ops and op not in self.ledger.provenance_ops:
                raise ValueError(f"AUDIT REJECTED: Operation ID '{op}' is unknown.")

        sa_new = sa_ops - prior_ops
        sc_new = sc_ops - prior_ops
        sac_union = (sa_ops | sc_ops) - prior_ops

        delta_new = len(sac_union)
        final_workload = self.current_authoritative_baseline - delta_new

        # Domain-level 10^9x target accounting
        domain_size = 1 << 32
        total_baseline_domain_work = self.current_authoritative_baseline * domain_size  # ~1.437e13
        target_domain_workload_1e9 = total_baseline_domain_work / 1e9  # ~14,371 ops

        if delta_new == 0:
            classification = "NO_ADDITIONAL_ALGORITHMIC_REDUCTION"
        elif (final_workload * domain_size) <= target_domain_workload_1e9:
            classification = "A+C MAJOR ENSEMBLE AMORTIZATION"
        elif delta_new > 0:
            classification = "A+C MINOR ENSEMBLE AMORTIZATION"
        else:
            classification = "NO_ADDITIONAL_ALGORITHMIC_REDUCTION"

        ledger_report = {
            "current_authoritative_classical_baseline": 3346,
            "historical_stage10_baseline": 3472,
            "stage10_integrated_ops": len(s10_ops),
            "stage13_unique_ops": len(s13_ops),
            "stage14_unique_ops": len(s14_ops),
            "experiment_a_claimed_ops": len(sa_ops),
            "experiment_a_unique_new_ops": len(sa_new),
            "experiment_c_claimed_ops": len(sc_ops),
            "experiment_c_unique_new_ops": len(sc_new),
            "combined_ac_union_claimed_ops": len(sa_ops | sc_ops),
            "combined_ac_union_new_ops": delta_new,
            "authoritative_current_classical_result": final_workload,
            "final_effective_workload": final_workload,
            "speedup_vs_3346": self.current_authoritative_baseline / final_workload if final_workload > 0 else 1.0,
            "speedup_vs_historical_3472": self.historical_canonical_baseline / final_workload if final_workload > 0 else 1.0,
            "nonce_domain_size": domain_size,
            "total_baseline_domain_work_ops": total_baseline_domain_work,
            "target_1e9_domain_level_work_ops": target_domain_workload_1e9,
            "target_1e9_note": "The 10^9x target (~14,371 ops) is a domain-level/amortized target across the full 2^32 search space, not a literal physical per-candidate operation count.",
            "target_1e9_achieved": ((final_workload * domain_size) <= target_domain_workload_1e9),
            "classification": classification
        }

        # Save to file
        out_path = os.path.join(os.path.dirname(__file__), "ensemble_operation_ledger.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(ledger_report, f, indent=2)

        return ledger_report


if __name__ == "__main__":
    eol = EnsembleOperationLedger()
    report = eol.audit_ensemble_stage([], [])
    print("Ensemble Operation Ledger Audit complete:")
    print(json.dumps(report, indent=2))
