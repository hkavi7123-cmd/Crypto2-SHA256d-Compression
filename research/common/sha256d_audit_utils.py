"""Shared instrumented SHA-256d, operation accounting, stats, and hardware probe utilities.

Provides:
1. OpCounter: exact dynamic counting of 32-bit primitive operations
   (add32, xor, and, or, not, shr, rotr).
2. Exact SHA-256d implementations for:
   - Canonical FIPS 180-4 (Chunk 2 + Pass 2, given midstate)
   - Stage 57/61/64 cumulative factorization (strictly counted)
   - Stage 70 Boolean-minimized engine using Ch(e,f,g) = g ^ (e & (f ^ g)) (3 ops)
     and Maj(a,b,c) = (a & b) ^ (c & (a ^ b)) (4 ops), plus header/IV-constant Ch.
3. Independent hashlib double-SHA-256 oracle and Bitcoin block header helpers.
4. Statistical helpers (summary stats, Clopper-Pearson/exact binomial upper bound, Wilson CI).
5. Honest hardware/sensor capability probe.
"""

from __future__ import annotations

import hashlib
import math
import os
import platform
import statistics
import struct
import time
from dataclasses import dataclass, field
from typing import Any

from research.stage44.sha256_engine import IV, K, prepare_midstate
from research.stage62.stage62_early_rounds import BATCH_SIZES, SIX_REAL_HEADERS_HEX

MASK32 = 0xFFFFFFFF

HEADER_LABELS = [
    "Genesis (Block 0)",
    "Block 1",
    "Block 2",
    "Block 3",
    "Block 4",
    "Block 170",
]


@dataclass
class OpCounter:
    """Dynamic counter for 32-bit primitive arithmetic/Boolean operations."""

    add32: int = 0
    xor: int = 0
    and_: int = 0
    or_: int = 0
    not_: int = 0
    shr: int = 0
    rotr: int = 0

    def reset(self) -> None:
        self.add32 = 0
        self.xor = 0
        self.and_ = 0
        self.or_ = 0
        self.not_ = 0
        self.shr = 0
        self.rotr = 0

    @property
    def total(self) -> int:
        return (
            self.add32
            + self.xor
            + self.and_
            + self.or_
            + self.not_
            + self.shr
            + self.rotr
        )

    def as_dict(self) -> dict[str, int]:
        return {
            "add32": self.add32,
            "xor": self.xor,
            "and": self.and_,
            "or": self.or_,
            "not": self.not_,
            "shr": self.shr,
            "rotr": self.rotr,
            "total": self.total,
        }

    # Primitive operations
    def f_add(self, a: int, b: int) -> int:
        self.add32 += 1
        return (a + b) & MASK32

    def f_xor(self, a: int, b: int) -> int:
        self.xor += 1
        return (a ^ b) & MASK32

    def f_and(self, a: int, b: int) -> int:
        self.and_ += 1
        return (a & b) & MASK32

    def f_or(self, a: int, b: int) -> int:
        self.or_ += 1
        return (a | b) & MASK32

    def f_not(self, a: int) -> int:
        self.not_ += 1
        return (~a) & MASK32

    def f_shr(self, x: int, n: int) -> int:
        self.shr += 1
        return (x & MASK32) >> n

    def f_rotr(self, x: int, n: int) -> int:
        self.rotr += 1
        x &= MASK32
        return ((x >> n) | (x << (32 - n))) & MASK32

    # Composite SHA-256 functions
    def f_sigma0(self, x: int) -> int:
        return self.f_xor(self.f_xor(self.f_rotr(x, 7), self.f_rotr(x, 18)), self.f_shr(x, 3))

    def f_sigma1(self, x: int) -> int:
        return self.f_xor(self.f_xor(self.f_rotr(x, 17), self.f_rotr(x, 19)), self.f_shr(x, 10))

    def f_Sigma0(self, x: int) -> int:
        return self.f_xor(self.f_xor(self.f_rotr(x, 2), self.f_rotr(x, 13)), self.f_rotr(x, 22))

    def f_Sigma1(self, x: int) -> int:
        return self.f_xor(self.f_xor(self.f_rotr(x, 6), self.f_rotr(x, 11)), self.f_rotr(x, 25))

    def f_ch_std(self, e: int, f: int, g: int) -> int:
        # 4 ops: 2 and, 1 not, 1 xor
        return self.f_xor(self.f_and(e, f), self.f_and(self.f_not(e), g))

    def f_ch_min(self, e: int, f: int, g: int) -> int:
        # 3 ops: g ^ (e & (f ^ g))
        return self.f_xor(g, self.f_and(e, self.f_xor(f, g)))

    def f_maj_std(self, a: int, b: int, c: int) -> int:
        # 5 ops: 3 and, 2 xor
        return self.f_xor(self.f_xor(self.f_and(a, b), self.f_and(a, c)), self.f_and(b, c))

    def f_maj_min(self, a: int, b: int, c: int) -> int:
        # 4 ops: (a & b) ^ (c & (a ^ b))
        return self.f_xor(self.f_and(a, b), self.f_and(c, self.f_xor(a, b)))


