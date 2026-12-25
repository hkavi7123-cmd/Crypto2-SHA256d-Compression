import struct
import os

# SHA-256 Constants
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

def rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def Ch(x, y, z):
    return (x & y) ^ (~x & z)

def Maj(x, y, z):
    return (x & y) ^ (x & z) ^ (y & z)

def Sigma0(x):
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)

def Sigma1(x):
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)

def sigma0(x):
    return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3)

def sigma1(x):
    return rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10)

def sha256_compress(state_in, W):
    a, b, c, d, e, f, g, h = state_in
    history = []
    history.append((a, b, c, d, e, f, g, h))
    for t in range(64):
        T1 = (h + Sigma1(e) + Ch(e, f, g) + K[t] + W[t]) & 0xFFFFFFFF
        T2 = (Sigma0(a) + Maj(a, b, c)) & 0xFFFFFFFF
        h = g
        g = f
        f = e
        e = (d + T1) & 0xFFFFFFFF
        d = c
        c = b
        b = a
        a = (T1 + T2) & 0xFFFFFFFF
        history.append((a, b, c, d, e, f, g, h))
    out = [
        (state_in[0] + a) & 0xFFFFFFFF,
        (state_in[1] + b) & 0xFFFFFFFF,
        (state_in[2] + c) & 0xFFFFFFFF,
        (state_in[3] + d) & 0xFFFFFFFF,
        (state_in[4] + e) & 0xFFFFFFFF,
        (state_in[5] + f) & 0xFFFFFFFF,
        (state_in[6] + g) & 0xFFFFFFFF,
        (state_in[7] + h) & 0xFFFFFFFF,
    ]
    return out, history

def expand_message(block_bytes):
    W = list(struct.unpack(">16I", block_bytes)) + [0]*48
    for t in range(16, 64):
        s0 = sigma0(W[t-15])
        s1 = sigma1(W[t-2])
        W[t] = (W[t-16] + s0 + W[t-7] + s1) & 0xFFFFFFFF
    return W

def test_delay_line_identities():
    import random
    print("--- 1. Testing Delay-Line Exact Algebraic Identities on 10,000 Random Blocks ---")
    for trial in range(10000):
        block = os.urandom(64)
        W = expand_message(block)
        state_in = [random.randint(0, 0xFFFFFFFF) for _ in range(8)]
        out, hist = sha256_compress(state_in, W)

        # Check delay line properties:
        # hist[t] has state (a_t, b_t, c_t, d_t, e_t, f_t, g_t, h_t) after round t
        # End of round 63 is hist[64]
        a64, b64, c64, d64, e64, f64, g64, h64 = hist[64]

        # Check:
        # h64 == e61
        e61 = hist[61][4]
        assert h64 == e61, f"Mismatch h64 vs e61: {h64} vs {e61}"

        # g64 == e62
        e62 = hist[62][4]
        assert g64 == e62, f"Mismatch g64 vs e62: {g64} vs {e62}"

        # f64 == e63
        e63 = hist[63][4]
        assert f64 == e63, f"Mismatch f64 vs e63: {f64} vs {e63}"

        # d64 == a61
        a61 = hist[61][0]
        assert d64 == a61, f"Mismatch d64 vs a61: {d64} vs {a61}"

        # c64 == a62
        a62 = hist[62][0]
        assert c64 == a62, f"Mismatch c64 vs a62: {c64} vs {a62}"

        # b64 == a63
        a63 = hist[63][0]
        assert b64 == a63, f"Mismatch b64 vs a63: {b64} vs {a63}"

        # Feed forward output:
        H7 = out[7]
        assert H7 == (state_in[7] + e61) & 0xFFFFFFFF

        H6 = out[6]
        assert H6 == (state_in[6] + e62) & 0xFFFFFFFF

        H5 = out[5]
        assert H5 == (state_in[5] + e63) & 0xFFFFFFFF

        H3 = out[3]
        assert H3 == (state_in[3] + a61) & 0xFFFFFFFF

        H2 = out[2]
        assert H2 == (state_in[2] + a62) & 0xFFFFFFFF

        H1 = out[1]
        assert H1 == (state_in[1] + a63) & 0xFFFFFFFF

        # Test modular equivalence for all bit-lengths k in [1, 32]:
        for k in range(1, 33):
            M = (1 << k) - 1 if k < 32 else 0xFFFFFFFF
            target_const = (-state_in[7]) & M
            h7_zero_k = ((H7 & M) == 0)
            e61_match_k = ((e61 & M) == target_const)
            assert h7_zero_k == e61_match_k, f"Bit length {k} failed!"

    print("SUCCESS: All delay-line equations and all 32 bit-length modular equivalences verified mathematically!")

def test_nonce_avalanche():
    print("\n--- 2. Testing Nonce Difference Avalanche Across Rounds ---")
    import random
    # Bitcoin Block 2 header layout
    # Nonce is in W[3]
    midstate = H_INIT[:]
    diff_hamming = [0.0]*65
    trials = 1000

    for _ in range(trials):
        header_base = bytearray(os.urandom(64))
        # Word 3 is bytes 12..15
        n0 = random.randint(0, 0xFFFFFFFE)
        n1 = n0 + 1

        # Format block 2
        # In Bitcoin: W0..W2 from header bytes 64..75, W3 is nonce (bytes 76..79)
        W_base = [random.randint(0, 0xFFFFFFFF) for _ in range(3)]
        # Bitcoin stores nonce in little endian in byte stream, which bswap32 converts:
        # n is uint32_t, byte 76 is n & 0xff (which becomes MSB in big-endian unpack)
        # Let's use exact bswap32
        def bswap(x):
            return struct.unpack(">I", struct.pack("<I", x))[0]

        w3_0 = bswap(n0)
        w3_1 = bswap(n1)

        W0 = [W_base[0], W_base[1], W_base[2], w3_0, 0x80000000] + [0]*10 + [0x00000280]
        W1 = [W_base[0], W_base[1], W_base[2], w3_1, 0x80000000] + [0]*10 + [0x00000280]

        # Expand W0, W1
        W0 += [0]*48
        W1 += [0]*48
        for t in range(16, 64):
            W0[t] = (W0[t-16] + sigma0(W0[t-15]) + W0[t-7] + sigma1(W0[t-2])) & 0xFFFFFFFF
            W1[t] = (W1[t-16] + sigma0(W1[t-15]) + W1[t-7] + sigma1(W1[t-2])) & 0xFFFFFFFF

        out0, h0 = sha256_compress(midstate, W0)
        out1, h1 = sha256_compress(midstate, W1)

        for t in range(65):
            # Compute total Hamming distance across the 8 state words (256 bits)
            dist = 0
            for w in range(8):
                diff = h0[t][w] ^ h1[t][w]
                dist += bin(diff).count('1')
            diff_hamming[t] += dist

    print("Round | Mean Hamming Distance (out of 256 bits) between n and n+1:")
    for t in [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 20, 32, 48, 64]:
        mean_hd = diff_hamming[t] / trials
        pct = (mean_hd / 256.0) * 100.0
        print(f"  Round {t:2d}: {mean_hd:6.2f} bits ({pct:5.1f}%)")

if __name__ == "__main__":
    test_delay_line_identities()
    test_nonce_avalanche()
