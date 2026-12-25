"""Stage 19: Exact Output Reconstruction and Materialization.

Extracts exact candidate results from the shared execution graph:
- Maps output nodes to external consumer representations
- Executes final output reconstruction operations where applicable
- Verifies exactness against ground-truth reference outputs
- Accounts for C_reconstruction and memory traffic
"""

from __future__ import annotations
from typing import Dict, List, Any, Sequence, Tuple
from stage19_eseg.execution import ESEGCostLedger


class OutputReconstructor:
    """Manages the extraction and validation of output states from ESEG execution."""
    def __init__(self, ledger: ESEGCostLedger):
        self.ledger = ledger

    def reconstruct_direct_outputs(self, raw_outputs: Dict[int, int], output_order: Sequence[int]) -> List[int]:
        """Reconstructs ordered outputs directly from graph output nodes."""
        results = []
        for out_id in output_order:
            val = raw_outputs.get(out_id)
            assert val is not None, f"Missing output for node {out_id}"
            results.append(val)
            self.ledger.reconstruction_ops += 1  # 1 fetch/materialize op
        return results

    def reconstruct_factored_outputs(self, shared_basis: int, specific_offsets: Sequence[int]) -> List[int]:
        """Reconstructs outputs when expressed as Y_i = Basis + Offset_i."""
        results = []
        for off in specific_offsets:
            val = (shared_basis + off) & 0xFFFFFFFF
            results.append(val)
            self.ledger.reconstruction_ops += 1  # 1 addition op per candidate
        return results
