"""Tests for Computation DAG Equivalence with SHA-256d Reference Oracle."""

import unittest
import struct
from stage13.src.dag.dag_builder import SHA256DAGBuilder
from stage13.src.baseline.baseline_sha256d import (
    GENESIS_HEADER_76, sha256d_reference, pow_predicate_reference
)


class TestDAGEquivalence(unittest.TestCase):

    def setUp(self):
        self.builder = SHA256DAGBuilder(GENESIS_HEADER_76)

    def test_single_candidate_dag_evaluation(self):
        nonces = [0, 1, 42]
        target_mid = 1 << 255

        for nonce in nonces:
            dag = self.builder.build_multi_nonce_dag([nonce])
            vals = dag.evaluate({})
            out_words = [vals[out_id] for out_id in dag.output_nodes]
            digest_dag = struct.pack('>8I', *out_words)

            full_hdr = GENESIS_HEADER_76 + nonce.to_bytes(4, 'little')
            digest_ref = sha256d_reference(full_hdr)

            self.assertEqual(digest_dag, digest_ref, f"DAG digest mismatch at nonce {nonce}")

            pred_dag = int.from_bytes(digest_dag, 'little') <= target_mid
            pred_ref = pow_predicate_reference(full_hdr, target_mid)
            self.assertEqual(pred_dag, pred_ref, f"PoW predicate mismatch at nonce {nonce}")

    def test_multi_nonce_dag_evaluation(self):
        batch = [100, 101, 102, 103]
        dag = self.builder.build_multi_nonce_dag(batch)
        vals = dag.evaluate({})

        for idx, nonce in enumerate(batch):
            out_ids = dag.output_nodes[idx * 8: (idx + 1) * 8]
            out_words = [vals[oid] for oid in out_ids]
            digest_dag = struct.pack('>8I', *out_words)

            full_hdr = GENESIS_HEADER_76 + nonce.to_bytes(4, 'little')
            digest_ref = sha256d_reference(full_hdr)
            self.assertEqual(digest_dag, digest_ref)


if __name__ == '__main__':
    unittest.main()
