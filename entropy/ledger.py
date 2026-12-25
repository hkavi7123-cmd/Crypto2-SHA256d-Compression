"""Multi-resource cost ledger and global set-union deduplication engine."""

from typing import Dict, List, Set, Any, Optional
import json
import os

from entropy.resources import ResourceType, ResourceVector
from entropy.work_quantum import WorkQuantum


class CostEntry:
    __slots__ = ('operation_id', 'signature', 'resource', 'quantity', 'unit', 'is_overlap')

    def __init__(
        self,
        operation_id: str,
        signature: str,
        resource: ResourceType,
        quantity: float,
        unit: str = "operation",
        is_overlap: bool = False
    ):
        self.operation_id = operation_id
        self.signature = signature
        self.resource = resource
        self.quantity = quantity
        self.unit = unit
        self.is_overlap = is_overlap

    def to_dict(self) -> Dict[str, Any]:
        return {
            "operation_id": self.operation_id,
            "signature": self.signature,
            "resource": self.resource.value,
            "quantity": self.quantity,
            "unit": self.unit,
            "is_overlap": self.is_overlap
        }


class MultiResourceCostLedger:
    """Manages independent resource category tracking and set-union deduplication."""
    def __init__(self, persistent_file: Optional[str] = None):
        self.persistent_file = persistent_file
        self.entries: List[CostEntry] = []
        self.known_signatures: Set[str] = set()       # S_previous
        self.session_signatures: Set[str] = set()     # S_new
        self.resource_totals = ResourceVector()
        self.overlapping_signatures: Set[str] = set()

        if persistent_file and os.path.exists(persistent_file):
            self.load_known_ledger(persistent_file)

    def load_known_ledger(self, filepath: str) -> None:
        """Loads historical signatures into S_previous."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.known_signatures = set(data.get("known_signatures", []))
        except Exception:
            self.known_signatures = set()

    def save_ledger(self, filepath: Optional[str] = None) -> None:
        """Saves current global state to disk."""
        target = filepath or self.persistent_file
        if not target:
            return
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
        # Update known signatures with session signatures
        all_sigs = list(self.known_signatures.union(self.session_signatures))
        data = {
            "known_signatures_count": len(all_sigs),
            "known_signatures": sorted(all_sigs),
            "resource_totals": self.resource_totals.to_dict()
        }
        with open(target, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

    def record_quantum(
        self,
        wq: WorkQuantum,
        custom_vector: Optional[ResourceVector] = None
    ) -> bool:
        """Records a Work Quantum.
        Applies set-union deduplication:
        Returns True if the operation is genuinely NEW work.
        Returns False if the operation is OVERLAPPING / previously credited.
        """
        sig = wq.signature
        self.session_signatures.add(sig)

        is_overlap = sig in self.known_signatures
        if is_overlap:
            self.overlapping_signatures.add(sig)

        # Allocate resource vector
        vec = custom_vector or ResourceVector(alu=wq.cost)
        self.resource_totals = self.resource_totals.add(vec)

        entry = CostEntry(
            operation_id=wq.wq_id,
            signature=sig,
            resource=wq.resource_type,
            quantity=wq.cost,
            is_overlap=is_overlap
        )
        self.entries.append(entry)

        return not is_overlap

    def compute_set_union_accounting(self) -> Dict[str, Any]:
        r"""Calculates exact set-union deduplication metrics:
        new_work = |(S_new U S_prev) \ S_prev|
        """
        s_prev = self.known_signatures
        s_new = self.session_signatures

        union_set = s_new.union(s_prev)
        genuinely_new_set = union_set.difference(s_prev)
        overlap_set = s_new.intersection(s_prev)

        return {
            "s_previous_count": len(s_prev),
            "s_new_count": len(s_new),
            "s_union_count": len(union_set),
            "genuinely_new_count": len(genuinely_new_set),
            "overlap_count": len(overlap_set),
            "total_recorded_entries": len(self.entries),
            "resource_vector": self.resource_totals.to_dict()
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "accounting": self.compute_set_union_accounting(),
            "entries_sample": [e.to_dict() for e in self.entries[:100]]
        }
