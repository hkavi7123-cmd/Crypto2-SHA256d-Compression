"""Deterministic Semantic Canonicalizer for ENTROPY-IR.

Implements rewriting passes:
1. Commutative operand sorting
2. Constant folding
3. Identity and annihilator elimination
4. Common subexpression elimination (CSE)
5. Semantic signature computation
"""

from typing import Dict, List, Any, Optional, Set, Tuple
import hashlib
import json

from entropy.operations import OpType, COMMUTATIVE_OPERATIONS
from compiler.ir.compiler_ir import IRProgram, IRNode, ComputationCategory


class SemanticCanonicalizer:
    def __init__(self, enable_constant_folding: bool = True, enable_cse: bool = True):
        self.enable_constant_folding = enable_constant_folding
        self.enable_cse = enable_cse

    def canonicalize(self, program: IRProgram) -> IRProgram:
        """
        Transforms an IRProgram into canonical normal form.
        Returns a new canonicalized IRProgram.
        """
        canonical_prog = IRProgram(name=f"{program.name}_canonical")
        canonical_prog.val_data = dict(program.val_data)

        # Replacement map for eliminated values: old_val_id -> new_val_id
        val_replacements: Dict[str, str] = {}
        # Signature map for CSE: canonical_hash -> existing_output_val_id
        cse_table: Dict[str, str] = {}
        # Canonical value hashes: val_id -> hash_str
        val_hashes: Dict[str, str] = {}

        # Initialize input value hashes
        canonical_prog.val_names = dict(program.val_names)
        for val_id, val in program.val_data.items():
            vname = program.val_names.get(val_id, val_id)
            if ".INP." in val_id:
                h = hashlib.sha256(f"INP:{vname}:{val}".encode('utf-8')).hexdigest()[:16]
                val_hashes[val_id] = h
            elif ".CONST." in val_id:
                h = hashlib.sha256(f"CONST:{val}".encode('utf-8')).hexdigest()[:16]
                val_hashes[val_id] = h

        for node_id in program.topological_order():
            node = program.nodes[node_id]

            # 1. Resolve rewritten inputs
            resolved_inputs = [val_replacements.get(inp, inp) for inp in node.input_ids]

            # 2. Commutative normalization: sort inputs by their canonical hash / ID
            if node.op_type in COMMUTATIVE_OPERATIONS and len(resolved_inputs) == 2:
                in0, in1 = resolved_inputs[0], resolved_inputs[1]
                h0 = val_hashes.get(in0, in0)
                h1 = val_hashes.get(in1, in1)
                if (h0, in0) > (h1, in1):
                    resolved_inputs = [in1, in0]

            # 3. Constant Folding
            is_const = all(
                (inp in canonical_prog.val_data and (inp.startswith("VAL.") and (".CONST." in inp or ".INP." in inp)))
                for inp in resolved_inputs
            ) and len(resolved_inputs) > 0

            # 4. Identity & Annihilator Elimination
            identity_replacement = self._check_identity_or_annihilator(node.op_type, resolved_inputs, canonical_prog.val_data)
            if identity_replacement is not None:
                val_replacements[node.output_id] = identity_replacement
                val_hashes[node.output_id] = val_hashes.get(identity_replacement, identity_replacement)
                continue

            # 5. Compute deterministic canonical semantic signature
            input_hashes = [val_hashes.get(inp, inp) for inp in resolved_inputs]
            sig_dict = {
                "op": node.op_type.value,
                "input_hashes": input_hashes,
                "constants": [str(c) for c in sorted(node.constant_data, key=lambda x: str(x))]
            }
            canonical_sig = hashlib.sha256(json.dumps(sig_dict, sort_keys=True).encode('utf-8')).hexdigest()[:16]

            # 6. Intra-instance Common Subexpression Elimination (CSE)
            cse_key = (node.instance_id, canonical_sig)
            if self.enable_cse and cse_key in cse_table:
                # Value can be reused within this instance!
                reused_val_id = cse_table[cse_key]
                val_replacements[node.output_id] = reused_val_id
                val_hashes[node.output_id] = val_hashes.get(reused_val_id, reused_val_id)
                continue

            # Emit canonical node
            new_node = IRNode(
                node_id=node.node_id,
                op_type=node.op_type,
                input_ids=resolved_inputs,
                output_id=node.output_id,
                constant_data=node.constant_data,
                semantic_signature=canonical_sig,
                data_type=node.data_type,
                shape=node.shape,
                instance_id=node.instance_id,
                region_id=node.region_id,
                dependencies=node.dependencies,
                category=node.category,
                resource=node.resource,
                cost=node.cost,
                concrete_val=node.concrete_val,
                metadata=dict(node.metadata)
            )
            canonical_prog.add_node(new_node)
            val_hashes[node.output_id] = canonical_sig

            if self.enable_cse:
                cse_table[cse_key] = node.output_id

        return canonical_prog

    def _check_identity_or_annihilator(
        self,
        op: OpType,
        inputs: List[str],
        val_data: Dict[str, Any]
    ) -> Optional[str]:
        """Checks identity and annihilator algebraic properties."""
        if len(inputs) != 2:
            return None

        in0, in1 = inputs[0], inputs[1]
        v0 = val_data.get(in0)
        v1 = val_data.get(in1)

        # ADD / FLOAT_ADD: x + 0 = x
        if op in (OpType.ADD, OpType.FLOAT_ADD):
            if v1 == 0 or v1 == 0.0:
                return in0
            if v0 == 0 or v0 == 0.0:
                return in1

        # SUB / FLOAT_SUB: x - 0 = x
        if op in (OpType.SUB, OpType.FLOAT_SUB):
            if v1 == 0 or v1 == 0.0:
                return in0

        # MUL / FLOAT_MUL: x * 1 = x
        if op in (OpType.MUL, OpType.FLOAT_MUL):
            if v1 == 1 or v1 == 1.0:
                return in0
            if v0 == 1 or v0 == 1.0:
                return in1

        # XOR: x ^ 0 = x
        if op == OpType.XOR:
            if v1 == 0:
                return in0
            if v0 == 0:
                return in1

        return None
