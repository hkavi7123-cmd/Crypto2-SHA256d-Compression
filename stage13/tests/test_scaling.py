"""Tests for Scaling Analysis and Asymptotic Limits."""

import unittest
from stage13.src.metrics.scaling_analysis import ScalingAnalyzer


class TestScaling(unittest.TestCase):

    def test_affine_fit(self):
        n_vals = [10, 20, 30, 40]
        # C(N) = 100 + 3000 * N
        costs = [100 + 3000 * n for n in n_vals]
        fit = ScalingAnalyzer.fit_affine_cost_model(n_vals, costs)

        self.assertAlmostEqual(fit["C_setup"], 100.0, places=2)
        self.assertAlmostEqual(fit["C_marginal"], 3000.0, places=2)
        self.assertAlmostEqual(fit["asymptotic_gain"], 3472.0 / 3000.0, places=4)

    def test_1e9_feasibility_check(self):
        # With C_marginal = 3390 ops, reaching 10^9x must be rejected
        res = ScalingAnalyzer.assess_1e9_feasibility(3390.0)
        self.assertFalse(res["can_reach_1e9"])
        self.assertEqual(res["verdict"], "PROVABLY_OBSTRUCTED")
        self.assertGreater(res["gap_factor"], 1e8)

        # Hypothetical C_marginal <= 3.472e-6 should pass
        res_hypothetical = ScalingAnalyzer.assess_1e9_feasibility(3.0e-6)
        self.assertTrue(res_hypothetical["can_reach_1e9"])
        self.assertEqual(res_hypothetical["verdict"], "FEASIBLE")


if __name__ == '__main__':
    unittest.main()
