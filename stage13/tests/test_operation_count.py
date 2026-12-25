"""Tests for Canonical Operation Accounting."""

import unittest
from stage13.src.metrics.operation_counter import ExactOpCounter
from stage13.src.baseline.baseline_sha256d import (
    C_STAGE10_VALIDATED, BaselineCostAccountant
)


class TestOperationCount(unittest.TestCase):

    def test_baseline_accounting(self):
        c1 = BaselineCostAccountant.get_baseline_ops(1)
        self.assertEqual(c1, C_STAGE10_VALIDATED)
        self.assertEqual(c1, 3472)

        c10 = BaselineCostAccountant.get_baseline_ops(10)
        self.assertEqual(c10, 34720)

    def test_speedup_computation(self):
        g = BaselineCostAccountant.compute_speedup(3472, 1)
        self.assertAlmostEqual(g, 1.0)

        # Half operations -> 2x speedup
        g2 = BaselineCostAccountant.compute_speedup(1736, 1)
        self.assertAlmostEqual(g2, 2.0)

    def test_op_counter_dataclass(self):
        cnt = ExactOpCounter(xor_ops=100, add_ops=200)
        self.assertEqual(cnt.total(), 300)
        cnt.rot_ops = 50
        self.assertEqual(cnt.total(), 350)


if __name__ == '__main__':
    unittest.main()
