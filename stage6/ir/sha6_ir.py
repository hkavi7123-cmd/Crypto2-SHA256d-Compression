"""SHA6_IR: Canonical Intermediate Representation for SHA-256 Computational Graphs.

Explicitly distinguishes Z/(2^32 Z) modular ring operations from GF(2) Boolean field operations.
Enables exact graph analysis, topological measurements, equality saturation, and structural factorization.
"""

from enum import Enum, auto
from typing import List, Dict, Tuple, Optional, Any, Set
import json

# Standard SHA-256 constants
K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]

H_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]

class Domain(Enum):
    RING_Z32 = "Z/(2^32 Z)"
    FIELD_GF2 = "GF(2)^32"
    CONTROL = "CONTROL"

class OpType(Enum):
    INPUT = "INPUT"
    CONST = "CONST"
    ADD_MOD32 = "ADD_MOD32"
    XOR = "XOR"
    AND = "AND"
    OR = "OR"
    NOT = "NOT"
    ROTR = "ROTR"
    SHR = "SHR"
    FEED_FORWARD = "FEED_FORWARD"

class IRNode:
    def __init__(self, node_id: int, op: OpType, domain: Domain, args: List[int],
                 val: Optional[int] = None, name: str = "", round_idx: int = -1, shift_imm: int = 0):
        self.id = node_id
        self.op = op
        self.domain = domain
        self.args = args # IDs of input nodes
        self.val = val # Integer constant value if op == CONST
        self.name = name
        self.round_idx = round_idx
        self.shift_imm = shift_imm # Shift/rotation distance

    def __repr__(self):
        return f"Node({self.id}, {self.op.name}, {self.name}, r={self.round_idx})"

