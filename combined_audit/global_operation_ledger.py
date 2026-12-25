"""Global Operation De-Duplication & Ledger System.

Mandatory anti-double-counting accounting engine for Stages 10, 13, 14 and all future stages.
Enforces:
1. Every baseline operation has exactly one canonical identity in the 3,472 baseline.
2. No operation may ever be counted as saved more than once.
3. Strict set-based accounting: S_unique = Union(S_i), C_final = 3472 - |S_unique|.
4. Fail-closed duplicate and unknown operation protection.
5. Baseline-integrated stage handling (historical provenance with 0 additional savings).
"""

from typing import List, Dict, Set, Any, Optional, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
import json
import os


class StageStatus(str, Enum):
    ACTIVE_FOR_REDUCTION = "ACTIVE_FOR_REDUCTION"
    BASELINE_INTEGRATED = "BASELINE_INTEGRATED"
    OVERLAPPING = "OVERLAPPING"
    REJECTED = "REJECTED"


class AuditFailureException(Exception):
    """Raised when an unknown, unprovable, or invalid operation is submitted."""
    pass


@dataclass
class CanonicalOperation:
    operation_id: str
    hash: str
    block: str
    round: str
    component: str
    operation_type: str
    description: str
    baseline_cost: int = 1
    claimed_by_stages: List[str] = field(default_factory=list)
    first_claiming_stage: Optional[str] = None
    overlap_stages: List[str] = field(default_factory=list)
    unique_saving: int = 0
    validation_status: str = "IN_BASELINE"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class StageClaimSummary:
    stage_name: str
    stage_status: StageStatus
    claimed_count: int
    unique_new_count: int
    overlap_count: int
    rejected_count: int
    claimed_operations: List[str]
    unique_new_operations: List[str]
    overlapping_operations: List[str]

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["stage_status"] = self.stage_status.value
        return d


