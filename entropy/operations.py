"""Controlled atomic operation vocabulary for ENTROPY-IR."""

from enum import Enum
from typing import Set


class OpType(str, Enum):
    # Integer Arithmetic
    ADD = "ADD"
    SUB = "SUB"
    MUL = "MUL"
    DIV = "DIV"
    MOD = "MOD"
    NEG = "NEG"

    # Bitwise Logic
    XOR = "XOR"
    AND = "AND"
    OR = "OR"
    NOT = "NOT"

    # Bit Manipulation / Shift / Rotate
    SHIFT_LEFT = "SHIFT_LEFT"
    SHIFT_RIGHT = "SHIFT_RIGHT"
    ROTATE_LEFT = "ROTATE_LEFT"
    ROTATE_RIGHT = "ROTATE_RIGHT"

    # Comparison
    EQ = "EQ"
    NEQ = "NEQ"
    LT = "LT"
    LTE = "LTE"
    GT = "GT"
    GTE = "GTE"

    # Memory Operations
    LOAD = "LOAD"
    STORE = "STORE"
    ALLOCA = "ALLOCA"

    # Floating Point
    FLOAT_ADD = "FLOAT_ADD"
    FLOAT_SUB = "FLOAT_SUB"
    FLOAT_MUL = "FLOAT_MUL"
    FLOAT_DIV = "FLOAT_DIV"
    FLOAT_FMA = "FLOAT_FMA"

    # Control Flow & Special
    BRANCH = "BRANCH"
    CALL = "CALL"
    CONSTANT = "CONSTANT"
    INPUT = "INPUT"
    OUTPUT = "OUTPUT"
    CUSTOM = "CUSTOM"


COMMUTATIVE_OPERATIONS: Set[OpType] = {
    OpType.ADD,
    OpType.MUL,
    OpType.XOR,
    OpType.AND,
    OpType.OR,
    OpType.EQ,
    OpType.NEQ,
    OpType.FLOAT_ADD,
    OpType.FLOAT_MUL,
}

NON_COMMUTATIVE_OPERATIONS: Set[OpType] = {
    OpType.SUB,
    OpType.DIV,
    OpType.MOD,
    OpType.SHIFT_LEFT,
    OpType.SHIFT_RIGHT,
    OpType.ROTATE_LEFT,
    OpType.ROTATE_RIGHT,
    OpType.LT,
    OpType.LTE,
    OpType.GT,
    OpType.GTE,
    OpType.LOAD,
    OpType.STORE,
    OpType.ALLOCA,
    OpType.FLOAT_SUB,
    OpType.FLOAT_DIV,
    OpType.BRANCH,
    OpType.CALL,
}


def is_commutative(op: OpType) -> bool:
    """Returns True if the operation is algebraically commutative."""
    return op in COMMUTATIVE_OPERATIONS


def get_default_canonical_cost(op: OpType) -> int:
    """Returns the default logical operation count for the atomic operator."""
    if op in {OpType.CONSTANT, OpType.INPUT, OpType.OUTPUT}:
        return 0
    if op in {OpType.FLOAT_FMA}:
        return 2
    if op in {OpType.FLOAT_DIV, OpType.DIV, OpType.MOD}:
        return 4
    return 1
