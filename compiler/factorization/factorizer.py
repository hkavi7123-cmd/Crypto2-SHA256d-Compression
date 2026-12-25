"""Cross-instance Graph Factorization Engine for ENTROPY-IR.

Factors an ensemble program G_ensemble = U_{i=1}^N G_i into:
  G_shared (computed ONCE) + { G_residual_i (computed per candidate) }
"""

from typing import Dict, List, Any, Optional, Set, Tuple
from compiler.ir.compiler_ir import IRProgram, IRNode, ComputationCategory


class FactorizationResult:
    def __init__(
        self,
        shared_program: IRProgram,
        residual_programs: Dict[int, IRProgram],
        interface_values: Set[str],
        shared_cost: int,
        residual_cost_total: int,
        independent_cost_total: int,
        total_transformed_work: int,
        ccr: float
    ):
        self.shared_program = shared_program
        self.residual_programs = residual_programs
        self.interface_values = interface_values
        self.shared_cost = shared_cost
        self.residual_cost_total = residual_cost_total
        self.independent_cost_total = independent_cost_total
        self.total_transformed_work = total_transformed_work
        self.ccr = ccr

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shared_nodes_count": len(self.shared_program.nodes),
            "shared_cost": self.shared_cost,
            "residual_programs_count": len(self.residual_programs),
            "residual_cost_total": self.residual_cost_total,
            "interface_values": list(self.interface_values),
            "independent_cost_total": self.independent_cost_total,
            "total_transformed_work": self.total_transformed_work,
            "ccr": self.ccr
        }


class GraphFactorizer:
    def __init__(self):
        pass

    def factorize(self, program: IRProgram) -> FactorizationResult:
        """
        Analyzes an IRProgram spanning N instances and factors out invariant / shared computation.
        """
        instances = sorted(list(program.instances))
        num_instances = len(instances)

        if num_instances <= 1:
            # Single instance, nothing to factorize across instances
            total_c = program.total_cost()
            empty_shared = IRProgram(name=f"{program.name}_shared")
            return FactorizationResult(
                shared_program=empty_shared,
                residual_programs={0: program},
                interface_values=set(),
                shared_cost=0,
                residual_cost_total=total_c,
                independent_cost_total=total_c,
                total_transformed_work=total_c,
                ccr=1.0
            )

        # 1. Map signatures to node instances
        sig_to_nodes: Dict[str, List[IRNode]] = {}
        for node in program.nodes.values():
            sig = node.semantic_signature
            if sig not in sig_to_nodes:
                sig_to_nodes[sig] = []
            sig_to_nodes[sig].append(node)

        # 2. Identify shared signatures: appears across ALL instances or marked invariant
        shared_signatures: Set[str] = set()
        for sig, node_list in sig_to_nodes.items():
            inst_set = {n.instance_id for n in node_list}
            if len(inst_set) == num_instances:
                # Appears in all instances with identical semantic signature
                shared_signatures.add(sig)

        # 3. Construct G_shared
        shared_program = IRProgram(name=f"{program.name}_shared")
        shared_program.val_data = dict(program.val_data)
        shared_val_map: Dict[str, str] = {}  # instance_val_id -> shared_val_id
        shared_node_ids: Set[str] = set()

        # Add shared nodes (take representative from instance 0)
        for sig in shared_signatures:
            nodes_for_sig = sig_to_nodes[sig]
            rep_node = nodes_for_sig[0]
            shared_node = IRNode(
                node_id=f"SHARED.{rep_node.node_id}",
                op_type=rep_node.op_type,
                input_ids=list(rep_node.input_ids),
                output_id=f"SHARED.{rep_node.output_id}",
                constant_data=rep_node.constant_data,
                semantic_signature=rep_node.semantic_signature,
                data_type=rep_node.data_type,
                shape=rep_node.shape,
                instance_id=-1,  # Shared across all
                region_id=rep_node.region_id,
                dependencies=rep_node.dependencies,
                category=ComputationCategory.SHARED,
                resource=rep_node.resource,
                cost=rep_node.cost,
                concrete_val=rep_node.concrete_val,
                metadata={"factored_from_instances": list(inst_set)}
            )
            shared_program.add_node(shared_node)
            shared_node_ids.add(rep_node.node_id)
            for n in nodes_for_sig:
                shared_val_map[n.output_id] = shared_node.output_id
                shared_node_ids.add(n.node_id)

        # 4. Construct G_residual_i for each instance
        residual_programs: Dict[int, IRProgram] = {}
        interface_values: Set[str] = set()

        for inst_id in instances:
            res_prog = IRProgram(name=f"{program.name}_res_{inst_id}")
            res_prog.val_data = dict(program.val_data)

            for node in program.nodes.values():
                if node.instance_id == inst_id and node.node_id not in shared_node_ids:
                    # Update input references that now come from shared computation
                    new_inputs = []
                    for inp in node.input_ids:
                        if inp in shared_val_map:
                            shared_inp = shared_val_map[inp]
                            new_inputs.append(shared_inp)
                            interface_values.add(shared_inp)
                        else:
                            new_inputs.append(inp)

                    res_node = IRNode(
                        node_id=node.node_id,
                        op_type=node.op_type,
                        input_ids=new_inputs,
                        output_id=node.output_id,
                        constant_data=node.constant_data,
                        semantic_signature=node.semantic_signature,
                        data_type=node.data_type,
                        shape=node.shape,
                        instance_id=node.instance_id,
                        region_id=node.region_id,
                        dependencies=node.dependencies,
                        category=ComputationCategory.INSTANCE_DEPENDENT,
                        resource=node.resource,
                        cost=node.cost,
                        concrete_val=node.concrete_val,
                        metadata=dict(node.metadata)
                    )
                    res_prog.add_node(res_node)

            residual_programs[inst_id] = res_prog

        shared_cost = shared_program.total_cost()
        residual_cost_total = sum(rp.total_cost() for rp in residual_programs.values())
        independent_cost_total = program.total_cost()
        total_transformed_work = shared_cost + residual_cost_total

        ccr = independent_cost_total / total_transformed_work if total_transformed_work > 0 else 0.0

        return FactorizationResult(
            shared_program=shared_program,
            residual_programs=residual_programs,
            interface_values=interface_values,
            shared_cost=shared_cost,
            residual_cost_total=residual_cost_total,
            independent_cost_total=independent_cost_total,
            total_transformed_work=total_transformed_work,
            ccr=ccr
        )