class SHA6Graph:
    def __init__(self, name: str = "SHA256_Graph"):
        self.name = name
        self.nodes: List[IRNode] = []
        self._const_cache: Dict[int, int] = {}
        self.inputs: Dict[str, int] = {}
        self.outputs: List[int] = []

    def add_node(self, op: OpType, domain: Domain, args: List[int], val: Optional[int] = None,
                 name: str = "", round_idx: int = -1, shift_imm: int = 0) -> int:
        nid = len(self.nodes)
        node = IRNode(nid, op, domain, args, val, name, round_idx, shift_imm)
        self.nodes.append(node)
        return nid

    def input_word(self, name: str, round_idx: int = -1) -> int:
        nid = self.add_node(OpType.INPUT, Domain.RING_Z32, [], name=name, round_idx=round_idx)
        self.inputs[name] = nid
        return nid

    def const_word(self, val: int, name: str = "", round_idx: int = -1) -> int:
        val = val & 0xFFFFFFFF
        if val in self._const_cache:
            return self._const_cache[val]
        nid = self.add_node(OpType.CONST, Domain.RING_Z32, [], val=val,
                            name=name if name else f"0x{val:08x}", round_idx=round_idx)
        self._const_cache[val] = nid
        return nid

    def add(self, a: int, b: int, name: str = "", round_idx: int = -1) -> int:
        return self.add_node(OpType.ADD_MOD32, Domain.RING_Z32, [a, b], name=name, round_idx=round_idx)

    def xor(self, a: int, b: int, name: str = "", round_idx: int = -1) -> int:
        return self.add_node(OpType.XOR, Domain.FIELD_GF2, [a, b], name=name, round_idx=round_idx)

    def and_(self, a: int, b: int, name: str = "", round_idx: int = -1) -> int:
        return self.add_node(OpType.AND, Domain.FIELD_GF2, [a, b], name=name, round_idx=round_idx)

    def or_(self, a: int, b: int, name: str = "", round_idx: int = -1) -> int:
        return self.add_node(OpType.OR, Domain.FIELD_GF2, [a, b], name=name, round_idx=round_idx)

    def not_(self, a: int, name: str = "", round_idx: int = -1) -> int:
        return self.add_node(OpType.NOT, Domain.FIELD_GF2, [a], name=name, round_idx=round_idx)

    def rotr(self, a: int, n: int, name: str = "", round_idx: int = -1) -> int:
        return self.add_node(OpType.ROTR, Domain.FIELD_GF2, [a], name=name, round_idx=round_idx, shift_imm=n)

    def shr(self, a: int, n: int, name: str = "", round_idx: int = -1) -> int:
        return self.add_node(OpType.SHR, Domain.FIELD_GF2, [a], name=name, round_idx=round_idx, shift_imm=n)

    def sigma0(self, x: int, round_idx: int = -1) -> int:
        r7 = self.rotr(x, 7, round_idx=round_idx)
        r18 = self.rotr(x, 18, round_idx=round_idx)
        s3 = self.shr(x, 3, round_idx=round_idx)
        t = self.xor(r7, r18, round_idx=round_idx)
        return self.xor(t, s3, name=f"sigma0({x})", round_idx=round_idx)

    def sigma1(self, x: int, round_idx: int = -1) -> int:
        r17 = self.rotr(x, 17, round_idx=round_idx)
        r19 = self.rotr(x, 19, round_idx=round_idx)
        s10 = self.shr(x, 10, round_idx=round_idx)
        t = self.xor(r17, r19, round_idx=round_idx)
        return self.xor(t, s10, name=f"sigma1({x})", round_idx=round_idx)

    def Sigma0(self, x: int, round_idx: int = -1) -> int:
        r2 = self.rotr(x, 2, round_idx=round_idx)
        r13 = self.rotr(x, 13, round_idx=round_idx)
        r22 = self.rotr(x, 22, round_idx=round_idx)
        t = self.xor(r2, r13, round_idx=round_idx)
        return self.xor(t, r22, name=f"Sigma0({x})", round_idx=round_idx)

    def Sigma1(self, x: int, round_idx: int = -1) -> int:
        r6 = self.rotr(x, 6, round_idx=round_idx)
        r11 = self.rotr(x, 11, round_idx=round_idx)
        r25 = self.rotr(x, 25, round_idx=round_idx)
        t = self.xor(r6, r11, round_idx=round_idx)
        return self.xor(t, r25, name=f"Sigma1({x})", round_idx=round_idx)

    def Ch(self, x: int, y: int, z: int, round_idx: int = -1) -> int:
        # Ch(x, y, z) = (x & y) ^ (~x & z)
        xy = self.and_(x, y, round_idx=round_idx)
        not_x = self.not_(x, round_idx=round_idx)
        not_x_z = self.and_(not_x, z, round_idx=round_idx)
        return self.xor(xy, not_x_z, name=f"Ch({x},{y},{z})", round_idx=round_idx)

    def Maj(self, x: int, y: int, z: int, round_idx: int = -1) -> int:
        # Maj(x, y, z) = (x & y) ^ (x & z) ^ (y & z)
        xy = self.and_(x, y, round_idx=round_idx)
        xz = self.and_(x, z, round_idx=round_idx)
        yz = self.and_(y, z, round_idx=round_idx)
        t = self.xor(xy, xz, round_idx=round_idx)
        return self.xor(t, yz, name=f"Maj({x},{y},{z})", round_idx=round_idx)

    @classmethod
    def build_sha256(cls, num_rounds: int = 64, include_schedule: bool = True,
                     include_feedforward: bool = True) -> 'SHA6Graph':
        """Constructs canonical SHA-256 computational graph for 1 to 64 rounds."""
        g = cls(f"SHA256_{num_rounds}rounds")

        # 1. State inputs (initial IV or previous midstate)
        state_names = ['a_in', 'b_in', 'c_in', 'd_in', 'e_in', 'f_in', 'g_in', 'h_in']
        state = [g.input_word(name, round_idx=-1) for name in state_names]
        initial_state = list(state)

        # 2. Message schedule inputs W_0 .. W_15
        W = [g.input_word(f"M_{i}", round_idx=-1) for i in range(16)]

        # 3. Message schedule expansion W_16 .. W_{num_rounds-1}
        if include_schedule and num_rounds > 16:
            for t in range(16, num_rounds):
                s0 = g.sigma0(W[t - 15], round_idx=-1)
                s1 = g.sigma1(W[t - 2], round_idx=-1)
                t1 = g.add(W[t - 16], s0, round_idx=-1)
                t2 = g.add(t1, W[t - 7], round_idx=-1)
                wt = g.add(t2, s1, name=f"W_{t}", round_idx=-1)
                W.append(wt)
        elif not include_schedule and num_rounds > 16:
            # If schedule excluded, treat remaining W as direct inputs
            for t in range(16, num_rounds):
                W.append(g.input_word(f"W_{t}", round_idx=-1))

        # 4. Round compressions
        a, b, c, d, e, f, g_val, h = state
        for t in range(num_rounds):
            k_const = g.const_word(K[t], name=f"K_{t}", round_idx=t)
            wt = W[t]

            # T1 = h + Sigma1(e) + Ch(e, f, g) + K[t] + W[t]
            sig1 = g.Sigma1(e, round_idx=t)
            ch = g.Ch(e, f, g_val, round_idx=t)
            t1_1 = g.add(h, sig1, round_idx=t)
            t1_2 = g.add(t1_1, ch, round_idx=t)
            t1_3 = g.add(t1_2, k_const, round_idx=t)
            T1 = g.add(t1_3, wt, name=f"T1_r{t}", round_idx=t)

            # T2 = Sigma0(a) + Maj(a, b, c)
            sig0 = g.Sigma0(a, round_idx=t)
            maj = g.Maj(a, b, c, round_idx=t)
            T2 = g.add(sig0, maj, name=f"T2_r{t}", round_idx=t)

            new_h = g_val
            new_g = f
            new_f = e
            new_e = g.add(d, T1, name=f"e_r{t+1}", round_idx=t)
            new_d = c
            new_c = b
            new_b = a
            new_a = g.add(T1, T2, name=f"a_r{t+1}", round_idx=t)

            a, b, c, d, e, f, g_val, h = new_a, new_b, new_c, new_d, new_e, new_f, new_g, new_h

        # 5. Feed-forward addition
        final_state = [a, b, c, d, e, f, g_val, h]
        if include_feedforward:
            out_state = []
            for i in range(8):
                ff = g.add(initial_state[i], final_state[i], name=f"H_out_{i}", round_idx=num_rounds)
                out_state.append(ff)
            g.outputs = out_state
        else:
            g.outputs = final_state

        return g

    def evaluate(self, env: Dict[str, int]) -> List[int]:
        """Evaluates graph concretely given input mapping name -> 32-bit uint."""
        val_map: Dict[int, int] = {}
        for nid, node in enumerate(self.nodes):
            if node.op == OpType.INPUT:
                if node.name not in env:
                    raise ValueError(f"Missing input value for '{node.name}'")
                val_map[nid] = env[node.name] & 0xFFFFFFFF
            elif node.op == OpType.CONST:
                val_map[nid] = node.val & 0xFFFFFFFF
            elif node.op == OpType.ADD_MOD32:
                arg0 = val_map[node.args[0]]
                arg1 = val_map[node.args[1]]
                val_map[nid] = (arg0 + arg1) & 0xFFFFFFFF
            elif node.op == OpType.XOR:
                arg0 = val_map[node.args[0]]
                arg1 = val_map[node.args[1]]
                val_map[nid] = (arg0 ^ arg1) & 0xFFFFFFFF
            elif node.op == OpType.AND:
                arg0 = val_map[node.args[0]]
                arg1 = val_map[node.args[1]]
                val_map[nid] = (arg0 & arg1) & 0xFFFFFFFF
            elif node.op == OpType.OR:
                arg0 = val_map[node.args[0]]
                arg1 = val_map[node.args[1]]
                val_map[nid] = (arg0 | arg1) & 0xFFFFFFFF
            elif node.op == OpType.NOT:
                arg0 = val_map[node.args[0]]
                val_map[nid] = (~arg0) & 0xFFFFFFFF
            elif node.op == OpType.ROTR:
                arg0 = val_map[node.args[0]]
                n = node.shift_imm
                val_map[nid] = ((arg0 >> n) | (arg0 << (32 - n))) & 0xFFFFFFFF
            elif node.op == OpType.SHR:
                arg0 = val_map[node.args[0]]
                n = node.shift_imm
                val_map[nid] = (arg0 >> n) & 0xFFFFFFFF
            else:
                raise NotImplementedError(f"Unsupported op: {node.op}")

        return [val_map[out_id] for out_id in self.outputs]

    def compute_statistics(self) -> Dict[str, Any]:
        """Calculates deep graph topology statistics."""
        total_nodes = len(self.nodes)
        node_type_counts = {}
        for node in self.nodes:
            op_name = node.op.name
            node_type_counts[op_name] = node_type_counts.get(op_name, 0) + 1

        # Successors and fan-out
        succs: Dict[int, List[int]] = {i: [] for i in range(total_nodes)}
        for i, node in enumerate(self.nodes):
            for parent in node.args:
                succs[parent].append(i)

        fan_in = [len(n.args) for n in self.nodes]
        fan_out = [len(succs[i]) for i in range(total_nodes)]

        # Longest topological path (Depth & Critical Path)
        depths = [0] * total_nodes
        for i, node in enumerate(self.nodes):
            if node.args:
                depths[i] = 1 + max(depths[p] for p in node.args)
            else:
                depths[i] = 0

        max_depth = max(depths) if depths else 0

        # Per-round node counts
        per_round = {}
        for node in self.nodes:
            r = node.round_idx
            per_round[r] = per_round.get(r, 0) + 1

        # Intermediate lifetime (distance between creation and last consumer)
        lifetimes = []
        cross_round_edges = 0
        for i, node in enumerate(self.nodes):
            if succs[i]:
                max_consumer = max(succs[i])
                lifetimes.append(max_consumer - i)
                for s in succs[i]:
                    if self.nodes[s].round_idx != node.round_idx:
                        cross_round_edges += 1

        avg_lifetime = sum(lifetimes) / len(lifetimes) if lifetimes else 0
        max_lifetime = max(lifetimes) if lifetimes else 0

        # Ring vs Field node distribution
        domain_counts = {}
        for node in self.nodes:
            d_name = node.domain.name
            domain_counts[d_name] = domain_counts.get(d_name, 0) + 1

        return {
            "total_nodes": total_nodes,
            "node_type_counts": node_type_counts,
            "domain_counts": domain_counts,
            "max_depth": max_depth,
            "fan_in_stats": {
                "max": max(fan_in) if fan_in else 0,
                "avg": sum(fan_in) / len(fan_in) if fan_in else 0
            },
            "fan_out_stats": {
                "max": max(fan_out) if fan_out else 0,
                "avg": sum(fan_out) / len(fan_out) if fan_out else 0
            },
            "per_round_counts": per_round,
            "avg_lifetime": avg_lifetime,
            "max_lifetime": max_lifetime,
            "cross_round_edges": cross_round_edges,
            "outputs_count": len(self.outputs)
        }