def _rotr(x: int, n: int) -> int:
    x &= MASK32
    return ((x >> n) | (x << (32 - n))) & MASK32


def _s0(x: int) -> int:
    return _rotr(x, 7) ^ _rotr(x, 18) ^ ((x & MASK32) >> 3)


def _s1(x: int) -> int:
    return _rotr(x, 17) ^ _rotr(x, 19) ^ ((x & MASK32) >> 10)


def _S0(x: int) -> int:
    return _rotr(x, 2) ^ _rotr(x, 13) ^ _rotr(x, 22)


def _S1(x: int) -> int:
    return _rotr(x, 6) ^ _rotr(x, 11) ^ _rotr(x, 25)


def hashlib_sha256d(data: bytes) -> bytes:
    """Independent C/OpenSSL double-SHA-256 reference."""
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()


def hashlib_sha256(data: bytes) -> bytes:
    """Independent C/OpenSSL single SHA-256 reference."""
    return hashlib.sha256(data).digest()


def bits_to_target(nbits: int) -> int:
    exp = (nbits >> 24) & 0xFF
    mant = nbits & 0x00FFFFFF
    if mant & 0x00800000:
        mant &= 0x007FFFFF
        return -(mant * (1 << (8 * (exp - 3)))) if exp >= 3 else -(mant >> (8 * (3 - exp)))
    if exp <= 3:
        return mant >> (8 * (3 - exp))
    return mant * (1 << (8 * (exp - 3)))


def load_real_headers() -> list[dict[str, Any]]:
    headers = []
    for idx, hx in enumerate(SIX_REAL_HEADERS_HEX):
        raw = bytes.fromhex(hx)
        nbits = int.from_bytes(raw[72:76], "little")
        headers.append(
            {
                "index": idx,
                "label": HEADER_LABELS[idx],
                "header80_hex": hx,
                "header76_hex": raw[:76].hex(),
                "header80": raw,
                "header76": raw[:76],
                "nonce": int.from_bytes(raw[76:80], "little"),
                "nbits": nbits,
                "target_int": bits_to_target(nbits),
            }
        )
    return headers


# Global precomputed padding constants (one-time compile-time)
_P1_S0_W4 = _s0(0x80000000)
_P1_S0_W15 = _s0(0x00000280)
_P1_S1_W15 = _s1(0x00000280)
_KW_P1 = [(K[r] + (0x80000000 if r == 4 else (0x00000280 if r == 15 else 0))) & MASK32 for r in range(16)]

_P2_S1_W15 = _s1(0x00000100)
_P2_S0_W8 = _s0(0x80000000)
_P2_S0_W15 = _s0(0x00000100)
_KW_P2 = [(K[r] + (0x80000000 if r == 8 else (0x00000100 if r == 15 else 0))) & MASK32 for r in range(16)]

