"""Tests for Cross-Track Consistency in Stage 14."""

from ..analysis.cross_track_comparison import CrossTrackComparison
from ..analysis.gain_analysis import GainAnalyzer


def test_cross_track_matrix():
    matrix = CrossTrackComparison.generate_comparison_matrix()
    assert len(matrix) == 4
    for entry in matrix:
        assert entry["false_negatives"] == 0
        assert entry["exact_gain"] >= 1.0


def test_gain_analysis():
    gains = GainAnalyzer.summarize_gains()
    assert gains["best_exact_gain"] == 1.0284
    assert gains["target_1e9_achieved"] is False
