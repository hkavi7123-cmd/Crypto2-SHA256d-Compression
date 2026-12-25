import struct

# 3-valued logic for 32-bit words:
# Represent word as two 32-bit integers: (val, mask)
# bit i is:
#   0 if (mask >> i) & 1 == 0 and (val >> i) & 1 == 0
#   1 if (mask >> i) & 1 == 0 and (val >> i) & 1 == 1
#   * if (mask >> i) & 1 == 1

class TritWord:
    def __init__(self, val, mask):
        self.val = val & 0xFFFFFFFF & (~mask)
        self.mask = mask & 0xFFFFFFFF # 1 where bit is *

    @staticmethod
    def from_const(c):
        return TritWord(c, 0)

    @staticmethod
    def from_interval_prefix(fixed_val, unknown_bits):
        # unknown_bits low bits are *
        mask = (1 << unknown_bits) - 1 if unknown_bits < 32 else 0xFFFFFFFF
        return TritWord(fixed_val, mask)

    def count_known(self):
        # Number of bits that are 0 or 1 (not *)
        return 32 - bin(self.mask).count('1')

    def count_stars(self):
        return bin(self.mask).count('1')

    def can_equal(self, target_val, target_mask=0xFFFFFFFF):
        # Returns True if this TritWord can match target_val on target_mask
        # If any known bit differs from target_val on target_mask, returns False (SOUND CERTIFICATE!)
        diff = (self.val ^ target_val) & target_mask & (~self.mask)
        return diff == 0

    def rotr(self, n):
        v = ((self.val >> n) | (self.val << (32 - n))) & 0xFFFFFFFF
        m = ((self.mask >> n) | (self.mask << (32 - n))) & 0xFFFFFFFF
        return TritWord(v, m)

    def __xor__(self, other):
        # 0 ^ 0 = 0, 0 ^ 1 = 1, 1 ^ 1 = 0
        # anything with * is *
        new_mask = self.mask | other.mask
        new_val = (self.val ^ other.val) & (~new_mask)
        return TritWord(new_val, new_mask)

    def __invert__(self):
        return TritWord((~self.val) & (~self.mask), self.mask)

    def __and__(self, other):
        # 0 & anything = 0 (even with *!)
        # 1 & 1 = 1
        # * & 1 = *
        # * & * = *
        known_zeros = ((~self.val) & (~self.mask)) | ((~other.val) & (~other.mask))
        known_ones = (self.val & (~self.mask)) & (other.val & (~other.mask))
        new_mask = (~(known_zeros | known_ones)) & 0xFFFFFFFF
        new_val = known_ones
        return TritWord(new_val, new_mask)

    def __or__(self, other):
        known_ones = (self.val & (~self.mask)) | (other.val & (~other.mask))
        known_zeros = ((~self.val) & (~self.mask)) & ((~other.val) & (~other.mask))
        new_mask = (~(known_zeros | known_ones)) & 0xFFFFFFFF
        new_val = known_ones
        return TritWord(new_val, new_mask)

    def add(self, other):
        # Bit-level carry propagation:
        # z_i = x_i ^ y_i ^ c_i
        # c_{i+1} = Maj(x_i, y_i, c_i)
        val_z = 0
        mask_z = 0
        # carry: 0 = known 0, 1 = known 1, 2 = unknown (*)
        c_state = 0 # c_0 = 0

        for i in range(32):
            xi_star = (self.mask >> i) & 1
            yi_star = (other.mask >> i) & 1
            xi_val  = (self.val >> i) & 1
            yi_val  = (other.val >> i) & 1

            # Determine z_i
            if xi_star or yi_star or c_state == 2:
                # Can z_i be determined?
                # If all three are known, yes. If any is *, can it be constant?
                # In XOR, if ANY input is *, output is *!
                mask_z |= (1 << i)
            else:
                zi = xi_val ^ yi_val ^ c_state
                if zi: val_z |= (1 << i)

            # Determine c_{i+1} = Maj(x_i, y_i, c_i)
            # Check carry kill: x=0, y=0 -> c_{i+1} = 0 (even if c_i = *!)
            if not xi_star and not yi_star and xi_val == 0 and yi_val == 0:
                c_state = 0
            # Check carry gen: x=1, y=1 -> c_{i+1} = 1 (even if c_i = *!)
            elif not xi_star and not yi_star and xi_val == 1 and yi_val == 1:
                c_state = 1
            # Check carry propagate: x^y = 1
            elif not xi_star and not yi_star and (xi_val ^ yi_val) == 1:
                # c_{i+1} = c_i
                pass # c_state remains same
            else:
                # One of inputs is *
                # Can c_{i+1} be determined?
                # If c_i == 0 and (x=0 or y=0), but one is * -> can be 0 or 1 -> *
                # If c_i == 1 and (x=1 or y=1), but one is * -> can be 0 or 1 -> *
                c_state = 2

        return TritWord(val_z, mask_z)