_h0, _h1, _h2, _h3, _h4, _h5, _h6, _h7 = IV
_K_P2R0 = (_h7 + _S1(_h4) + ((_h4 & _h5) ^ ((~_h4 & MASK32) & _h6)) + K[0]) & MASK32
_T2_P2R0 = (_S0(_h0) + ((_h0 & _h1) ^ (_h0 & _h2) ^ (_h1 & _h2))) & MASK32
_K_P2R1 = (_h6 + K[1]) & MASK32
_B1_XOR_C1 = _h0 ^ _h1
_B1_AND_C1 = _h0 & _h1
_F1_XOR_G1 = _h4 ^ _h5
_K_P2R2 = (_h5 + K[2]) & MASK32
_K_P2R3 = (_h4 + K[3]) & MASK32


def canonical_sha256d_instrumented(
    header76: bytes, wire_nonce: int, midstate: list[int] | None = None
) -> tuple[bytes, dict[str, Any]]:
    """Canonical Chunk 2 + Pass 2 SHA-256d with exact dynamic primitive op counting."""
    if midstate is None:
        midstate = prepare_midstate(header76)
    nonce_be = int.from_bytes(wire_nonce.to_bytes(4, "little"), "big")
    w0 = int.from_bytes(header76[64:68], "big")
    w1 = int.from_bytes(header76[68:72], "big")
    w2 = int.from_bytes(header76[72:76], "big")

    c_p1s = OpCounter()
    c_p1r = OpCounter()
    c_p2s = OpCounter()
    c_p2r = OpCounter()

    # Pass 1 Chunk 2 schedule
    W = [0] * 64
    W[0], W[1], W[2], W[3], W[4], W[15] = w0, w1, w2, nonce_be, 0x80000000, 0x00000280
    for i in range(16, 64):
        W[i] = c_p1s.f_add(
            c_p1s.f_add(c_p1s.f_add(c_p1s.f_sigma1(W[i - 2]), W[i - 7]), c_p1s.f_sigma0(W[i - 15])),
            W[i - 16],
        )

    # Pass 1 Chunk 2 compression
    st = list(midstate)
    p1_trace = [list(st)]
    for r in range(64):
        a, b, c, d, e, f, g, h = st
        t1 = c_p1r.f_add(c_p1r.f_add(c_p1r.f_add(c_p1r.f_add(h, c_p1r.f_Sigma1(e)), c_p1r.f_ch_std(e, f, g)), K[r]), W[r])
        t2 = c_p1r.f_add(c_p1r.f_Sigma0(a), c_p1r.f_maj_std(a, b, c))
        st = [c_p1r.f_add(t1, t2), a, b, c, c_p1r.f_add(d, t1), e, f, g]
        p1_trace.append(list(st))
    p1_final = [c_p1r.f_add(midstate[j], st[j]) for j in range(8)]
    p1_digest = b"".join(x.to_bytes(4, "big") for x in p1_final)

    # Pass 2 schedule
    U = [0] * 64
    for i in range(8):
        U[i] = p1_final[i]
    U[8], U[15] = 0x80000000, 0x00000100
    for i in range(16, 64):
        U[i] = c_p2s.f_add(
            c_p2s.f_add(c_p2s.f_add(c_p2s.f_sigma1(U[i - 2]), U[i - 7]), c_p2s.f_sigma0(U[i - 15])),
            U[i - 16],
        )

    # Pass 2 compression
    st2 = list(IV)
    p2_trace = [list(st2)]
    for r in range(64):
        a, b, c, d, e, f, g, h = st2
        t1 = c_p2r.f_add(c_p2r.f_add(c_p2r.f_add(c_p2r.f_add(h, c_p2r.f_Sigma1(e)), c_p2r.f_ch_std(e, f, g)), K[r]), U[r])
        t2 = c_p2r.f_add(c_p2r.f_Sigma0(a), c_p2r.f_maj_std(a, b, c))
        st2 = [c_p2r.f_add(t1, t2), a, b, c, c_p2r.f_add(d, t1), e, f, g]
        p2_trace.append(list(st2))
    p2_final = [c_p2r.f_add(IV[j], st2[j]) for j in range(8)]
    digest = b"".join(x.to_bytes(4, "big") for x in p2_final)

    return digest, {
        "p1_sched_ops": c_p1s.as_dict(),
        "p1_round_ops": c_p1r.as_dict(),
        "p2_sched_ops": c_p2s.as_dict(),
        "p2_round_ops": c_p2r.as_dict(),
        "total_ops": c_p1s.total + c_p1r.total + c_p2s.total + c_p2r.total,
        "W": W,
        "U": U,
        "p1_trace": p1_trace,
        "p2_trace": p2_trace,
        "p1_digest": p1_digest,
    }


