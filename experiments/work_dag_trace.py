"""Exact Work-DAG Trace Generation for SHA-256d Ensembles.

Builds exact computation traces for multiple candidates under real Bitcoin headers.
Each node represents a semantic computational operation with:
- node_id: deterministic semantic identifier
- semantic_operation: operation type (e.g. SIGMA1, CH, ADD_T1, ROUND_STEP, SCHED_STEP)
- input_dependencies: list of parent node IDs
- output: concrete 32-bit word output
- bit_width: 32
- constants: constant parameters (e.g. K_t, padding constants)
- round: round index (0..63)
- hash_index: 1 or 2 (Hash 1 or Hash 2)
- candidate_id: candidate index (0..N-1)
- estimated_logical_cost: canonical baseline operation equivalent
- dependency_depth: depth in DAG
"""

from typing import List, Dict, Tuple, Any, Set, Optional
import struct
import hashlib
import time

K256 = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc,
    0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
    0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3,
    0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5,
    0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]

H_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]


def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def shr(x: int, n: int) -> int:
    return (x >> n) & 0xFFFFFFFF


def ch(x: int, y: int, z: int) -> int:
    return (x & y) ^ (~x & z) & 0xFFFFFFFF


def maj(x: int, y: int, z: int) -> int:
    return (x & y) ^ (x & z) ^ (y & z) & 0xFFFFFFFF


def Sigma0(x: int) -> int:
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)


def Sigma1(x: int) -> int:
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)


def sigma0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ shr(x, 3)


def sigma1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ shr(x, 10)


class DAGNode:
    """A semantic node in the computation graph."""
    __slots__ = (
        'node_id', 'semantic_operation', 'input_dependencies', 'output',
        'bit_width', 'constants', 'round', 'hash_index', 'candidate_id',
        'logical_cost', 'dependency_depth'
    )

    def __init__(
        self,
        node_id: str,
        semantic_operation: str,
        input_dependencies: List[str],
        output: int,
        constants: List[int],
        round_idx: int,
        hash_idx: int,
        candidate_id: int,
        logical_cost: int = 1,
        dependency_depth: int = 0
    ):
        self.node_id = node_id
        self.semantic_operation = semantic_operation
        self.input_dependencies = input_dependencies
        self.output = output & 0xFFFFFFFF
        self.bit_width = 32
        self.constants = constants
        self.round = round_idx
        self.hash_index = hash_idx
        self.candidate_id = candidate_id
        self.logical_cost = logical_cost
        self.dependency_depth = dependency_depth

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "semantic_operation": self.semantic_operation,
            "input_dependencies": self.input_dependencies,
            "output": f"0x{self.output:08x}",
            "bit_width": self.bit_width,
            "constants": [f"0x{c:08x}" for c in self.constants],
            "round": self.round,
            "hash_index": self.hash_index,
            "candidate_id": self.candidate_id,
            "logical_cost": self.logical_cost,
            "dependency_depth": self.dependency_depth
        }


class ExecutionTrace:
    """Stores the full DAG of operations for an ensemble."""
    def __init__(self):
        self.nodes: Dict[str, DAGNode] = {}
        self.edges: List[Tuple[str, str]] = []  # (parent, child)

    def add_node(self, node: DAGNode) -> None:
        self.nodes[node.node_id] = node
        for parent_id in node.input_dependencies:
            self.edges.append((parent_id, node.node_id))


