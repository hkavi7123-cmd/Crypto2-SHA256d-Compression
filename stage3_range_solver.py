import struct
import random

# Experiment 10: Implementation and Benchmarking of solve_range(L, R)
# Test exact interval certificates on reduced and full SHA-256

from verify_theory import sha256_compress, H_INIT, K, rotr, Ch, Maj, Sigma0, Sigma1, sigma0, sigma1

def bswap32(x):
    return struct.unpack(">I", struct.pack("<I", x))[0]

class ExactRangeSolver:
    def __init__(self, target_high_zeros=16, rounds=64):
        self.rounds = rounds
        self.target_high_zeros = target_high_zeros
        self.hashes_evaluated = 0
        self.certificates_checked = 0
        self.certificates_rejected = 0
        
        # Bitcoin block 2 midstate
        self.midstate = H_INIT[:]
        self.W_base = [0x12345678, 0x23456789, 0x3456789a]

    def eval_hash(self, nonce):
        self.hashes_evaluated += 1
        w3 = bswap32(nonce)
        W = [self.W_base[0], self.W_base[1], self.W_base[2], w3, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
        for t in range(16, self.rounds):
            W[t] = (W[t-16] + sigma0(W[t-15]) + W[t-7] + sigma1(W[t-2])) & 0xFFFFFFFF
            
        a, b, c, d, e, f, g, h = self.midstate
        for t in range(self.rounds):
            T1 = (h + Sigma1(e) + Ch(e, f, g) + K[t] + W[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + Maj(a, b, c)) & 0xFFFFFFFF
            h = g; g = f; f = e; e = (d + T1) & 0xFFFFFFFF
            d = c; c = b; b = a; a = (T1 + T2) & 0xFFFFFFFF
            
        H7 = (self.midstate[7] + h) & 0xFFFFFFFF
        # Target check: top target_high_zeros bits must be 0
        mask = ((1 << self.target_high_zeros) - 1) << (32 - self.target_high_zeros)
        return (H7 & mask) == 0

    def exact_certificate_rejects(self, L, R):
        """
        Sound certificate C(I):
        If C(I) returns True, it is GUARANTEED that NO nonce in [L, R] satisfies the target.
        If C(I) returns False, we cannot rule out a solution.
        """
        self.certificates_checked += 1
        
        # Candidate Certificate 1: Trit / Bit-Constraint Abstraction
        # Compute common prefix bits between L and R
        xor_diff = L ^ R
        # In Bitcoin little-endian:
        wL = bswap32(L)
        wR = bswap32(R)
        
        # If L == R, cannot reject without evaluation
        if L == R:
            return False
            
        # We propagate 3-valued bit states for the given number of rounds
        # If the target bits of H7 are known constants that do not match 0, REJECT!
        from test_bit_constraints import TritWord, Ch_trit, Maj_trit, Sigma0_trit, Sigma1_trit, sigma0_trit, sigma1_trit
        
        # Construct trit word for W3
        diff_bits = bin(L ^ R).count('1')
        # Exact mask for nonce interval: bits where L and R differ or can vary
        # For [L, R], bit i is variable if R - L >= (1 << i) or ((L ^ R) >> i) > 0
        mask_n = 0
        cur = 1
        diff = R - L
        while cur <= diff:
            mask_n |= cur
            cur <<= 1
        mask_n |= (L ^ R)
        
        w3_val = bswap32(L) & ~bswap32(mask_n)
        w3_mask = bswap32(mask_n)
        
        W_trit = [TritWord.from_const(self.W_base[0]), TritWord.from_const(self.W_base[1]), TritWord.from_const(self.W_base[2]),
                  TritWord(w3_val, w3_mask), TritWord.from_const(0x80000000)]
        for _ in range(10): W_trit.append(TritWord.from_const(0))
        W_trit.append(TritWord.from_const(0x00000280))
        
        for t in range(16, self.rounds):
            s0 = sigma0_trit(W_trit[t-15])
            s1 = sigma1_trit(W_trit[t-2])
            wt = W_trit[t-16].add(s0).add(W_trit[t-7]).add(s1)
            W_trit.append(wt)
            
        state = [TritWord.from_const(self.midstate[i]) for i in range(8)]
        for t in range(self.rounds):
            T1 = state[7].add(Sigma1_trit(state[4])).add(Ch_trit(state[4], state[5], state[6])).add(TritWord.from_const(K[t])).add(W_trit[t])
            T2 = Sigma0_trit(state[0]).add(Maj_trit(state[0], state[1], state[2]))
            a_new = T1.add(T2)
            e_new = state[3].add(T1)
            state = [a_new, state[0], state[1], state[2], e_new, state[4], state[5], state[6]]
            
        H7_trit = state[7].add(TritWord.from_const(self.midstate[7]))
        
        # Check target: top target_high_zeros bits must be 0
        # If any of the top target_high_zeros bits is known 1, then IMPOSSIBLE for ANY nonce!
        for bit_pos in range(32 - self.target_high_zeros, 32):
            is_star = (H7_trit.mask >> bit_pos) & 1
            val = (H7_trit.val >> bit_pos) & 1
            if not is_star and val == 1:
                # SOUND CERTIFICATE: This bit is guaranteed to be 1 for all nonces in [L, R]!
                self.certificates_rejected += 1
                return True
                
        return False

    def solve_range(self, L, R):
        if self.exact_certificate_rejects(L, R):
            return []
            
        if L == R:
            if self.eval_hash(L):
                return [L]
            return []
            
        mid = (L + R) // 2
        res_left = self.solve_range(L, mid)
        res_right = self.solve_range(mid + 1, R)
        return res_left + res_right

def run_range_experiments():
    print("=" * 70)
    print("EXPERIMENT 10: RANGE-LEVEL SEARCH BENCHMARK (solve_range)")
    print("=" * 70)
    
    # Test on reduced rounds: rounds = 3, 4, 5, 6, 7, 8, 16, 64
    for r in [3, 4, 5, 6, 7, 8, 16, 64]:
        interval_size = 256
        L = 0x00000000
        R = L + interval_size - 1
        
        solver = ExactRangeSolver(target_high_zeros=4, rounds=r)
        solutions = solver.solve_range(L, R)
        
        N_orig = interval_size
        N_eval = solver.hashes_evaluated
        rejection_ratio = (N_orig / N_eval) if N_eval > 0 else float('inf')
        cert_rejects = solver.certificates_rejected
        
        print(f"Rounds {r:2d} | Nonce Interval N = {interval_size:3d} | Hashes Eval: {N_eval:3d} | Cert Rejects: {cert_rejects:3d} | Reduction R = {rejection_ratio:6.2f}x | Sols: {len(solutions)}")

if __name__ == "__main__":
    run_range_experiments()
