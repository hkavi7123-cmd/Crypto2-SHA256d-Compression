import struct
import random
import unittest

from verify_theory import sha256_compress, H_INIT, K, rotr, Ch, Maj, Sigma0, Sigma1, sigma0, sigma1
from stage3_range_solver import bswap32, ExactRangeSolver

class TestStage3Identities(unittest.TestCase):

    def test_identity_1_h7_e61_feedforward(self):
        """Verify the exact algebraic identity: H7 = (0x5be0cd19 + e61) mod 2^32."""
        for _ in range(100):
            W = [random.randint(0, 0xFFFFFFFF) for _ in range(64)]
            state_in = [random.randint(0, 0xFFFFFFFF) for _ in range(8)]
            out, hist = sha256_compress(state_in, W)
            
            # End of round 63 is state after 64 rounds: hist[64]
            # e61 is hist[61][4]
            e61 = hist[61][4]
            h64 = hist[64][7]
            self.assertEqual(h64, e61, "Delay line failed: h64 must equal e61")
            
            H7 = out[7]
            expected_H7 = (state_in[7] + e61) & 0xFFFFFFFF
            self.assertEqual(H7, expected_H7, "H7 feedforward failed")
            
            # Check target mask equivalence for all k in [1, 32]
            for k in range(1, 33):
                M = (1 << k) - 1 if k < 32 else 0xFFFFFFFF
                target_val = (-state_in[7]) & M
                h7_zero = ((H7 & M) == 0)
                e61_match = ((e61 & M) == target_val)
                self.assertEqual(h7_zero, e61_match, f"Mask k={k} failed")

    def test_identity_2_modular_congruence_annihilation(self):
        """Verify that Sigma1 destroys modular congruence mod 2^k for k <= 6."""
        for k in [1, 2, 4, 6]:
            mod = 1 << k
            a = 0 # x = 0 mod 2^k
            image = set()
            # Sample all high bits
            for high in range(min(1 << (32 - k), 2000)):
                x = (high << k) | a
                image.add(Sigma1(x) & (mod - 1))
            self.assertEqual(len(image), mod, f"Congruence mod 2^{k} was not 100% annihilated!")

    def test_identity_3_bit_entropy_saturation(self):
        """Verify that at Round 9, forward constant bit count is exactly 0 for N >= 16."""
        N = 16
        W_base = [0x12345678, 0x23456789, 0x3456789a]
        histories = []
        for n in range(N):
            w3 = bswap32(n)
            W = [W_base[0], W_base[1], W_base[2], w3, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
            for t in range(16, 64):
                W[t] = (W[t-16] + sigma0(W[t-15]) + W[t-7] + sigma1(W[t-2])) & 0xFFFFFFFF
            out, hist = sha256_compress(H_INIT, W)
            histories.append(hist)
            
        # Count constant bits at round 9 across all 8 registers (256 bits)
        const_bits_r9 = 0
        for w in range(8):
            vals = [histories[n][9][w] for n in range(N)]
            const_bits_r9 += sum(1 for i in range(32) if len(set((v >> i) & 1 for v in vals)) == 1)
            
        self.assertEqual(const_bits_r9, 0, f"Expected 0 constant bits at round 9, found {const_bits_r9}!")

    def test_identity_4_soundness_of_solve_range(self):
        """Verify that solve_range never produces false negatives on any interval."""
        solver = ExactRangeSolver(target_high_zeros=4, rounds=7)
        sols = solver.solve_range(0, 127)
        # Brute force verify
        for n in range(128):
            is_sol = solver.eval_hash(n)
            self.assertEqual(n in sols, is_sol, f"Soundness / Completeness mismatch on nonce {n}!")

    def test_identity_5_exact_pruning_cutoff_round_8(self):
        """Verify that pruning drops to exactly R = 1.00 at Round 8."""
        solver_r7 = ExactRangeSolver(target_high_zeros=4, rounds=7)
        solver_r7.solve_range(0, 255)
        self.assertGreater(solver_r7.certificates_rejected, 0, "Round 7 should reject subintervals")
        
        solver_r8 = ExactRangeSolver(target_high_zeros=4, rounds=8)
        solver_r8.solve_range(0, 255)
        self.assertEqual(solver_r8.certificates_rejected, 0, "Round 8 should reject 0 subintervals")
        self.assertEqual(solver_r8.hashes_evaluated, 256, "Round 8 must evaluate all 256 hashes (R=1.00)")

if __name__ == '__main__':
    unittest.main()
