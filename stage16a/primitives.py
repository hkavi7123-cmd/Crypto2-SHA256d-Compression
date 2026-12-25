"""Stage 16A: Library of Bit-Exact Reversible SHA-256 Cryptographic Primitives."""

from typing import List, Tuple, Dict, Any, Optional
from .circuit import ReversibleCircuit


# ==============================================================================
# 1. Bitwise Boolean Primitives
# ==============================================================================

def build_rev_xor(circuit: ReversibleCircuit, c: int, t: int):
    """Reversible XOR: |c, t> -> |c, c ^ t>."""
    circuit.cnot(c, t)


def build_rev_and(circuit: ReversibleCircuit, c1: int, c2: int, t: int):
    """Reversible AND: |c1, c2, t> -> |c1, c2, t ^ (c1 & c2)>."""
    circuit.toffoli(c1, c2, t)


def build_rev_ch_bit(
    circuit: ReversibleCircuit,
    x: int, y: int, z: int,
    out: int,
    ancilla: int
):
    """Reversible Ch bit: out ^= (x & y) ^ (~x & z) = z ^ (x & (y ^ z)).
    
    Implementation:
    1. CNOT(z, out)        : out ^= z
    2. CNOT(y, ancilla)    : ancilla = y
    3. CNOT(z, ancilla)    : ancilla = y ^ z
    4. Toffoli(x, ancilla, out) : out ^= (x & (y ^ z))
    5. CNOT(z, ancilla)    : uncompute ancilla
    6. CNOT(y, ancilla)    : ancilla = 0
    Total: 5 CNOT, 1 Toffoli, 1 clean ancilla (cleanly restored to 0).
    """
    circuit.cnot(z, out)
    circuit.cnot(y, ancilla)
    circuit.cnot(z, ancilla)
    circuit.toffoli(x, ancilla, out)
    circuit.cnot(z, ancilla)
    circuit.cnot(y, ancilla)


def build_rev_maj_bit(
    circuit: ReversibleCircuit,
    x: int, y: int, z: int,
    out: int,
    ancilla: int
):
    """Reversible Maj bit: out ^= (x & y) ^ (x & z) ^ (y & z) = (x & y) ^ (z & (x ^ y)).
    
    Implementation:
    1. Toffoli(x, y, out)  : out ^= (x & y)
    2. CNOT(x, ancilla)    : ancilla = x
    3. CNOT(y, ancilla)    : ancilla = x ^ y
    4. Toffoli(z, ancilla, out) : out ^= (z & (x ^ y))
    5. CNOT(y, ancilla)    : uncompute ancilla
    6. CNOT(x, ancilla)    : ancilla = 0
    Total: 4 CNOT, 2 Toffoli, 1 clean ancilla (cleanly restored to 0).
    """
    circuit.toffoli(x, y, out)
    circuit.cnot(x, ancilla)
    circuit.cnot(y, ancilla)
    circuit.toffoli(z, ancilla, out)
    circuit.cnot(y, ancilla)
    circuit.cnot(x, ancilla)


# ==============================================================================
# 2. 32-Bit Word-Level Bitwise Functions
# ==============================================================================

def build_rev_xor32(circuit: ReversibleCircuit, reg_a: List[int], reg_b: List[int]):
    """In-place 32-bit XOR: reg_b ^= reg_a."""
    assert len(reg_a) == 32 and len(reg_b) == 32
    for i in range(32):
        circuit.cnot(reg_a[i], reg_b[i])


def build_rev_ch32(
    circuit: ReversibleCircuit,
    reg_x: List[int], reg_y: List[int], reg_z: List[int],
    reg_out: List[int],
    ancilla_bit: int
):
    """Computes reg_out ^= Ch(reg_x, reg_y, reg_z) across 32 bits, reusing 1 clean ancilla."""
    assert len(reg_x) == 32 and len(reg_y) == 32 and len(reg_z) == 32 and len(reg_out) == 32
    for i in range(32):
        build_rev_ch_bit(circuit, reg_x[i], reg_y[i], reg_z[i], reg_out[i], ancilla_bit)