def Ch_trit(x, y, z):
    return (x & y) ^ ((~x) & z)

def Maj_trit(x, y, z):
    return (x & y) ^ (x & z) ^ (y & z)

def Sigma0_trit(x):
    return x.rotr(2) ^ x.rotr(13) ^ x.rotr(22)

def Sigma1_trit(x):
    return x.rotr(6) ^ x.rotr(11) ^ x.rotr(25)

def sigma0_trit(x):
    return x.rotr(7) ^ x.rotr(18) ^ TritWord(x.val >> 3, (x.mask >> 3) | 0xE0000000)

def sigma1_trit(x):
    return x.rotr(17) ^ x.rotr(19) ^ TritWord(x.val >> 10, (x.mask >> 10) | 0xFFC00000)

K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]

H_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]

def run_trit_experiment(unknown_bits=4):
    print(f"\n=======================================================")
    print(f"  RUNNING TRIT PROPAGATION EXPERIMENT: {unknown_bits} UNKNOWN NONCE BITS (Interval Size N = 2^{unknown_bits} = {1 << unknown_bits})")
    print(f"=======================================================")
    
    # Header words 0, 1, 2
    W = [TritWord.from_const(0x12345678), TritWord.from_const(0x23456789), TritWord.from_const(0x3456789a)]
    
    # Nonce W3 has unknown_bits varying bits
    W.append(TritWord.from_interval_prefix(0x10000000, unknown_bits))
    W.append(TritWord.from_const(0x80000000))
    for _ in range(10): W.append(TritWord.from_const(0))
    W.append(TritWord.from_const(0x00000280))
    
    # Expand W to 64 words
    for t in range(16, 64):
        s0 = sigma0_trit(W[t-15])
        s1 = sigma1_trit(W[t-2])
        wt = W[t-16].add(s0).add(W[t-7]).add(s1)
        W.append(wt)
        
    print("Message Schedule W[t] known bits (out of 32):")
    for t in [3, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 30, 40, 50, 60]:
        print(f"  W[{t:2d}]: {W[t].count_known():2d} known bits, {W[t].count_stars():2d} unknown (*)")

    # Run Hash 1 Block 2
    state = [TritWord.from_const(H_INIT[i]) for i in range(8)]
    print("\nHash 1 Working State a..h known bits:")
    for t in range(64):
        T1 = state[7].add(Sigma1_trit(state[4])).add(Ch_trit(state[4], state[5], state[6])).add(TritWord.from_const(K[t])).add(W[t])
        T2 = Sigma0_trit(state[0]).add(Maj_trit(state[0], state[1], state[2]))
        
        h_new = state[6]
        g_new = state[5]
        f_new = state[4]
        e_new = state[3].add(T1)
        d_new = state[2]
        c_new = state[1]
        b_new = state[0]
        a_new = T1.add(T2)
        state = [a_new, b_new, c_new, d_new, e_new, f_new, g_new, h_new]
        
        if t in [3, 4, 5, 6, 7, 8, 9, 10, 15, 20, 30, 63]:
            known_total = sum(s.count_known() for s in state)
            print(f"  Round {t:2d}: Total known bits = {known_total:3d} / 256 ({known_total/256*100:5.1f}%) | a: {state[0].count_known():2d}, e: {state[4].count_known():2d}")

if __name__ == "__main__":
    for ub in [1, 2, 4, 8]:
        run_trit_experiment(ub)
