"""Unit tests for Cost Ledger and Set-Union Accounting."""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from entropy.ledger import MultiResourceCostLedger
from entropy.work_quantum import WorkQuantum
from entropy.values import Value
from entropy.operations import OpType
from entropy.resources import ResourceType, ResourceVector


def test_multi_resource_ledger_and_set_union():
    ledger = MultiResourceCostLedger()
    v1 = Value("V1", "UINT32", 32, 10)
    v2 = Value("V2", "UINT32", 32, 20)

    wq1 = WorkQuantum("WQ1", [v1, v2], OpType.ADD, Value("V3", "UINT32", 32, 30))
    is_new = ledger.record_quantum(wq1, ResourceVector(alu=1.0))
    assert is_new is True

    # Same WQ signature again
    wq2 = WorkQuantum("WQ2", [v1, v2], OpType.ADD, Value("V4", "UINT32", 32, 30))
    ledger.known_signatures.add(wq1.signature)
    is_new2 = ledger.record_quantum(wq2, ResourceVector(alu=1.0))
    assert is_new2 is False

    acct = ledger.compute_set_union_accounting()
    assert acct["overlap_count"] == 1
    assert acct["genuinely_new_count"] == 0
    assert ledger.resource_totals.alu == 2.0
