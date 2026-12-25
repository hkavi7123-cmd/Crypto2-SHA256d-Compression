"""Deterministic semantic signatures for ENTROPY-IR."""

from typing import List, Tuple, Any, Optional
import hashlib
import json

from entropy.operations import OpType, is_commutative
from entropy.values import Value


def compute_semantic_signature(
    op: OpType,
    inputs: List[Value],
    constants: List[Any],
    data_type: str = "UINT32",
    bit_width: int = 32,
    extra_constraints: Optional[List[str]] = None
) -> str:
    """Computes a deterministic canonical semantic signature sigma(v).

    If the operation is commutative, input operand identifiers are sorted
    canonically to ensure algebraic commutativity equivalence.
    """
    # Extract operand identifiers / values
    input_keys = [v.val_id for v in inputs]
    if is_commutative(op) and len(input_keys) == 2:
        input_keys = sorted(input_keys)

    const_keys = [str(c) for c in constants]
    extra = sorted(extra_constraints or [])

    sig_payload = {
        "op": op.value,
        "inputs": input_keys,
        "constants": const_keys,
        "type": data_type,
        "width": bit_width,
        "constraints": extra
    }

    serialized = json.dumps(sig_payload, sort_keys=True)
    digest = hashlib.sha256(serialized.encode('utf-8')).hexdigest()[:16]
    return f"SIG.{op.value}.{digest}"
