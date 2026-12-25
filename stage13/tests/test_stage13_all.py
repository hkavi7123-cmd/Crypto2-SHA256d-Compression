"""Stage 13: Unified Test Suite Aggregator."""

import unittest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from stage13.tests.test_nonce_sequence import TestNonceSequence
from stage13.tests.test_dag_correctness import TestDAGCorrectness
from stage13.tests.test_dag_equivalence import TestDAGEquivalence
from stage13.tests.test_partial_eval import TestPartialEvaluation
from stage13.tests.test_bitslice import TestBitslice
from stage13.tests.test_operation_count import TestOperationCount
from stage13.tests.test_scaling import TestScaling
from stage13.tests.test_oracle_regression import TestOracleRegression


def suite():
    loader = unittest.defaultTestLoader
    s = unittest.TestSuite()
    s.addTests(loader.loadTestsFromTestCase(TestNonceSequence))
    s.addTests(loader.loadTestsFromTestCase(TestDAGCorrectness))
    s.addTests(loader.loadTestsFromTestCase(TestDAGEquivalence))
    s.addTests(loader.loadTestsFromTestCase(TestPartialEvaluation))
    s.addTests(loader.loadTestsFromTestCase(TestBitslice))
    s.addTests(loader.loadTestsFromTestCase(TestOperationCount))
    s.addTests(loader.loadTestsFromTestCase(TestScaling))
    s.addTests(loader.loadTestsFromTestCase(TestOracleRegression))
    return s


if __name__ == '__main__':
    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite())
