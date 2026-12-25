"""Stage 19: Exact Shared Execution Graph (ESEG) Master Engine.

Coordinates the complete collective computation workflow:
1. Graph construction with canonical hash-consing
2. Algebraic normalization and cross-output factorization
3. Common-subexpression discovery
4. Single-pass shared execution
5. Exact output reconstruction
6. End-to-end physical accounting across C_discovery, C_construction,
   C_shared_execution, C_reconstruction, C_verification
7. Integration with Stage 10 SHA-256d optimization
"""

from __future__ import annotations
from typing import Dict, List, Any, Sequence, Tuple, Optional

from stage19_eseg.graph import ESEGraph, Node, MASK32
from stage19_eseg.discovery import SubexpressionDiscovery
from stage19_eseg.factorization import AlgebraicNormalizer, CrossOutputFactorizer
from stage19_eseg.execution import ESEGExecutor, ESEGCostLedger
from stage19_eseg.reconstruction import OutputReconstructor
from stage19_eseg.baselines import (
    ORIGINAL_STAGE10_REFERENCE_OPS,
    STAGE10_OPTIMIZED_EFFECTIVE_OPS,
    STAGE10_NOMINAL_GAIN,
    c_reference,
    c_stage10,
    r_stage10_factor,
    fit_power_law_alpha,
    compute_marginal_cost
)


class ESEGCompressor:
    """Master engine for Exact Shared Execution Graph compression."""
    def __init__(self):
        self.graph = ESEGraph()
        self.ledger = ESEGCostLedger()
        self.normalizer = AlgebraicNormalizer(self.graph)
        self.factorizer = CrossOutputFactorizer(self.graph)
        self.discovery = SubexpressionDiscovery(self.graph)
        self.reconstructor = OutputReconstructor(self.ledger)

    def build_and_execute_family(self, name: str, builder_func, *args, **kwargs) -> Dict[str, Any]:
        """Builds a family of computations, executes the shared graph, and reconstructs outputs."""
        # 1. Build
        output_ids = builder_func(self.graph, self.ledger, *args, **kwargs)
        
        # 2. Discover
        analysis = self.discovery.analyze_sharing()
        self.ledger.discovery_ops += analysis["discovery_cost_ops"]
        
        # 3. Execute
        executor = ESEGExecutor(self.graph, self.ledger)
        raw_outputs = executor.execute()
        
        # 4. Reconstruct
        reconstructed = self.reconstructor.reconstruct_direct_outputs(raw_outputs, output_ids)
        
        return {
            "name": name,
            "analysis": analysis,
            "reconstructed_count": len(reconstructed),
            "ledger": self.ledger.to_dict(),
            "total_physical_ops": self.ledger.total_physical_ops
        }