def generate_single_candidate_trace(
    header_76: bytes,
    nonce: int,
    cand_id: int
) -> ExecutionTrace:
    """Generates the full exact computation DAG for a single candidate."""
    trace = ExecutionTrace()

    # =========================================================================
    # 1. Block 0 of Hash 1 (Midstate)
    # =========================================================================
    w_block0 = list(struct.unpack(">16I", header_76[:64]))
    w_full0: List[int] = []

    # Inputs: W0..W15
    for t in range(16):
        node_id = f"H1.B0.W{t:02d}.C{cand_id}"
        node = DAGNode(
            node_id=node_id,
            semantic_operation="INPUT_WORD",
            input_dependencies=[],
            output=w_block0[t],
            constants=[w_block0[t]],
            round_idx=-1,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=0,
            dependency_depth=0
        )
        trace.add_node(node)
        w_full0.append(w_block0[t])

    # Message Schedule W16..W63
    for t in range(16, 64):
        s0_val = sigma0(w_full0[t - 15])
        s1_val = sigma1(w_full0[t - 2])
        wt_val = (s1_val + w_full0[t - 7] + s0_val + w_full0[t - 16]) & 0xFFFFFFFF
        w_full0.append(wt_val)

        node_id = f"H1.B0.W{t:02d}.C{cand_id}"
        deps = [
            f"H1.B0.W{t-2:02d}.C{cand_id}",
            f"H1.B0.W{t-7:02d}.C{cand_id}",
            f"H1.B0.W{t-15:02d}.C{cand_id}",
            f"H1.B0.W{t-16:02d}.C{cand_id}"
        ]
        depth = max(trace.nodes[d].dependency_depth for d in deps) + 1
        node = DAGNode(
            node_id=node_id,
            semantic_operation="SCHEDULE_EXPANSION",
            input_dependencies=deps,
            output=wt_val,
            constants=[],
            round_idx=t,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=9,  # sigma1 (3) + sigma0 (3) + 3 adds
            dependency_depth=depth
        )
        trace.add_node(node)

    # Initial Constants H_INIT
    state_names = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
    cur_state = list(H_INIT)
    cur_state_nodes = [f"H1.INIT.{name}" for name in state_names]
    for idx, name in enumerate(state_names):
        if cur_state_nodes[idx] not in trace.nodes:
            trace.add_node(DAGNode(
                node_id=cur_state_nodes[idx],
                semantic_operation="INIT_CONSTANT",
                input_dependencies=[],
                output=cur_state[idx],
                constants=[cur_state[idx]],
                round_idx=-1,
                hash_idx=1,
                candidate_id=cand_id,
                logical_cost=0,
                dependency_depth=0
            ))

    # Compression Rounds 0..63 for Block 0
    a, b, c, d, e, f, g, h = cur_state
    for t in range(64):
        s1 = Sigma1(e)
        ch_t = ch(e, f, g)
        kt = K256[t]
        wt = w_full0[t]
        T1 = (h + s1 + ch_t + kt + wt) & 0xFFFFFFFF
        s0 = Sigma0(a)
        maj_t = maj(a, b, c)
        T2 = (s0 + maj_t) & 0xFFFFFFFF

        next_e = (d + T1) & 0xFFFFFFFF
        next_a = (T1 + T2) & 0xFFFFFFFF

        node_id_e = f"H1.B0.R{t:02d}.E.C{cand_id}"
        node_id_a = f"H1.B0.R{t:02d}.A.C{cand_id}"

        deps = [cur_state_nodes[i] for i in range(8)] + [f"H1.B0.W{t:02d}.C{cand_id}"]
        depth = max(trace.nodes[dep].dependency_depth for dep in deps) + 1

        trace.add_node(DAGNode(
            node_id=node_id_e,
            semantic_operation="ROUND_STEP_E",
            input_dependencies=deps,
            output=next_e,
            constants=[kt],
            round_idx=t,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=11,
            dependency_depth=depth
        ))
        trace.add_node(DAGNode(
            node_id=node_id_a,
            semantic_operation="ROUND_STEP_A",
            input_dependencies=deps,
            output=next_a,
            constants=[kt],
            round_idx=t,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=9,
            dependency_depth=depth
        ))

        cur_state = [next_a, a, b, c, next_e, e, f, g]
        cur_state_nodes = [node_id_a, cur_state_nodes[0], cur_state_nodes[1], cur_state_nodes[2],
                           node_id_e, cur_state_nodes[4], cur_state_nodes[5], cur_state_nodes[6]]
        a, b, c, d, e, f, g, h = cur_state

    # Midstate accumulation
    midstate_nodes = []
    midstate_vals = []
    for idx, name in enumerate(state_names):
        val = (H_INIT[idx] + cur_state[idx]) & 0xFFFFFFFF
        midstate_vals.append(val)
        m_id = f"H1.MIDSTATE.{name}.C{cand_id}"
        deps = [f"H1.INIT.{name}", cur_state_nodes[idx]]
        trace.add_node(DAGNode(
            node_id=m_id,
            semantic_operation="STATE_ACCUMULATION",
            input_dependencies=deps,
            output=val,
            constants=[],
            round_idx=64,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=1,
            dependency_depth=trace.nodes[cur_state_nodes[idx]].dependency_depth + 1
        ))
        midstate_nodes.append(m_id)

    # =========================================================================
    # 2. Block 1 of Hash 1 (Nonce block)
    # =========================================================================
    w0_const = struct.unpack(">I", header_76[64:68])[0]
    w1_const = struct.unpack(">I", header_76[68:72])[0]
    w2_const = struct.unpack(">I", header_76[72:76])[0]
    w3_nonce = struct.unpack(">I", struct.pack("<I", nonce))[0]

    b1_inputs = [w0_const, w1_const, w2_const, w3_nonce, 0x80000000] + [0]*10 + [0x00000280]
    w_full1: List[int] = []

    for t in range(16):
        node_id = f"H1.B1.W{t:02d}.C{cand_id}"
        trace.add_node(DAGNode(
            node_id=node_id,
            semantic_operation="INPUT_NONCE" if t == 3 else "INPUT_CONSTANT",
            input_dependencies=[],
            output=b1_inputs[t],
            constants=[b1_inputs[t]],
            round_idx=-1,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=0,
            dependency_depth=0
        ))
        w_full1.append(b1_inputs[t])

    # Message schedule for Block 1
    for t in range(16, 64):
        s0_val = sigma0(w_full1[t - 15])
        s1_val = sigma1(w_full1[t - 2])
        wt_val = (s1_val + w_full1[t - 7] + s0_val + w_full1[t - 16]) & 0xFFFFFFFF
        w_full1.append(wt_val)

        node_id = f"H1.B1.W{t:02d}.C{cand_id}"
        deps = [
            f"H1.B1.W{t-2:02d}.C{cand_id}",
            f"H1.B1.W{t-7:02d}.C{cand_id}",
            f"H1.B1.W{t-15:02d}.C{cand_id}",
            f"H1.B1.W{t-16:02d}.C{cand_id}"
        ]
        depth = max(trace.nodes[d].dependency_depth for d in deps) + 1
        trace.add_node(DAGNode(
            node_id=node_id,
            semantic_operation="SCHEDULE_EXPANSION",
            input_dependencies=deps,
            output=wt_val,
            constants=[],
            round_idx=t,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=9,
            dependency_depth=depth
        ))

    # Compression rounds Block 1 starting from midstate
    cur_state = list(midstate_vals)
    cur_state_nodes = list(midstate_nodes)
    a, b, c, d, e, f, g, h = cur_state

    for t in range(64):
        s1 = Sigma1(e)
        ch_t = ch(e, f, g)
        kt = K256[t]
        wt = w_full1[t]
        T1 = (h + s1 + ch_t + kt + wt) & 0xFFFFFFFF
        s0 = Sigma0(a)
        maj_t = maj(a, b, c)
        T2 = (s0 + maj_t) & 0xFFFFFFFF

        next_e = (d + T1) & 0xFFFFFFFF
        next_a = (T1 + T2) & 0xFFFFFFFF

        node_id_e = f"H1.B1.R{t:02d}.E.C{cand_id}"
        node_id_a = f"H1.B1.R{t:02d}.A.C{cand_id}"

        deps = [cur_state_nodes[i] for i in range(8)] + [f"H1.B1.W{t:02d}.C{cand_id}"]
        depth = max(trace.nodes[dep].dependency_depth for dep in deps) + 1

        trace.add_node(DAGNode(
            node_id=node_id_e,
            semantic_operation="ROUND_STEP_E",
            input_dependencies=deps,
            output=next_e,
            constants=[kt],
            round_idx=t,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=11,
            dependency_depth=depth
        ))
        trace.add_node(DAGNode(
            node_id=node_id_a,
            semantic_operation="ROUND_STEP_A",
            input_dependencies=deps,
            output=next_a,
            constants=[kt],
            round_idx=t,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=9,
            dependency_depth=depth
        ))

        cur_state = [next_a, a, b, c, next_e, e, f, g]
        cur_state_nodes = [node_id_a, cur_state_nodes[0], cur_state_nodes[1], cur_state_nodes[2],
                           node_id_e, cur_state_nodes[4], cur_state_nodes[5], cur_state_nodes[6]]
        a, b, c, d, e, f, g, h = cur_state

    # Hash 1 Final Digest Accumulation
    h1_digest_nodes = []
    h1_digest_vals = []
    for idx, name in enumerate(state_names):
        val = (midstate_vals[idx] + cur_state[idx]) & 0xFFFFFFFF
        h1_digest_vals.append(val)
        d_id = f"H1.DIGEST.{name}.C{cand_id}"
        deps = [midstate_nodes[idx], cur_state_nodes[idx]]
        trace.add_node(DAGNode(
            node_id=d_id,
            semantic_operation="DIGEST_ACCUMULATION",
            input_dependencies=deps,
            output=val,
            constants=[],
            round_idx=64,
            hash_idx=1,
            candidate_id=cand_id,
            logical_cost=1,
            dependency_depth=trace.nodes[cur_state_nodes[idx]].dependency_depth + 1
        ))
        h1_digest_nodes.append(d_id)

    # =========================================================================
    # 3. Hash 2 Block 0
    # =========================================================================
    w_hash2 = list(h1_digest_vals) + [0x80000000] + [0]*6 + [0x00000100]
    w_full2: List[int] = []

    for t in range(16):
        node_id = f"H2.B0.W{t:02d}.C{cand_id}"
        deps = [h1_digest_nodes[t]] if t < 8 else []
        trace.add_node(DAGNode(
            node_id=node_id,
            semantic_operation="HASH1_DIGEST_INPUT" if t < 8 else "HASH2_PADDING",
            input_dependencies=deps,
            output=w_hash2[t],
            constants=[w_hash2[t]] if t >= 8 else [],
            round_idx=-1,
            hash_idx=2,
            candidate_id=cand_id,
            logical_cost=0,
            dependency_depth=(trace.nodes[deps[0]].dependency_depth + 1) if deps else 0
        ))
        w_full2.append(w_hash2[t])

    # Hash 2 schedule expansion
    for t in range(16, 64):
        s0_val = sigma0(w_full2[t - 15])
        s1_val = sigma1(w_full2[t - 2])
        wt_val = (s1_val + w_full2[t - 7] + s0_val + w_full2[t - 16]) & 0xFFFFFFFF
        w_full2.append(wt_val)

        node_id = f"H2.B0.W{t:02d}.C{cand_id}"
        deps = [
            f"H2.B0.W{t-2:02d}.C{cand_id}",
            f"H2.B0.W{t-7:02d}.C{cand_id}",
            f"H2.B0.W{t-15:02d}.C{cand_id}",
            f"H2.B0.W{t-16:02d}.C{cand_id}"
        ]
        depth = max(trace.nodes[d].dependency_depth for d in deps) + 1
        trace.add_node(DAGNode(
            node_id=node_id,
            semantic_operation="SCHEDULE_EXPANSION",
            input_dependencies=deps,
            output=wt_val,
            constants=[],
            round_idx=t,
            hash_idx=2,
            candidate_id=cand_id,
            logical_cost=9,
            dependency_depth=depth
        ))

    # Hash 2 initial state
    cur_state = list(H_INIT)
    cur_state_nodes = [f"H2.INIT.{name}" for name in state_names]
    for idx, name in enumerate(state_names):
        if cur_state_nodes[idx] not in trace.nodes:
            trace.add_node(DAGNode(
                node_id=cur_state_nodes[idx],
                semantic_operation="INIT_CONSTANT",
                input_dependencies=[],
                output=cur_state[idx],
                constants=[cur_state[idx]],
                round_idx=-1,
                hash_idx=2,
                candidate_id=cand_id,
                logical_cost=0,
                dependency_depth=0
            ))

    a, b, c, d, e, f, g, h = cur_state
    for t in range(64):
        s1 = Sigma1(e)
        ch_t = ch(e, f, g)
        kt = K256[t]
        wt = w_full2[t]
        T1 = (h + s1 + ch_t + kt + wt) & 0xFFFFFFFF
        s0 = Sigma0(a)
        maj_t = maj(a, b, c)
        T2 = (s0 + maj_t) & 0xFFFFFFFF

        next_e = (d + T1) & 0xFFFFFFFF
        next_a = (T1 + T2) & 0xFFFFFFFF

        node_id_e = f"H2.B0.R{t:02d}.E.C{cand_id}"
        node_id_a = f"H2.B0.R{t:02d}.A.C{cand_id}"

        deps = [cur_state_nodes[i] for i in range(8)] + [f"H2.B0.W{t:02d}.C{cand_id}"]
        depth = max(trace.nodes[dep].dependency_depth for dep in deps) + 1

        trace.add_node(DAGNode(
            node_id=node_id_e,
            semantic_operation="ROUND_STEP_E",
            input_dependencies=deps,
            output=next_e,
            constants=[kt],
            round_idx=t,
            hash_idx=2,
            candidate_id=cand_id,
            logical_cost=11,
            dependency_depth=depth
        ))
        trace.add_node(DAGNode(
            node_id=node_id_a,
            semantic_operation="ROUND_STEP_A",
            input_dependencies=deps,
            output=next_a,
            constants=[kt],
            round_idx=t,
            hash_idx=2,
            candidate_id=cand_id,
            logical_cost=9,
            dependency_depth=depth
        ))

        cur_state = [next_a, a, b, c, next_e, e, f, g]
        cur_state_nodes = [node_id_a, cur_state_nodes[0], cur_state_nodes[1], cur_state_nodes[2],
                           node_id_e, cur_state_nodes[4], cur_state_nodes[5], cur_state_nodes[6]]
        a, b, c, d, e, f, g, h = cur_state

    # Hash 2 Final Digest
    h2_digest_vals = []
    for idx, name in enumerate(state_names):
        val = (H_INIT[idx] + cur_state[idx]) & 0xFFFFFFFF
        h2_digest_vals.append(val)
        d_id = f"H2.FINAL.{name}.C{cand_id}"
        deps = [f"H2.INIT.{name}", cur_state_nodes[idx]]
        trace.add_node(DAGNode(
            node_id=d_id,
            semantic_operation="FINAL_DIGEST_ACCUMULATION",
            input_dependencies=deps,
            output=val,
            constants=[],
            round_idx=64,
            hash_idx=2,
            candidate_id=cand_id,
            logical_cost=1,
            dependency_depth=trace.nodes[cur_state_nodes[idx]].dependency_depth + 1
        ))

    return trace


def generate_ensemble_work_dag(
    header_76: bytes,
    nonces: List[int]
) -> ExecutionTrace:
    """Combines individual candidate traces into an ensemble Work-DAG (G_original)."""
    combined_trace = ExecutionTrace()
    for cand_id, nonce in enumerate(nonces):
        cand_trace = generate_single_candidate_trace(header_76, nonce, cand_id)
        for node_id, node in cand_trace.nodes.items():
            combined_trace.nodes[node_id] = node
        combined_trace.edges.extend(cand_trace.edges)
    return combined_trace
