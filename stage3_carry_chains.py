import struct
import random

# Experiment 3: Detailed carry-chain behavior in SHA-256 additions
# T1 = h + Sigma1(e) + Ch(e, f, g) + K[t] + W[t]
# Each round performs:
# 1. T1 = (((h + Sigma1(e)) + Ch(e, f, g)) + K[t]) + W[t]  (4 modular additions)
# 2. T2 = Sigma0(a) + Maj(a, b, c)                         (1 modular addition)
# 3. a_{t+1} = T1 + T2                                      (1 modular addition)
# 4. e_{t+1} = d + T1                                       (1 modular addition)
# Total: 7 modular additions per round!

def analyze_carry_chains():
    print("=" * 70)
    print("EXPERIMENT 3: CARRY CHAIN FREEDOM AND CONSTRAINT DISSIPATION")
    print("=" * 70)
    
    # Let x vary in an interval [L, R], and y be a constant.
    # We want to know:
    # 1. How many carry patterns (c_0, ..., c_31) are possible?
    # 2. Can carry kill/generate isolate any bit of z = x + y?
    
    for width_bits in [1, 2, 4, 8, 16]:
        N = 1 << width_bits
        L = 0x12345678 & ~((1 << width_bits) - 1)
        R = L + N - 1
        y = 0x9abcdef0
        
        carries_seen = set()
        z_values = set()
        
        # Track for each bit position i in 0..31:
        # what are the possible values of c_i and z_i?
        c_possibilities = [set() for _ in range(33)]
        z_possibilities = [set() for _ in range(32)]
        
        for x in range(L, R + 1):
            c = 0
            carry_vec = []
            z = 0
            for i in range(32):
                xi = (x >> i) & 1
                yi = (y >> i) & 1
                zi = xi ^ yi ^ c
                z |= (zi << i)
                c_possibilities[i].add(c)
                z_possibilities[i].add(zi)
                c = (xi & yi) | (c & (xi ^ yi))
            c_possibilities[32].add(c)
            z_values.add(z)
            
        # Count bits of z that are fixed (deterministic)
        fixed_z_bits = sum(1 for p in z_possibilities if len(p) == 1)
        fixed_c_bits = sum(1 for p in c_possibilities if len(p) == 1)
        
        print(f"Interval width N = 2^{width_bits:2d} ({N:5d}):")
        print(f"  Fixed bits in sum z:    {fixed_z_bits:2d} / 32 bits (Free bits = {32 - fixed_z_bits:2d})")
        print(f"  Fixed carry bits:       {fixed_c_bits:2d} / 33 carries")
        print(f"  Total sum outputs |z|:  {len(z_values):5d}")

def test_multi_addition_carry():
    print("\n" + "=" * 70)
    print("EXPERIMENT 4: CARRY IN ROUND-3 MULTI-OPERAND ADDITION")
    print("=" * 70)
    # In round 3:
    # T1 = h + Sigma1(e) + Ch(e, f, g) + K[3] + W[3]
    # Here h, e, f, g are CONSTANTS (from header block 2 initial state H_INIT)
    # Let C_const = (h + Sigma1(e) + Ch(e, f, g) + K[3]) mod 2^32
    # Then T1 = (C_const + W[3]) mod 2^32 !
    # In Round 3, T1 is an EXACT single modular addition of a constant and W[3]!
    
    # Let's test: for an interval of nonces [L, R], what is the exact distribution of T1?
    # Nonce n in [L, R].
    # In Bitcoin: W[3] = bswap32(n).
    
    def bswap32(x):
        return struct.unpack(">I", struct.pack("<I", x))[0]

    for width_bits in [1, 2, 4, 8, 16]:
        N = 1 << width_bits
        L = 0
        R = N - 1
        
        # When n varies in [0, 2^width_bits - 1]:
        # bswap32(n) varies in the HIGH byte!
        # Specifically: (n & 0xff) << 24.
        w3_vals = [bswap32(n) for n in range(L, R + 1)]
        
        # Check bits of W3 that are fixed
        w3_fixed = [set((w >> i) & 1 for w in w3_vals) for i in range(32)]
        num_w3_fixed = sum(1 for s in w3_fixed if len(s) == 1)
        
        print(f"Nonce range [0, 2^{width_bits}-1]: W[3] has {num_w3_fixed} fixed bits, {32 - num_w3_fixed} variable bits.")
        print(f"  Variable bit positions in W[3]: {[i for i in range(32) if len(w3_fixed[i]) > 1]}")

if __name__ == "__main__":
    analyze_carry_chains()
    test_multi_addition_carry()