def prepare_header_precomps_instrumented(header76: bytes) -> tuple[dict[str, Any], int]:
    """One-time per-header setup with exact primitive OpCounter."""
    c = OpCounter()
    midstate = prepare_midstate(header76)
    w0 = int.from_bytes(header76[64:68], "big")
    w1 = int.from_bytes(header76[68:72], "big")
    w2 = int.from_bytes(header76[72:76], "big")

    w16 = c.f_add(c.f_sigma0(w1), w0)
    w17 = c.f_add(c.f_add(_P1_S1_W15, c.f_sigma0(w2)), w1)
    k18 = c.f_add(c.f_sigma1(w16), w2)
    k19 = c.f_add(c.f_sigma1(w17), _P1_S0_W4)
    k31 = c.f_add(c.f_sigma0(w16), 0x00000280)
    k32 = c.f_add(c.f_sigma0(w17), w16)

    # Early rounds 0..2 fully precomputed
    st = list(midstate)
    for r, wr in enumerate((w0, w1, w2)):
        a, b, c_, d, e, f, g, h = st
        t1 = c.f_add(c.f_add(c.f_add(c.f_add(h, c.f_Sigma1(e)), c.f_ch_min(e, f, g)), K[r]), wr)
        t2 = c.f_add(c.f_Sigma0(a), c.f_maj_min(a, b, c_))
        st = [c.f_add(t1, t2), a, b, c_, c.f_add(d, t1), e, f, g]

    s3 = st
    a, b, c_, d, e, f, g, h = s3
    k_r3 = c.f_add(c.f_add(c.f_add(h, c.f_Sigma1(e)), c.f_ch_min(e, f, g)), K[3])
    t2_r3 = c.f_add(c.f_Sigma0(a), c.f_maj_min(a, b, c_))

    # Round 4..6 header constants
    k_p1r4 = c.f_add(g, _KW_P1[4])
    b4_xor_c4 = c.f_xor(a, b)
    b4_and_c4 = c.f_and(a, b)
    f4_xor_g4 = c.f_xor(e, f)  # f4 = e3, g4 = f3 are header-invariant!
    k_p1r5 = c.f_add(f, K[5])
    k_p1r6 = c.f_add(e, K[6])

    return (
        {
            "midstate": midstate,
            "w0": w0,
            "w1": w1,
            "w2": w2,
            "w16": w16,
            "w17": w17,
            "k18": k18,
            "k19": k19,
            "k31": k31,
            "k32": k32,
            "s3": s3,
            "k_r3": k_r3,
            "t2_r3": t2_r3,
            "k_p1r4": k_p1r4,
            "b4_xor_c4": b4_xor_c4,
            "b4_and_c4": b4_and_c4,
            "f4_xor_g4": f4_xor_g4,
            "k_p1r5": k_p1r5,
            "k_p1r6": k_p1r6,
        },
        c.total,
    )