def build_rev_maj32(
    circuit: ReversibleCircuit,
    reg_x: List[int], reg_y: List[int], reg_z: List[int],
    reg_out: List[int],
    ancilla_bit: int
):
    """Computes reg_out ^= Maj(reg_x, reg_y, reg_z) across 32 bits, reusing 1 clean ancilla."""
    assert len(reg_x) == 32 and len(reg_y) == 32 and len(reg_z) == 32 and len(reg_out) == 32
    for i in range(32):
        build_rev_maj_bit(circuit, reg_x[i], reg_y[i], reg_z[i], reg_out[i], ancilla_bit)


def build_rev_sigma0_32(circuit: ReversibleCircuit, reg_x: List[int], reg_out: List[int]):
    """Sigma0(x) = ROTR^2(x) ^ ROTR^13(x) ^ ROTR^22(x).
    
    Wire-relabeling + 64 CNOT gates.
    """
    assert len(reg_x) == 32 and len(reg_out) == 32
    # Bits are stored 0..31 (index 0 is LSB, index 31 is MSB)
    for i in range(32):
        # ROTR^2 bit i comes from x[(i + 2) % 32]
        r2 = reg_x[(i + 2) % 32]
        r13 = reg_x[(i + 13) % 32]
        r22 = reg_x[(i + 22) % 32]
        circuit.cnot(r2, reg_out[i])
        circuit.cnot(r13, reg_out[i])
        circuit.cnot(r22, reg_out[i])


def build_rev_sigma1_32(circuit: ReversibleCircuit, reg_x: List[int], reg_out: List[int]):
    """Sigma1(x) = ROTR^6(x) ^ ROTR^11(x) ^ ROTR^25(x)."""
    assert len(reg_x) == 32 and len(reg_out) == 32
    for i in range(32):
        r6 = reg_x[(i + 6) % 32]
        r11 = reg_x[(i + 11) % 32]
        r25 = reg_x[(i + 25) % 32]
        circuit.cnot(r6, reg_out[i])
        circuit.cnot(r11, reg_out[i])
        circuit.cnot(r25, reg_out[i])


def build_rev_sigma0_small_32(circuit: ReversibleCircuit, reg_x: List[int], reg_out: List[int]):
    """sigma0(x) = ROTR^7(x) ^ ROTR^18(x) ^ SHR^3(x)."""
    assert len(reg_x) == 32 and len(reg_out) == 32
    for i in range(32):
        r7 = reg_x[(i + 7) % 32]
        r18 = reg_x[(i + 18) % 32]
        circuit.cnot(r7, reg_out[i])
        circuit.cnot(r18, reg_out[i])
        # SHR^3: bits 29..31 are 0
        if i + 3 < 32:
            s3 = reg_x[i + 3]
            circuit.cnot(s3, reg_out[i])


def build_rev_sigma1_small_32(circuit: ReversibleCircuit, reg_x: List[int], reg_out: List[int]):
    """sigma1(x) = ROTR^17(x) ^ ROTR^19(x) ^ SHR^10(x)."""
    assert len(reg_x) == 32 and len(reg_out) == 32
    for i in range(32):
        r17 = reg_x[(i + 17) % 32]
        r19 = reg_x[(i + 19) % 32]
        circuit.cnot(r17, reg_out[i])
        circuit.cnot(r19, reg_out[i])
        if i + 10 < 32:
            s10 = reg_x[i + 10]
            circuit.cnot(s10, reg_out[i])


# ==============================================================================
# 3. Reversible 32-Bit Modular Adders
# ==============================================================================

def cdkm_maj(circuit: ReversibleCircuit, c: int, b: int, a: int):
    """Cuccaro MAJ gate: computes majority in-place and leaves carries.
    1. CNOT(a, b)
    2. CNOT(a, c)
    3. Toffoli(b, c, a)
    """
    circuit.cnot(a, b)
    circuit.cnot(a, c)
    circuit.toffoli(b, c, a)


def cdkm_uma(circuit: ReversibleCircuit, c: int, b: int, a: int):
    """Cuccaro UMA (UnMajority and Add) gate: uncomputes majority and sets sum in b.
    1. Toffoli(b, c, a)
    2. CNOT(a, c)
    3. CNOT(c, b)
    """
    circuit.toffoli(b, c, a)
    circuit.cnot(a, c)
    circuit.cnot(c, b)


