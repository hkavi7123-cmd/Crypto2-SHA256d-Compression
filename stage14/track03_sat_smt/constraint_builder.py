"""Track 03: SAT/SMT Symbolic Constraint Builder for SHA-256."""

from typing import List, Tuple, Dict, Any
import z3


class SHA256Z3Builder:
    """Builds symbolic BitVec constraints for SHA-256 compression rounds using Z3."""

    @staticmethod
    def rotr(x: z3.BitVecRef, n: int) -> z3.BitVecRef:
        return z3.RotateRight(x, n)

    @staticmethod
    def shr(x: z3.BitVecRef, n: int) -> z3.BitVecRef:
        return z3.LShR(x, n)

    @classmethod
    def Sigma0(cls, x: z3.BitVecRef) -> z3.BitVecRef:
        return cls.rotr(x, 2) ^ cls.rotr(x, 13) ^ cls.rotr(x, 22)

    @classmethod
    def Sigma1(cls, x: z3.BitVecRef) -> z3.BitVecRef:
        return cls.rotr(x, 6) ^ cls.rotr(x, 11) ^ cls.rotr(x, 25)

    @classmethod
    def sigma0(cls, x: z3.BitVecRef) -> z3.BitVecRef:
        return cls.rotr(x, 7) ^ cls.rotr(x, 18) ^ cls.shr(x, 3)

    @classmethod
    def sigma1(cls, x: z3.BitVecRef) -> z3.BitVecRef:
        return cls.rotr(x, 17) ^ cls.rotr(x, 19) ^ cls.shr(x, 10)

    @staticmethod
    def ch(x: z3.BitVecRef, y: z3.BitVecRef, z: z3.BitVecRef) -> z3.BitVecRef:
        return (x & y) ^ ((~x) & z)

    @staticmethod
    def maj(x: z3.BitVecRef, y: z3.BitVecRef, z: z3.BitVecRef) -> z3.BitVecRef:
        return (x & y) ^ (x & z) ^ (y & z)

    @classmethod
    def build_reduced_round_model(
        cls,
        num_rounds: int,
        iv: List[int],
        k_constants: List[int]
    ) -> Tuple[z3.Solver, z3.BitVecRef, List[Dict[str, z3.BitVecRef]]]:
        """Constructs Z3 solver with symbolic nonce W_3 and num_rounds step transitions."""
        solver = z3.Solver()
        nonce = z3.BitVec('nonce_w3', 32)

        # Message schedule up to num_rounds
        W = [z3.BitVec(f'W_{t}', 32) for t in range(max(16, num_rounds))]
        solver.add(W[3] == nonce)
        # Fix other message words as constants for Block 1
        for i in range(16):
            if i != 3:
                solver.add(W[i] == z3.BitVecVal(0x00000000, 32))

        for t in range(16, num_rounds):
            W[t] = cls.sigma1(W[t - 2]) + W[t - 7] + cls.sigma0(W[t - 15]) + W[t - 16]

        a = z3.BitVecVal(iv[0], 32)
        b = z3.BitVecVal(iv[1], 32)
        c = z3.BitVecVal(iv[2], 32)
        d = z3.BitVecVal(iv[3], 32)
        e = z3.BitVecVal(iv[4], 32)
        f = z3.BitVecVal(iv[5], 32)
        g = z3.BitVecVal(iv[6], 32)
        h = z3.BitVecVal(iv[7], 32)

        states = []
        for t in range(num_rounds):
            T1 = h + cls.Sigma1(e) + cls.ch(e, f, g) + z3.BitVecVal(k_constants[t], 32) + W[t]
            T2 = cls.Sigma0(a) + cls.maj(a, b, c)
            h = g
            g = f
            f = e
            e = d + T1
            d = c
            c = b
            b = a
            a = T1 + T2
            states.append({'t': t, 'a': a, 'e': e})

        return solver, nonce, states