def optimized_sha256d_instrumented(
    pre: dict[str, Any], wire_nonce: int, use_boolean_min: bool = True
) -> tuple[bytes, dict[str, Any]]:
    """Strictly instrumented SHA-256d using Stage 57/61/64 factorization,
    optionally adding Stage 70 Boolean-minimized Ch (3 ops), Maj (4 ops),
    and header/IV-constant Ch (2 ops on P1 Round 4 and P2 Round 1).
    """
    ch_fn = (lambda cp, e, f, g: cp.f_ch_min(e, f, g)) if use_boolean_min else (lambda cp, e, f, g: cp.f_ch_std(e, f, g))
    maj_fn = (lambda cp, a, b, c: cp.f_maj_min(a, b, c)) if use_boolean_min else (lambda cp, a, b, c: cp.f_maj_std(a, b, c))

    nonce_be = int.from_bytes(wire_nonce.to_bytes(4, "little"), "big")
    c_p1s = OpCounter()
    c_p1r = OpCounter()
    c_p2s = OpCounter()
    c_p2r = OpCounter()

    # Pass 1 Chunk 2 schedule (Stage 57)
    W = [0] * 64
    W[0], W[1], W[2], W[3] = pre["w0"], pre["w1"], pre["w2"], nonce_be
    W[4], W[15] = 0x80000000, 0x00000280
    W[16], W[17] = pre["w16"], pre["w17"]
    W[18] = c_p1s.f_add(pre["k18"], c_p1s.f_sigma0(W[3]))
    W[19] = c_p1s.f_add(pre["k19"], W[3])
    W[20] = c_p1s.f_add(c_p1s.f_sigma1(W[18]), 0x80000000)
    W[21] = c_p1s.f_sigma1(W[19])
    for i in range(22, 30):
        W[i] = c_p1s.f_add(c_p1s.f_sigma1(W[i - 2]), W[i - 7])
    W[30] = c_p1s.f_add(c_p1s.f_add(c_p1s.f_sigma1(W[28]), W[23]), _P1_S0_W15)
    W[31] = c_p1s.f_add(c_p1s.f_add(c_p1s.f_sigma1(W[29]), W[24]), pre["k31"])
    W[32] = c_p1s.f_add(c_p1s.f_add(c_p1s.f_sigma1(W[30]), W[25]), pre["k32"])
    for i in range(33, 64):
        W[i] = c_p1s.f_add(
            c_p1s.f_add(c_p1s.f_add(c_p1s.f_sigma1(W[i - 2]), W[i - 7]), c_p1s.f_sigma0(W[i - 15])),
            W[i - 16],
        )

    # Pass 1 Chunk 2 compression (Stage 62/63/64 + optional Stage 70)
    midstate = pre["midstate"]
    st = list(pre["s3"])
    # Round 3
    a, b, c_, d, e, f, g, h = st
    t1 = c_p1r.f_add(pre["k_r3"], W[3])
    st = [c_p1r.f_add(t1, pre["t2_r3"]), a, b, c_, c_p1r.f_add(d, t1), e, f, g]
    # Round 4
    a, b, c_, d, e, f, g, h = st
    ch4 = c_p1r.f_xor(g, c_p1r.f_and(e, pre["f4_xor_g4"])) if use_boolean_min else c_p1r.f_ch_std(e, f, g)
    t1 = c_p1r.f_add(c_p1r.f_add(c_p1r.f_Sigma1(e), ch4), pre["k_p1r4"])
    maj4 = c_p1r.f_xor(c_p1r.f_and(a, pre["b4_xor_c4"]), pre["b4_and_c4"])
    t2 = c_p1r.f_add(c_p1r.f_Sigma0(a), maj4)
    st = [c_p1r.f_add(t1, t2), a, b, c_, c_p1r.f_add(d, t1), e, f, g]
    # Round 5
    a, b, c_, d, e, f, g, h = st
    t1 = c_p1r.f_add(c_p1r.f_add(c_p1r.f_Sigma1(e), ch_fn(c_p1r, e, f, g)), pre["k_p1r5"])
    t2 = c_p1r.f_add(c_p1r.f_Sigma0(a), maj_fn(c_p1r, a, b, c_))
    st = [c_p1r.f_add(t1, t2), a, b, c_, c_p1r.f_add(d, t1), e, f, g]
    # Round 6
    a, b, c_, d, e, f, g, h = st
    t1 = c_p1r.f_add(c_p1r.f_add(c_p1r.f_Sigma1(e), ch_fn(c_p1r, e, f, g)), pre["k_p1r6"])
    t2 = c_p1r.f_add(c_p1r.f_Sigma0(a), maj_fn(c_p1r, a, b, c_))
    st = [c_p1r.f_add(t1, t2), a, b, c_, c_p1r.f_add(d, t1), e, f, g]
    # Rounds 7..15
    for r in range(7, 16):
        a, b, c_, d, e, f, g, h = st
        t1 = c_p1r.f_add(c_p1r.f_add(h, c_p1r.f_Sigma1(e)), c_p1r.f_add(ch_fn(c_p1r, e, f, g), _KW_P1[r]))
        t2 = c_p1r.f_add(c_p1r.f_Sigma0(a), maj_fn(c_p1r, a, b, c_))
        st = [c_p1r.f_add(t1, t2), a, b, c_, c_p1r.f_add(d, t1), e, f, g]
    # Rounds 16..63
    for r in range(16, 64):
        a, b, c_, d, e, f, g, h = st
        t1 = c_p1r.f_add(c_p1r.f_add(c_p1r.f_add(c_p1r.f_add(h, c_p1r.f_Sigma1(e)), ch_fn(c_p1r, e, f, g)), K[r]), W[r])
        t2 = c_p1r.f_add(c_p1r.f_Sigma0(a), maj_fn(c_p1r, a, b, c_))
        st = [c_p1r.f_add(t1, t2), a, b, c_, c_p1r.f_add(d, t1), e, f, g]

    p1_final = [c_p1r.f_add(midstate[j], st[j]) for j in range(8)]
    p1_digest = b"".join(x.to_bytes(4, "big") for x in p1_final)

    # Pass 2 schedule (Stage 61)
    U = [0] * 64
    for i in range(8):
        U[i] = p1_final[i]
    U[8], U[15] = 0x80000000, 0x00000100
    U[16] = c_p2s.f_add(c_p2s.f_sigma0(U[1]), U[0])
    U[17] = c_p2s.f_add(c_p2s.f_add(_P2_S1_W15, c_p2s.f_sigma0(U[2])), U[1])
    for i in range(18, 22):
        U[i] = c_p2s.f_add(c_p2s.f_add(c_p2s.f_sigma1(U[i - 2]), c_p2s.f_sigma0(U[i - 15])), U[i - 16])
    U[22] = c_p2s.f_add(c_p2s.f_add(c_p2s.f_add(c_p2s.f_sigma1(U[20]), 0x00000100), c_p2s.f_sigma0(U[7])), U[6])
    U[23] = c_p2s.f_add(c_p2s.f_add(c_p2s.f_add(c_p2s.f_sigma1(U[21]), U[16]), _P2_S0_W8), U[7])
    U[24] = c_p2s.f_add(c_p2s.f_add(c_p2s.f_sigma1(U[22]), U[17]), 0x80000000)
    for i in range(25, 30):
        U[i] = c_p2s.f_add(c_p2s.f_sigma1(U[i - 2]), U[i - 7])
    U[30] = c_p2s.f_add(c_p2s.f_add(c_p2s.f_sigma1(U[28]), U[23]), _P2_S0_W15)
    for i in range(31, 64):
        U[i] = c_p2s.f_add(
            c_p2s.f_add(c_p2s.f_add(c_p2s.f_sigma1(U[i - 2]), U[i - 7]), c_p2s.f_sigma0(U[i - 15])),
            U[i - 16],
        )

    # Pass 2 compression (Stage 63/64 + optional Stage 70)
    t1_0 = c_p2r.f_add(_K_P2R0, U[0])
    st2 = [c_p2r.f_add(t1_0, _T2_P2R0), _h0, _h1, _h2, c_p2r.f_add(_h3, t1_0), _h4, _h5, _h6]
    # Round 1
    a, b, c_, d, e, f, g, h = st2
    ch1 = c_p2r.f_xor(_h5, c_p2r.f_and(e, _F1_XOR_G1)) if use_boolean_min else c_p2r.f_ch_std(e, f, g)
    t1 = c_p2r.f_add(c_p2r.f_add(c_p2r.f_Sigma1(e), ch1), c_p2r.f_add(_K_P2R1, U[1]))
    maj1 = c_p2r.f_xor(c_p2r.f_and(a, _B1_XOR_C1), _B1_AND_C1)
    t2 = c_p2r.f_add(c_p2r.f_Sigma0(a), maj1)
    st2 = [c_p2r.f_add(t1, t2), a, b, c_, c_p2r.f_add(d, t1), e, f, g]
    # Round 2
    a, b, c_, d, e, f, g, h = st2
    t1 = c_p2r.f_add(c_p2r.f_add(c_p2r.f_Sigma1(e), ch_fn(c_p2r, e, f, g)), c_p2r.f_add(_K_P2R2, U[2]))
    t2 = c_p2r.f_add(c_p2r.f_Sigma0(a), maj_fn(c_p2r, a, b, c_))
    st2 = [c_p2r.f_add(t1, t2), a, b, c_, c_p2r.f_add(d, t1), e, f, g]
    # Round 3
    a, b, c_, d, e, f, g, h = st2
    t1 = c_p2r.f_add(c_p2r.f_add(c_p2r.f_Sigma1(e), ch_fn(c_p2r, e, f, g)), c_p2r.f_add(_K_P2R3, U[3]))
    t2 = c_p2r.f_add(c_p2r.f_Sigma0(a), maj_fn(c_p2r, a, b, c_))
    st2 = [c_p2r.f_add(t1, t2), a, b, c_, c_p2r.f_add(d, t1), e, f, g]
    # Rounds 4..7
    for r in range(4, 8):
        a, b, c_, d, e, f, g, h = st2
        t1 = c_p2r.f_add(c_p2r.f_add(c_p2r.f_add(c_p2r.f_add(h, c_p2r.f_Sigma1(e)), ch_fn(c_p2r, e, f, g)), K[r]), U[r])
        t2 = c_p2r.f_add(c_p2r.f_Sigma0(a), maj_fn(c_p2r, a, b, c_))
        st2 = [c_p2r.f_add(t1, t2), a, b, c_, c_p2r.f_add(d, t1), e, f, g]
    # Rounds 8..15
    for r in range(8, 16):
        a, b, c_, d, e, f, g, h = st2
        t1 = c_p2r.f_add(c_p2r.f_add(h, c_p2r.f_Sigma1(e)), c_p2r.f_add(ch_fn(c_p2r, e, f, g), _KW_P2[r]))
        t2 = c_p2r.f_add(c_p2r.f_Sigma0(a), maj_fn(c_p2r, a, b, c_))
        st2 = [c_p2r.f_add(t1, t2), a, b, c_, c_p2r.f_add(d, t1), e, f, g]
    # Rounds 16..63
    for r in range(16, 64):
        a, b, c_, d, e, f, g, h = st2
        t1 = c_p2r.f_add(c_p2r.f_add(c_p2r.f_add(c_p2r.f_add(h, c_p2r.f_Sigma1(e)), ch_fn(c_p2r, e, f, g)), K[r]), U[r])
        t2 = c_p2r.f_add(c_p2r.f_Sigma0(a), maj_fn(c_p2r, a, b, c_))
        st2 = [c_p2r.f_add(t1, t2), a, b, c_, c_p2r.f_add(d, t1), e, f, g]

    p2_final = [c_p2r.f_add(IV[j], st2[j]) for j in range(8)]
    digest = b"".join(x.to_bytes(4, "big") for x in p2_final)

    total_ops = c_p1s.total + c_p1r.total + c_p2s.total + c_p2r.total
    combined = OpCounter(
        add32=c_p1s.add32 + c_p1r.add32 + c_p2s.add32 + c_p2r.add32,
        xor=c_p1s.xor + c_p1r.xor + c_p2s.xor + c_p2r.xor,
        and_=c_p1s.and_ + c_p1r.and_ + c_p2s.and_ + c_p2r.and_,
        or_=c_p1s.or_ + c_p1r.or_ + c_p2s.or_ + c_p2r.or_,
        not_=c_p1s.not_ + c_p1r.not_ + c_p2s.not_ + c_p2r.not_,
        shr=c_p1s.shr + c_p1r.shr + c_p2s.shr + c_p2r.shr,
        rotr=c_p1s.rotr + c_p1r.rotr + c_p2s.rotr + c_p2r.rotr,
    )
    return digest, {
        "p1_sched_ops": c_p1s.as_dict(),
        "p1_round_ops": c_p1r.as_dict(),
        "p2_sched_ops": c_p2s.as_dict(),
        "p2_round_ops": c_p2r.as_dict(),
        "combined_ops": combined.as_dict(),
        "total_ops": total_ops,
        "W": W,
        "U": U,
        "p1_digest": p1_digest,
    }


