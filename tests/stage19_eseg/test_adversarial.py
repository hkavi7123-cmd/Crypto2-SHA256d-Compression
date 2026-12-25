"""Tests for Stage 19 ESEG Adversarial Inputs and Anti-Cheat Verification.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from stage19_eseg.validation import (
    validate_exactness_against_oracle,
    verify_anti_cheat_rules,
    ADVERSARIAL_NONCES
)
from stage19_eseg.execution import ESEGCostLedger


def test_adversarial_vectors_against_canonical_oracle():
    res = validate_exactness_against_oracle(ADVERSARIAL_NONCES)
    assert res["exactness_verified"] is True
    assert res["output_mismatches"] == 0
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0


def test_anti_cheat_ledger_integrity():
    ledger = ESEGCostLedger(
        discovery_ops=10,
        construction_ops=50,
        shared_execution_ops=200,
        reconstruction_ops=100,
        verification_ops=20
    )
    res = verify_anti_cheat_rules(ledger.to_dict())
    assert res["all_passed"] is True
