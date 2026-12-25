"""Tests for Partial Evaluation and Block Specialization."""

import unittest
from stage13.src.partial_eval.partial_sha256 import PartialEvaluationEngine
from stage13.src.partial_eval.interval_specializer import IntervalSpecializer
from stage13.src.baseline.baseline_sha256d import (
    GENESIS_HEADER_76, sha256d_reference
)


class TestPartialEvaluation(unittest.TestCase):

    def setUp(self):
        self.engine = PartialEvaluationEngine(GENESIS_HEADER_76)
        self.specializer = IntervalSpecializer(GENESIS_HEADER_76)

    def test_specialized_evaluation_exactness(self):
        n0 = 1000
        k = 4
        F_spec, meta = self.engine.create_block_specializer(n0, k)
        self.assertEqual(meta["block_size"], 16)

        for x in range(16):
            concrete_nonce = n0 + x
            full_hdr = GENESIS_HEADER_76 + concrete_nonce.to_bytes(4, 'little')
            ref = sha256d_reference(full_hdr)
            spec = F_spec(x)
            self.assertEqual(spec, ref, f"Mismatch at offset x={x} (nonce={concrete_nonce})")

    def test_interval_specializer_verification(self):
        res = self.specializer.evaluate_block(n0=0, k=4)
        self.assertTrue(res["verification_passed"])
        self.assertEqual(res["false_positives"], 0)
        self.assertEqual(res["false_negatives"], 0)
        self.assertGreater(res["gain"], 1.0)


if __name__ == '__main__':
    unittest.main()