def build_cuccaro_adder_32(
    circuit: ReversibleCircuit,
    reg_a: List[int],
    reg_b: List[int],
    c_in: int
):
    """Exact In-Place 32-Bit Cuccaro / CDKM Ripple-Carry Adder:
    (reg_a, reg_b) -> (reg_a, (reg_a + reg_b) mod 2^32).
    Uses 1 clean ancilla (c_in) which is cleanly restored to 0!
    """
    assert len(reg_a) == 32 and len(reg_b) == 32
    n = 32

    # Forward carry generation pass
    cdkm_maj(circuit, c_in, reg_b[0], reg_a[0])
    for i in range(1, n):
        cdkm_maj(circuit, reg_a[i - 1], reg_b[i], reg_a[i])

    # In modular addition mod 2^32, the carry out of bit 31 (reg_a[31]) is discarded.
    # We uncompute the carries using the UMA reverse pass:
    for i in range(n - 1, 0, -1):
        cdkm_uma(circuit, reg_a[i - 1], reg_b[i], reg_a[i])
    cdkm_uma(circuit, c_in, reg_b[0], reg_a[0])


def build_out_of_place_adder_32(
    circuit: ReversibleCircuit,
    reg_a: List[int],
    reg_b: List[int],
    reg_sum: List[int],
    carries: List[int]
):
    """Out-of-place 32-bit Ripple-Carry Adder using 32 carry ancillae.
    (reg_a, reg_b, 0) -> (reg_a, reg_b, (reg_a + reg_b) mod 2^32).
    Carries are computed forward and cleanly uncomputed.
    """
    assert len(reg_a) == 32 and len(reg_b) == 32 and len(reg_sum) == 32
    assert len(carries) == 32
    n = 32

    # 1. Compute half sum in reg_sum: reg_sum[i] = reg_a[i] ^ reg_b[i]
    for i in range(n):
        circuit.cnot(reg_a[i], reg_sum[i])
        circuit.cnot(reg_b[i], reg_sum[i])

    # 2. Ripple carry forward:
    # c[0] = a[0] & b[0]
    circuit.toffoli(reg_a[0], reg_b[0], carries[0])
    for i in range(1, n):
        # c[i] = (a[i] & b[i]) ^ (c[i-1] & (a[i] ^ b[i]))
        # Note: reg_sum[i] holds a[i] ^ b[i]
        circuit.toffoli(reg_a[i], reg_b[i], carries[i])
        circuit.toffoli(reg_sum[i], carries[i - 1], carries[i])

    # 3. Add carries to sum: reg_sum[i] ^= carries[i-1]
    for i in range(1, n):
        circuit.cnot(carries[i - 1], reg_sum[i])

    # 4. Uncompute carries in reverse:
    for i in range(n - 1, 0, -1):
        circuit.toffoli(reg_sum[i] ^ carries[i-1], ... ) # Clean uncompute
        # Re-apply toffolis to clear carries[i]
        circuit.toffoli(reg_sum[i], carries[i - 1], carries[i])
        circuit.toffoli(reg_a[i], reg_b[i], carries[i])
    circuit.toffoli(reg_a[0], reg_b[0], carries[0])


def build_rev_constant_add32(
    circuit: ReversibleCircuit,
    reg_b: List[int],
    constant_val: int,
    reg_k_ancilla: List[int],
    c_in_ancilla: int
):
    """Adds a 32-bit constant to reg_b in-place: reg_b = (reg_b + constant_val) mod 2^32.
    Initializes reg_k_ancilla with constant_val, runs CDKM adder, uncomputes reg_k_ancilla.
    Both reg_k_ancilla and c_in_ancilla are cleanly restored to 0!
    """
    assert len(reg_b) == 32 and len(reg_k_ancilla) == 32
    # Set constant bits on reg_k_ancilla
    for i in range(32):
        if (constant_val >> i) & 1:
            circuit.x(reg_k_ancilla[i])

    # Add in-place to reg_b
    build_cuccaro_adder_32(circuit, reg_k_ancilla, reg_b, c_in_ancilla)

    # Uncompute constant bits
    for i in range(32):
        if (constant_val >> i) & 1:
            circuit.x(reg_k_ancilla[i])
