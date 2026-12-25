import struct

# Investigation of Bit Propagation with Real Bitcoin Nonce Layout
# Bitcoin nonce n in [0, N-1], stored little-endian in header bytes 76..79
# In big-endian W[3], n's bytes are reversed: byte 0 of n is at bits 24..31 of W[3]

def rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def bswap32(x):
    return struct.unpack(">I", struct.pack("<I", x))[0]

def test_real_nonce_bit_diffusion():
    print("=" * 70)
    print("EXPERIMENT 5: EXACT BIT DIFFUSION OF BITCOIN NONCE ACROSS ROUNDS")
    print("=" * 70)
    
    # We will test an interval of nonces: N = 2, 4, 16, 256
    # For each round t in 0..64, we will compute the EXACT state for all nonces in the interval,
    # and count exactly how many bits in the 256-bit state (a, b, c, d, e, f, g, h) are 100% CONSTANT!
    
    from verify_theory import sha256_compress, expand_message, H_INIT, K
    
    # Standard Bitcoin Genesis midstate and block 2 header prefix
    midstate = H_INIT[:]
    W_base = [0x12345678, 0x23456789, 0x3456789a]
    
    for n_bits in [1, 2, 4, 8]:
        N = 1 << n_bits
        print(f"\n--- Testing Nonce Interval [0, {N-1}] ({N} nonces, {n_bits} varying bits) ---")
        
        # Collect histories for all N nonces
        all_histories = []
        for n in range(N):
            w3 = bswap32(n)
            W = [W_base[0], W_base[1], W_base[2], w3, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
            for t in range(16, 64):
                from verify_theory import sigma0, sigma1
                W[t] = (W[t-16] + sigma0(W[t-15]) + W[t-7] + sigma1(W[t-2])) & 0xFFFFFFFF
            out, hist = sha256_compress(midstate, W)
            all_histories.append(hist)
            
        # For each round t in 0..64:
        print("Round | Const Bits a | Const Bits e | Total Const State Bits (out of 256) | Entropy %")
        for t in range(0, 15):
            # Check constant bits across all nonces
            const_bits_per_word = []
            for w in range(8):
                vals = [all_histories[n][t][w] for n in range(N)]
                # bit i is constant if all vals have the same bit i
                num_const = sum(1 for i in range(32) if len(set((v >> i) & 1 for v in vals)) == 1)
                const_bits_per_word.append(num_const)
            total_const = sum(const_bits_per_word)
            entropy_pct = (256 - total_const) / 256.0 * 100.0
            print(f"  {t:2d}  |     {const_bits_per_word[0]:2d}/32    |     {const_bits_per_word[4]:2d}/32    |              {total_const:3d}/256 ({total_const/256*100:5.1f}%)         |   {entropy_pct:5.1f}%")
        
        # Also check rounds 16, 20, 32, 60, 61, 64
        for t in [16, 20, 32, 60, 61, 64]:
            const_bits_per_word = []
            for w in range(8):
                vals = [all_histories[n][t][w] for n in range(N)]
                num_const = sum(1 for i in range(32) if len(set((v >> i) & 1 for v in vals)) == 1)
                const_bits_per_word.append(num_const)
            total_const = sum(const_bits_per_word)
            entropy_pct = (256 - total_const) / 256.0 * 100.0
            print(f"  {t:2d}  |     {const_bits_per_word[0]:2d}/32    |     {const_bits_per_word[4]:2d}/32    |              {total_const:3d}/256 ({total_const/256*100:5.1f}%)         |   {entropy_pct:5.1f}%")

if __name__ == "__main__":
    test_real_nonce_bit_diffusion()
