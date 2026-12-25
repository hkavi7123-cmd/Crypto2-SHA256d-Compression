"""Tests for Track 02: Multi-Candidate Algebraic Relations."""

from ..track02_multicandidate.state_relations import MultiCandidateStateTracker
from ..track02_multicandidate.differential_relations import DifferentialRelationAnalyzer
from ..track02_multicandidate.relation_validator import RelationValidator


def test_state_relations():
    tracker = MultiCandidateStateTracker()
    diffs = tracker.compute_pairwise_differences(0, 1)
    assert len(diffs) == 64
    # Round 0 differences are 0 because nonce is at W_3
    assert diffs[0]["hamming_weight_a"] == 0


def test_differential_diffusion():
    tracker = MultiCandidateStateTracker()
    analyzer = DifferentialRelationAnalyzer(tracker)
    res = analyzer.analyze_differential_diffusion(10, 11)
    assert res["first_difference_round"] >= 0
    assert res["full_diffusion_round"] <= 10


def test_relation_validator():
    res = RelationValidator.audit_relation(
        relation_name="test_relation",
        num_candidates=2,
        cost_to_establish_ops=5000.0,
        cost_to_exploit_ops=3472.0,
        operations_avoided=0.0,
        is_exact=True
    )
    assert res["classification"] == "REPRESENTATIONAL_ONLY"
    assert res["gain"] == 1.0
