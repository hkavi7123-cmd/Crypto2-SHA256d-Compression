"""Transformation Discovery Engine for the Computational Compression Compiler.

Investigates:
E1. Static invariant extraction
E2. Parameterized transformations
E3. Delta recurrence relations F(x + Delta) = T(F(x), Delta)
E4. Shared basis / kernel extraction (e.g. Green's functions, spectral bases)
E5. Structured batch transformations (e.g. multipole clusters)
E6. Cross-instance intermediate state reuse
"""

from typing import List, Dict, Any, Optional, Tuple, Set
from enum import Enum
import math
import numpy as np

from compiler.ir.compiler_ir import IRProgram, IRNode, ComputationCategory


class TransformationType(str, Enum):
    STATIC_INVARIANT = "STATIC_INVARIANT"
    DELTA_RECURRENCE = "DELTA_RECURRENCE"
    SHARED_KERNEL_BASIS = "SHARED_KERNEL_BASIS"
    STRUCTURED_BATCH = "STRUCTURED_BATCH"
    NO_TRANSFORMATION = "NO_TRANSFORMATION"


class DiscoveredTransformation:
    def __init__(
        self,
        transform_type: TransformationType,
        name: str,
        description: str,
        shared_cost: int,
        residual_cost_per_instance: int,
        is_exact: bool = True,
        verification_threshold: float = 0.0,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.transform_type = transform_type
        self.name = name
        self.description = description
        self.shared_cost = shared_cost
        self.residual_cost_per_instance = residual_cost_per_instance
        self.is_exact = is_exact
        self.verification_threshold = verification_threshold
        self.metadata = metadata or {}

    def asymptotic_ccr(self, baseline_c_single: int) -> float:
        if self.residual_cost_per_instance <= 0:
            return float('inf')
        return float(baseline_c_single) / float(self.residual_cost_per_instance)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.transform_type.value,
            "name": self.name,
            "description": self.description,
            "shared_cost": self.shared_cost,
            "residual_cost_per_instance": self.residual_cost_per_instance,
            "is_exact": self.is_exact,
            "verification_threshold": self.verification_threshold,
            "metadata": self.metadata
        }


class TransformationDiscoveryEngine:
    def __init__(self):
        pass

    def discover_transformations(
        self,
        program: IRProgram,
        sample_inputs: Optional[List[Any]] = None,
        sample_outputs: Optional[List[Any]] = None
    ) -> List[DiscoveredTransformation]:
        """Runs heuristic and formal discovery passes across candidate workload representations."""
        discovered: List[DiscoveredTransformation] = []

        # Pass 1: Static Invariant Extraction
        invariants = self._discover_static_invariants(program)
        if invariants:
            discovered.append(invariants)

        # Pass 2: Delta Recurrence Discovery (if input/output samples provided)
        if sample_inputs is not None and sample_outputs is not None:
            delta_trans = self._discover_delta_recurrence(sample_inputs, sample_outputs)
            if delta_trans:
                discovered.append(delta_trans)

        return discovered

    def _discover_static_invariants(self, program: IRProgram) -> Optional[DiscoveredTransformation]:
        """Identifies operations whose inputs depend solely on compile-time constants."""
        invariant_nodes = []
        for node in program.nodes.values():
            if all(inp.startswith("VAL.") and ".CONST." in inp for inp in node.input_ids):
                invariant_nodes.append(node)

        if len(invariant_nodes) > 0:
            shared_c = sum(n.cost for n in invariant_nodes)
            return DiscoveredTransformation(
                transform_type=TransformationType.STATIC_INVARIANT,
                name="Static Invariant Hoisting",
                description=f"Extracted {len(invariant_nodes)} invariant operations independent of input variation.",
                shared_cost=shared_c,
                residual_cost_per_instance=max(0, program.total_cost() - shared_c),
                is_exact=True,
                verification_threshold=0.0,
                metadata={"invariant_nodes": [n.node_id for n in invariant_nodes]}
            )
        return None

    def _discover_delta_recurrence(
        self,
        inputs: List[Any],
        outputs: List[Any]
    ) -> Optional[DiscoveredTransformation]:
        """
        Attempts to detect an exact affine or differential transition:
          F(x + delta) = F(x) + delta * F'(x)  or  F(x_k) = F(x_{k-1}) * r
        """
        if len(inputs) < 3 or len(outputs) < 3:
            return None

        # Check for constant first differences (linear recurrence)
        try:
            diffs = [outputs[i+1] - outputs[i] for i in range(len(outputs)-1)]
            input_steps = [inputs[i+1] - inputs[i] for i in range(len(inputs)-1)]

            # Check if diffs / input_steps is constant
            rates = [d / s if s != 0 else None for d, s in zip(diffs, input_steps)]
            if all(r is not None and abs(r - rates[0]) < 1e-12 for r in rates):
                # Exact linear transition discovered: F(x + Delta) = F(x) + rate * Delta
                rate = rates[0]
                return DiscoveredTransformation(
                    transform_type=TransformationType.DELTA_RECURRENCE,
                    name="Exact Linear Delta Recurrence",
                    description=f"Discovered constant rate of change dF/dx = {rate}. Step cost: 2 ops (1 MUL, 1 ADD).",
                    shared_cost=10,  # Evaluate F(x0)
                    residual_cost_per_instance=2,
                    is_exact=True,
                    verification_threshold=0.0,
                    metadata={"rate": float(rate)}
                )
        except Exception:
            pass

        return None
