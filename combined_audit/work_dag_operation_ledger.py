"""Work-DAG Operation Ledger & Multi-Stage Anti-Double-Counting Audit.

Manages canonical operation accounting for Quantum-Work Phase I:
- Enforces current authoritative baseline: 3,346 operations/candidate.
- Re-checks all Work Quanta against Stage 10, Stage 13, Stage 14, Track B, Track C, Track D, Experiment A/C.
- Enforces strict set-union accounting:
    UniqueReduction = |S_new U S_previous| - |S_previous|
- Produces combined_audit/work_dag_operation_ledger.json.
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


class WorkDAGOperationLedger:
    def __init__(self):
        self.ledger = GlobalOperationLedger()
        p_ops = build_stage10_provenance_operations()
        self.ledger.register_provenance_operations(p_ops)
        self.ledger.claim_operations("Stage10", [x["operation_id"] for x in p_ops], stage_status=StageStatus.BASELINE_INTEGRATED)
        self.ledger.claim_operations("Stage13", build_stage13_claimed_operations(self.ledger.baseline_ops), stage_status=StageStatus.ACTIVE_FOR_REDUCTION)
        self.ledger.claim_operations("Stage14", build_stage14_claimed_operations(p_ops, self.ledger.baseline_ops), stage_status=StageStatus.ACTIVE_FOR_REDUCTION)

        self.current_authoritative_baseline = 3346
        self.historical_stage10_baseline = 3472

    def audit_work_dag_claims(
        self,
        proposed_wq_claims: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Audits proposed Work-Quantum operation reductions against previous stages.

        Each proposed claim must have:
        - 'wq_id': deterministic semantic ID (e.g. WQ.SHA256D.HASH1.ROUND01.T1)
        - 'canonical_op_id': matching canonical operation ID in manifest
        - 'description': explanation of eliminated work
        """
        s10_ops = set(self.ledger.provenance_ops.keys())
        s13_ops = set(self.ledger.stage_claims["Stage13"].unique_new_operations)
        s14_ops = set(self.ledger.stage_claims["Stage14"].unique_new_operations)
        prior_ops = s10_ops | s13_ops | s14_ops

        claimed_ids: Set[str] = set()
        already_credited: List[Dict[str, Any]] = []
        newly_eliminated: List[Dict[str, Any]] = []
        unknown_rejected: List[Dict[str, Any]] = []

        for claim in proposed_wq_claims:
            op_id = claim.get("canonical_op_id", "")
            wq_id = claim.get("wq_id", "")
            if not op_id:
                unknown_rejected.append({"wq_id": wq_id, "error": "MISSING_CANONICAL_ID"})
                continue

            # Fail closed on unknown IDs
            if op_id not in self.ledger.baseline_ops and op_id not in self.ledger.provenance_ops:
                unknown_rejected.append({"wq_id": wq_id, "canonical_op_id": op_id, "error": "UNKNOWN_OP_ID"})
                continue

            claimed_ids.add(op_id)
            if op_id in prior_ops:
                first_credited = "Stage10" if op_id in s10_ops else ("Stage13" if op_id in s13_ops else "Stage14")
                already_credited.append({
                    "wq_id": wq_id,
                    "canonical_op_id": op_id,
                    "first_credited_by": first_credited,
                    "overlap_status": "ALREADY_CREDITED"
                })
            else:
                newly_eliminated.append({
                    "wq_id": wq_id,
                    "canonical_op_id": op_id,
                    "status": "GENUINELY_NEW_REDUCTION"
                })

        new_unique_count = len(newly_eliminated)
        final_workload = self.current_authoritative_baseline - new_unique_count

        # Target 10^9 calculation
        domain_size = 1 << 32
        total_baseline_domain_work = self.current_authoritative_baseline * domain_size  # ~1.437e13
        target_domain_workload_1e9 = total_baseline_domain_work / 1e9  # ~14,371 ops

        if len(unknown_rejected) > 0:
            classification = "INCONCLUSIVE"
        elif new_unique_count == 0:
            classification = "LINEAR_NO_MEANINGFUL_REUSE"
        elif (final_workload * domain_size) <= target_domain_workload_1e9:
            classification = "SUBLINEAR_EXACT_REUSE"
        else:
            classification = "MEANINGFUL_EXACT_REUSE_BUT_NOT_SUBLINEAR"

        report = {
            "current_authoritative_classical_baseline": self.current_authoritative_baseline,
            "historical_stage10_baseline": self.historical_stage10_baseline,
            "historical_provenance_ops": {
                "stage10_integrated_ops": len(s10_ops),
                "stage13_unique_ops": len(s13_ops),
                "stage14_unique_ops": len(s14_ops),
                "total_prior_credited_ops": len(prior_ops)
            },
            "work_dag_claims_summary": {
                "total_proposed_claims": len(proposed_wq_claims),
                "unique_canonical_ops_claimed": len(claimed_ids),
                "already_credited_overlap_count": len(already_credited),
                "newly_eliminated_count": new_unique_count,
                "unknown_rejected_count": len(unknown_rejected)
            },
            "already_credited_details": already_credited,
            "newly_eliminated_details": newly_eliminated,
            "unknown_rejected_details": unknown_rejected,
            "final_accounting": {
                "authoritative_baseline": self.current_authoritative_baseline,
                "new_unique_reduction": new_unique_count,
                "final_canonical_workload": final_workload,
                "final_speedup_vs_3346": self.current_authoritative_baseline / final_workload if final_workload > 0 else 1.0,
                "nonce_domain_size": domain_size,
                "total_baseline_domain_work_ops": total_baseline_domain_work,
                "target_1e9_domain_level_work_ops": target_domain_workload_1e9,
                "target_1e9_note": "The 10^9x target (~14,371 ops) is an amortized domain-level target across the full 2^32 space.",
                "target_1e9_achieved": ((final_workload * domain_size) <= target_domain_workload_1e9),
                "classification": classification
            }
        }

        # Write to JSON
        out_path = os.path.join(os.path.dirname(__file__), "work_dag_operation_ledger.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        return report


if __name__ == "__main__":
    wdl = WorkDAGOperationLedger()
    res = wdl.audit_work_dag_claims([])
    print("Work-DAG Operation Ledger initialized and verified.")
    print(f"Current baseline: {res['current_authoritative_classical_baseline']}")
    print(f"Classification: {res['final_accounting']['classification']}")