def summary_stats(samples: list[float]) -> dict[str, float]:
    if not samples:
        return {"mean": 0.0, "median": 0.0, "min": 0.0, "max": 0.0, "std": 0.0, "n": 0}
    return {
        "mean": statistics.fmean(samples),
        "median": statistics.median(samples),
        "min": min(samples),
        "max": max(samples),
        "std": statistics.stdev(samples) if len(samples) > 1 else 0.0,
        "n": len(samples),
    }


def exact_zero_error_upper_bound(n: int, confidence: float = 0.95) -> float:
    """Exact one-sided Clopper-Pearson upper bound on error probability p given 0 errors in n trials:
    p_upper = 1 - (1 - confidence)^(1/n).
    """
    if n <= 0:
        return 1.0
    alpha = 1.0 - confidence
    return 1.0 - (alpha ** (1.0 / n))


def wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval for binomial proportion k/n."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def probe_hardware_capabilities() -> dict[str, Any]:
    """Honest runtime probe of host hardware and accessible telemetry."""
    import shutil

    return {
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python_version": platform.python_version(),
        "logical_cpus": os.cpu_count() or 1,
        "c_compilers_available": {
            "gcc": shutil.which("gcc") is not None,
            "clang": shutil.which("clang") is not None,
            "cl": shutil.which("cl") is not None,
        },
        "power_telemetry_rapl": "NOT MEASURED ON CURRENT HARDWARE (requires privileged RAPL/uProf/external power meter)",
        "thermal_sensors": "NOT MEASURED ON CURRENT HARDWARE (no unprivileged CPU package temperature API)",
        "dvfs_msr_control": "NOT MEASURED ON CURRENT HARDWARE (requires privileged OS/BIOS frequency control)",
        "hardware_pmc_counters": "NOT MEASURED ON CURRENT HARDWARE (requires perf/VTune/uProf kernel driver)",
        "cpu_affinity_api": hasattr(os, "sched_setaffinity"),
    }


def benchmark_callable(fn: Any, trials: int = 5, warmup: int = 1) -> dict[str, Any]:
    """Runs fn multiple times with warmup and returns wall-clock timing stats."""
    for _ in range(warmup):
        fn()
    samples = []
    for _ in range(trials):
        t0 = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - t0)
    return summary_stats(samples)