class GlobalOperationLedger:
    def __init__(self, manifest_path: Optional[str] = None):
        if manifest_path is None:
            manifest_path = os.path.join(os.path.dirname(__file__), "canonical_operation_manifest.json")
        self.manifest_path = manifest_path

        self.baseline_ops: Dict[str, CanonicalOperation] = {}
        self.provenance_ops: Dict[str, CanonicalOperation] = {}  # Operations outside baseline (e.g. Stage 10 pre-baseline)
        self.stage_claims: Dict[str, StageClaimSummary] = {}
        self.stage_operation_sets: Dict[str, Set[str]] = {}

        self._load_manifest()

    def _load_manifest(self) -> None:
        if not os.path.exists(self.manifest_path):
            raise FileNotFoundError(f"Canonical baseline manifest not found at: {self.manifest_path}")

        with open(self.manifest_path, "r", encoding="utf-8") as f:
            manifest_data = json.load(f)

        for entry in manifest_data:
            op = CanonicalOperation(
                operation_id=entry["operation_id"],
                hash=entry.get("hash", ""),
                block=entry.get("block", ""),
                round=entry.get("round", ""),
                component=entry.get("component", ""),
                operation_type=entry.get("operation_type", ""),
                description=entry.get("description", ""),
                baseline_cost=entry.get("baseline_cost", 1)
            )
            self.baseline_ops[op.operation_id] = op

        total_cost = sum(op.baseline_cost for op in self.baseline_ops.values())
        if len(self.baseline_ops) != 3472 or total_cost != 3472:
            raise AuditFailureException(
                f"FATAL: Baseline manifest reconciliation mismatch! Operations: {len(self.baseline_ops)}, Total Cost: {total_cost}, Expected: 3472"
            )

    @property
    def baseline_count(self) -> int:
        return sum(op.baseline_cost for op in self.baseline_ops.values())

    def register_provenance_operations(self, provenance_entries: List[Dict[str, Any]]) -> None:
        """Registers pre-baseline operations (e.g., the 384 operations eliminated by Stage 10 from 3,856)."""
        for entry in provenance_entries:
            op = CanonicalOperation(
                operation_id=entry["operation_id"],
                hash=entry.get("hash", ""),
                block=entry.get("block", ""),
                round=entry.get("round", ""),
                component=entry.get("component", ""),
                operation_type=entry.get("operation_type", ""),
                description=entry.get("description", ""),
                baseline_cost=entry.get("baseline_cost", 1),
                validation_status="PRE_BASELINE_PROVENANCE"
            )
            self.provenance_ops[op.operation_id] = op

    def claim_operations(
        self,
        stage_name: str,
        operation_ids: List[str],
        stage_status: StageStatus = StageStatus.ACTIVE_FOR_REDUCTION,
        allow_provenance_claims: bool = False
    ) -> StageClaimSummary:
        """Claims a list of canonical operation IDs on behalf of a stage.

        Fail-closed behavior:
        1. If an operation ID is unknown: raises AuditFailureException.
        2. If an operation was already claimed: recorded as OVERLAP, 0 additional savings.
        3. If stage is BASELINE_INTEGRATED: recorded for provenance, 0 additional savings.
        4. If stage is ACTIVE_FOR_REDUCTION and operation is in baseline and unclimed: recorded as NEW saving.
        """
        unique_new_ops: List[str] = []
        overlap_ops: List[str] = []
        rejected_ops: List[str] = []

        # Validate existence of all operations first (fail-closed)
        for op_id in operation_ids:
            in_baseline = op_id in self.baseline_ops
            in_provenance = op_id in self.provenance_ops

            if not in_baseline and not in_provenance:
                raise AuditFailureException(
                    f"AUDIT REJECTED: Operation ID '{op_id}' is unknown and does not map to any canonical baseline or provenance operation."
                )

        # Process claims
        for op_id in operation_ids:
            if op_id in self.baseline_ops:
                op = self.baseline_ops[op_id]
            else:
                op = self.provenance_ops[op_id]

            if stage_name not in op.claimed_by_stages:
                op.claimed_by_stages.append(stage_name)

            if op.first_claiming_stage is None:
                # First time this operation is claimed
                op.first_claiming_stage = stage_name
                if stage_status == StageStatus.BASELINE_INTEGRATED:
                    op.unique_saving = 0
                    op.validation_status = "BASELINE_INTEGRATED"
                    unique_new_ops.append(op_id)
                elif stage_status == StageStatus.ACTIVE_FOR_REDUCTION:
                    if op_id in self.baseline_ops:
                        op.unique_saving = 1
                        op.validation_status = "ELIMINATED"
                        unique_new_ops.append(op_id)
                    else:
                        # Pre-baseline provenance cannot provide post-baseline reduction
                        op.unique_saving = 0
                        overlap_ops.append(op_id)
            else:
                # Operation already claimed by an earlier stage!
                if stage_name not in op.overlap_stages:
                    op.overlap_stages.append(stage_name)
                overlap_ops.append(op_id)

        claim_summary = StageClaimSummary(
            stage_name=stage_name,
            stage_status=stage_status,
            claimed_count=len(operation_ids),
            unique_new_count=len(unique_new_ops) if stage_status == StageStatus.ACTIVE_FOR_REDUCTION else 0,
            overlap_count=len(overlap_ops),
            rejected_count=len(rejected_ops),
            claimed_operations=list(operation_ids),
            unique_new_operations=unique_new_ops if stage_status == StageStatus.ACTIVE_FOR_REDUCTION else [],
            overlapping_operations=overlap_ops
        )

        self.stage_claims[stage_name] = claim_summary
        self.stage_operation_sets[stage_name] = set(operation_ids)
        return claim_summary

    def calculate_set_reconciliation(self) -> Dict[str, Any]:
        """Calculates explicit set-theoretic union, pairwise intersections, and remaining operations."""
        active_stages = [
            name for name, summary in self.stage_claims.items()
            if summary.stage_status == StageStatus.ACTIVE_FOR_REDUCTION
        ]

        # Union of all active reductions within baseline
        active_baseline_sets = {
            name: (self.stage_operation_sets[name] & set(self.baseline_ops.keys()))
            for name in active_stages
        }

        all_active_eliminated: Set[str] = set()
        for s in active_baseline_sets.values():
            all_active_eliminated |= s

        total_unique_eliminated = len(all_active_eliminated)
        final_effective_ops = self.baseline_count - total_unique_eliminated

        # Pairwise overlaps across all claimed stages
        all_stage_names = list(self.stage_operation_sets.keys())
        pairwise_overlaps: Dict[str, int] = {}
        for i in range(len(all_stage_names)):
            for j in range(i + 1, len(all_stage_names)):
                s1 = all_stage_names[i]
                s2 = all_stage_names[j]
                inter = len(self.stage_operation_sets[s1] & self.stage_operation_sets[s2])
                pairwise_overlaps[f"{s1}__{s2}"] = inter

        # Triple overlap if stages 10, 13, 14 are present
        triple_overlap = 0
        if "Stage10" in self.stage_operation_sets and "Stage13" in self.stage_operation_sets and "Stage14" in self.stage_operation_sets:
            triple_overlap = len(
                self.stage_operation_sets["Stage10"]
                & self.stage_operation_sets["Stage13"]
                & self.stage_operation_sets["Stage14"]
            )

        # Total overlap count across all claimed stages
        total_overlap_events = sum(summary.overlap_count for summary in self.stage_claims.values())

        return {
            "baseline": self.baseline_count,
            "total_unique_eliminated": total_unique_eliminated,
            "final_effective_operations": final_effective_ops,
            "total_overlap_events": total_overlap_events,
            "pairwise_overlaps": pairwise_overlaps,
            "triple_overlap": triple_overlap,
            "active_stages": active_stages
        }

    def save_ledger_json(self, output_path: str) -> None:
        """Saves full global ledger state to JSON."""
        data = {
            "baseline_count": self.baseline_count,
            "operations_count": len(self.baseline_ops),
            "stage_claims": {name: summary.to_dict() for name, summary in self.stage_claims.items()},
            "reconciliation": self.calculate_set_reconciliation(),
            "operations": {op_id: op.to_dict() for op_id, op in self.baseline_ops.items()}
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def generate_overlap_report(self) -> Tuple[Dict[str, Any], str]:
        """Generates machine-readable overlap report and markdown report."""
        reconcil = self.calculate_set_reconciliation()

        overlapping_ops_list = []
        for op_id, op in list(self.baseline_ops.items()) + list(self.provenance_ops.items()):
            if len(op.claimed_by_stages) > 1:
                overlapping_ops_list.append({
                    "operation_id": op.operation_id,
                    "first_claimed_by": op.first_claiming_stage,
                    "also_claimed_by": [s for s in op.claimed_by_stages if s != op.first_claiming_stage],
                    "counted_as_new_saving": op.unique_saving == 1
                })

        report_json = {
            "baseline": reconcil["baseline"],
            "total_overlap_events": reconcil["total_overlap_events"],
            "pairwise_overlaps": reconcil["pairwise_overlaps"],
            "triple_overlap": reconcil["triple_overlap"],
            "overlapping_operations_count": len(overlapping_ops_list),
            "overlapping_operations": overlapping_ops_list
        }

        # Markdown report
        lines = [
            "# Global Operation Overlap Audit Report",
            "",
            f"**Baseline Operations**: {reconcil['baseline']}",
            f"**Total Overlap Events Detected**: {reconcil['total_overlap_events']}",
            f"**Distinct Overlapping Operations**: {len(overlapping_ops_list)}",
            "",
            "## 1. Pairwise Intersections",
            "",
            "| Stage Pair | Overlapping Operations | Accounting Treatment |",
            "|:---|:---:|:---|"
        ]
        for pair, count in reconcil["pairwise_overlaps"].items():
            s1, s2 = pair.split("__")
            lines.append(f"| `{s1}` ∩ `{s2}` | **{count}** | Deduplicated via Set Union |")

        lines.extend([
            "",
            f"**Triple Overlap (`Stage10 ∩ Stage13 ∩ Stage14`)**: **{reconcil['triple_overlap']}**",
            "",
            "## 2. Itemized Duplicate Claims (Sample)",
            "",
            "| Operation ID | First Claimed By | Also Claimed By | Counted as New Saving? |",
            "|:---|:---:|:---:|:---:|"
        ])
        for item in overlapping_ops_list[:50]:
            lines.append(f"| `{item['operation_id']}` | `{item['first_claimed_by']}` | `{item['also_claimed_by']}` | {'YES' if item['counted_as_new_saving'] else '**NO (OVERLAP)**'} |")

        if len(overlapping_ops_list) > 50:
            lines.append(f"| ... and {len(overlapping_ops_list) - 50} more overlapping operations | | | |")

        lines.append("")
        return report_json, "\n".join(lines)
