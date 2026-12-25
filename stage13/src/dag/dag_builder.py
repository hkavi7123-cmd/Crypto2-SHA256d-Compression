"""Stage 13: Exact SHA-256d Computation DAG Builder.

Constructs computation DAGs for single and multiple sequential nonce candidates.
Accurately models message schedule expansion, compression rounds, and dual-hash pipeline.
"""

from typing import List, Tuple, Dict, Any, Optional
import struct
from .dag_node import OpType
from .computation_dag import ComputationDAG
from ..baseline.baseline_sha256d import (
    K_CONSTANTS, H_INIT, GENESIS_HEADER_76, compute_midstate, nonce_to_w3
)


class SHA256DAGBuilder:
    """Builds DAG representations of SHA-256d for given header prefix and nonce(s)."""

    def __init__(self, header_76: bytes = GENESIS_HEADER_76):
        assert len(header_76) == 76, "Header prefix must be 76 bytes"
        self.header_76 = header_76
        # Precompute midstate after Block 0
        self.midstate = compute_midstate(header_76[:64])
        self.tail_12 = header_76[64:76]

    def _build_sigma0(self, dag: ComputationDAG, x_id: int) -> int:
        r7 = dag.add_node(OpType.ROTR, (x_id,), aux=7)
        r18 = dag.add_node(OpType.ROTR, (x_id,), aux=18)
        s3 = dag.add_node(OpType.SHR, (x_id,), aux=3)
        xor1 = dag.add_node(OpType.XOR, (r7, r18))
        return dag.add_node(OpType.XOR, (xor1, s3))

    def _build_sigma1(self, dag: ComputationDAG, x_id: int) -> int:
        r17 = dag.add_node(OpType.ROTR, (x_id,), aux=17)
        r19 = dag.add_node(OpType.ROTR, (x_id,), aux=19)
        s10 = dag.add_node(OpType.SHR, (x_id,), aux=10)
        xor1 = dag.add_node(OpType.XOR, (r17, r19))
        return dag.add_node(OpType.XOR, (xor1, s10))

    def _build_Sigma0(self, dag: ComputationDAG, x_id: int) -> int:
        r2 = dag.add_node(OpType.ROTR, (x_id,), aux=2)
        r13 = dag.add_node(OpType.ROTR, (x_id,), aux=13)
        r22 = dag.add_node(OpType.ROTR, (x_id,), aux=22)
        xor1 = dag.add_node(OpType.XOR, (r2, r13))
        return dag.add_node(OpType.XOR, (xor1, r22))

    def _build_Sigma1(self, dag: ComputationDAG, x_id: int) -> int:
        r6 = dag.add_node(OpType.ROTR, (x_id,), aux=6)
        r11 = dag.add_node(OpType.ROTR, (x_id,), aux=11)
        r25 = dag.add_node(OpType.ROTR, (x_id,), aux=25)
        xor1 = dag.add_node(OpType.XOR, (r6, r11))
        return dag.add_node(OpType.XOR, (xor1, r25))

    def _build_block1(self, dag: ComputationDAG, nonce_node_id: int) -> List[int]:
        """Builds Block 1 computation starting from midstate and W3=nonce."""
        # Unpack header tail (12 bytes = 3 words: W0, W1, W2)
        tail_words = struct.unpack('>3I', self.tail_12)
        W: List[int] = [
            dag.get_or_create_const(tail_words[0]),
            dag.get_or_create_const(tail_words[1]),
            dag.get_or_create_const(tail_words[2]),
            nonce_node_id,                         # W3: Nonce
            dag.get_or_create_const(0x80000000),   # W4: Padding bit
            dag.get_or_create_const(0),            # W5
            dag.get_or_create_const(0),            # W6
            dag.get_or_create_const(0),            # W7
            dag.get_or_create_const(0),            # W8
            dag.get_or_create_const(0),            # W9
            dag.get_or_create_const(0),            # W10
            dag.get_or_create_const(0),            # W11
            dag.get_or_create_const(0),            # W12
            dag.get_or_create_const(0),            # W13
            dag.get_or_create_const(0),            # W14
            dag.get_or_create_const(0x00000280),   # W15: Length = 640 bits
        ]

        # Schedule expansion W16..W63
        for t in range(16, 64):
            s1 = self._build_sigma1(dag, W[t - 2])
            s0 = self._build_sigma0(dag, W[t - 15])
            add1 = dag.add_node(OpType.ADD, (s1, W[t - 7]))
            add2 = dag.add_node(OpType.ADD, (add1, s0))
            w_t = dag.add_node(OpType.ADD, (add2, W[t - 16]))
            W.append(w_t)

        # Compression starting from midstate
        state = [dag.get_or_create_const(v) for v in self.midstate]
        a, b, c, d, e, f, g, h = state

        for t in range(64):
            k_node = dag.get_or_create_const(K_CONSTANTS[t])
            s1_e = self._build_Sigma1(dag, e)
            ch_efg = dag.add_node(OpType.CH, (e, f, g))
            t1_a = dag.add_node(OpType.ADD, (h, s1_e))
            t1_b = dag.add_node(OpType.ADD, (t1_a, ch_efg))
            t1_c = dag.add_node(OpType.ADD, (t1_b, k_node))
            T1 = dag.add_node(OpType.ADD, (t1_c, W[t]))

            s0_a = self._build_Sigma0(dag, a)
            maj_abc = dag.add_node(OpType.MAJ, (a, b, c))
            T2 = dag.add_node(OpType.ADD, (s0_a, maj_abc))

            h, g, f = g, f, e
            e = dag.add_node(OpType.ADD, (d, T1))
            d, c, b = c, b, a
            a = dag.add_node(OpType.ADD, (T1, T2))

        # Feedforward
        out = [
            dag.add_node(OpType.ADD, (state[0], a)),
            dag.add_node(OpType.ADD, (state[1], b)),
            dag.add_node(OpType.ADD, (state[2], c)),
            dag.add_node(OpType.ADD, (state[3], d)),
            dag.add_node(OpType.ADD, (state[4], e)),
            dag.add_node(OpType.ADD, (state[5], f)),
            dag.add_node(OpType.ADD, (state[6], g)),
            dag.add_node(OpType.ADD, (state[7], h)),
        ]
        return out

    def _build_hash2(self, dag: ComputationDAG, h1_words: List[int]) -> List[int]:
        """Builds Hash 2 computation from 256-bit digest of Block 1."""
        W: List[int] = list(h1_words) + [
            dag.get_or_create_const(0x80000000),   # W8
            dag.get_or_create_const(0),            # W9
            dag.get_or_create_const(0),            # W10
            dag.get_or_create_const(0),            # W11
            dag.get_or_create_const(0),            # W12
            dag.get_or_create_const(0),            # W13
            dag.get_or_create_const(0),            # W14
            dag.get_or_create_const(0x00000100),   # W15: Length = 256 bits
        ]

        # Schedule expansion W16..W63
        for t in range(16, 64):
            s1 = self._build_sigma1(dag, W[t - 2])
            s0 = self._build_sigma0(dag, W[t - 15])
            add1 = dag.add_node(OpType.ADD, (s1, W[t - 7]))
            add2 = dag.add_node(OpType.ADD, (add1, s0))
            w_t = dag.add_node(OpType.ADD, (add2, W[t - 16]))
            W.append(w_t)

        state = [dag.get_or_create_const(v) for v in H_INIT]
        a, b, c, d, e, f, g, h = state

        for t in range(64):
            k_node = dag.get_or_create_const(K_CONSTANTS[t])
            s1_e = self._build_Sigma1(dag, e)
            ch_efg = dag.add_node(OpType.CH, (e, f, g))
            t1_a = dag.add_node(OpType.ADD, (h, s1_e))
            t1_b = dag.add_node(OpType.ADD, (t1_a, ch_efg))
            t1_c = dag.add_node(OpType.ADD, (t1_b, k_node))
            T1 = dag.add_node(OpType.ADD, (t1_c, W[t]))

            s0_a = self._build_Sigma0(dag, a)
            maj_abc = dag.add_node(OpType.MAJ, (a, b, c))
            T2 = dag.add_node(OpType.ADD, (s0_a, maj_abc))

            h, g, f = g, f, e
            e = dag.add_node(OpType.ADD, (d, T1))
            d, c, b = c, b, a
            a = dag.add_node(OpType.ADD, (T1, T2))

        out = [
            dag.add_node(OpType.ADD, (state[0], a)),
            dag.add_node(OpType.ADD, (state[1], b)),
            dag.add_node(OpType.ADD, (state[2], c)),
            dag.add_node(OpType.ADD, (state[3], d)),
            dag.add_node(OpType.ADD, (state[4], e)),
            dag.add_node(OpType.ADD, (state[5], f)),
            dag.add_node(OpType.ADD, (state[6], g)),
            dag.add_node(OpType.ADD, (state[7], h)),
        ]
        return out

    def build_multi_nonce_dag(self, nonces: List[int]) -> ComputationDAG:
        """Constructs the combined computation DAG for a batch of nonces."""
        dag = ComputationDAG()
        for nonce in nonces:
            # Create input or constant node for nonce
            nonce_node = dag.get_or_create_const(nonce_to_w3(nonce))
            h1 = self._build_block1(dag, nonce_node)
            h2 = self._build_hash2(dag, h1)
            # Register digest words as outputs
            for w in h2:
                dag.register_output(w)
        return dag
