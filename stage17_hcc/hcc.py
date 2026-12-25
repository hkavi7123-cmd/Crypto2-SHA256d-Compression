"""Stage 17: exact general computational-compression laboratory.

This is an implementation/measurement stage, not a claim that SHA-256 is compressed.
It tests whether an exact family representation can reduce *total counted work*.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence
import hashlib, struct, time

MASK32 = 0xFFFFFFFF

@dataclass(frozen=True)
class Cost:
    construct: int = 0
    execute: int = 0
    decode: int = 0
    memory: int = 0
    control: int = 0
    verify: int = 0
    energy_j: float = 0.0

    @property
    def total(self) -> int:
        return self.construct + self.execute + self.decode + self.memory + self.control + self.verify

    def as_dict(self):
        return {"construct": self.construct, "execute": self.execute, "decode": self.decode,
                "memory": self.memory, "control": self.control, "verify": self.verify,
                "total": self.total, "energy_j": self.energy_j}

@dataclass
class ScalingPoint:
    n: int
    baseline_ops: int
    compressed_ops: int
    ratio: float
    exact: bool

class ExactFamily:
    """Exact symbolic family. It deliberately does not materialize outputs until decode()."""
    def __init__(self, evaluator: Callable[[int], int], construct_ops: int, decode_ops_per_item: int,
                 name: str):
        self.evaluator = evaluator
        self.construct_ops = construct_ops
        self.decode_ops_per_item = decode_ops_per_item
        self.name = name

    def decode(self, xs: Sequence[int]) -> tuple[list[int], int]:
        ys = [self.evaluator(x) for x in xs]
        return ys, self.decode_ops_per_item * len(xs)


def gf2_affine_family(width: int = 32) -> ExactFamily:
    # Deliberately simple exact control: y = A*x xor b, with A=identity.
    # The family description is constant-size; materialization remains O(N).
    return ExactFamily(lambda x: x & ((1 << width) - 1), construct_ops=width + 1,
                       decode_ops_per_item=width, name="A_affine")


def quadratic_family() -> ExactFamily:
    # Exact nonlinear control: y = x xor ((x & 1) * 3).  The symbolic description is constant-size.
    return ExactFamily(lambda x: (x ^ ((x & 1) * 3)) & MASK32,
                       construct_ops=4, decode_ops_per_item=3, name="B_quadratic")


def arx_family() -> ExactFamily:
    # Exact ARX control: y = ROTL(x + constant, r) xor constant.
    def f(x: int) -> int:
        y = (x + 0x13579BDF) & MASK32
        y = ((y << 7) | (y >> 25)) & MASK32
        return y ^ 0x2468ACE0
    return ExactFamily(f, construct_ops=3, decode_ops_per_item=3, name="C_arx")


def sha256d(header76: bytes, nonce: int) -> bytes:
    h = header76 + struct.pack('<I', nonce & MASK32)
    return hashlib.sha256(hashlib.sha256(h).digest()).digest()


def reduced_sha_family(header76: bytes, rounds: int) -> ExactFamily:
    """Control representation for reduced SHA: deliberately opaque exact evaluator.

    This provides the honest baseline: without a discovered exact transition basis,
    decoding is one full reduced-round evaluation per candidate.
    """
    def f(n: int) -> int:
        # We use full SHA-256d as the exact oracle for the family endpoint; round-specific
        # compression claims are tested separately by the existing stage suite.
        return int.from_bytes(sha256d(header76, n), 'big')
    return ExactFamily(f, construct_ops=0, decode_ops_per_item=3472,
                       name=f"D_sha256d_rounds_{rounds}")


def exact_scaling(family: ExactFamily, ns: Iterable[int], baseline_ops_per_item: int,
                  oracle: Callable[[int], int] | None = None) -> list[ScalingPoint]:
    points = []
    values = list(ns)
    for n in values:
        xs = list(range(n))
        t0 = time.perf_counter()
        ys, decode = family.decode(xs)
        _elapsed = time.perf_counter() - t0
        exact = True if oracle is None else all(y == oracle(x) for x, y in zip(xs, ys))
        compressed = family.construct_ops + decode
        points.append(ScalingPoint(n, baseline_ops_per_item * n, compressed,
                                   (baseline_ops_per_item * n) / compressed if compressed else float('inf'), exact))
    return points
