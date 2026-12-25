# Script to analyze the exact dependency of W_t on w = W_3
import struct

def rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def sigma0(x):
    return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3)

def sigma1(x):
    return rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10)

def test_w_derivatives():
    W_base = [0x11111111, 0x22222222, 0x33333333]
    # W0, W1, W2
    w0 = 100
    w1 = w0 + 1

    def make_W(w):
        W = [W_base[0], W_base[1], W_base[2], w, 0x80000000] + [0]*10 + [0x00000280] + [0]*48
        for t in range(16, 64):
            W[t] = (W[t-16] + sigma0(W[t-15]) + W[t-7] + sigma1(W[t-2])) & 0xFFFFFFFF
        return W

    W_a = make_W(w0)
    W_b = make_W(w1)

    print("Index | Diff (W_b - W_a) mod 2^32 | XOR Diff (W_b ^ W_a)")
    for t in range(32):
        d_mod = (W_b[t] - W_a[t]) & 0xFFFFFFFF
        d_xor = W_b[t] ^ W_a[t]
        print(f"W[{t:2d}] | mod: 0x{d_mod:08x} ({d_mod:10d}) | xor: 0x{d_xor:08x}")

if __name__ == "__main__":
    test_w_derivatives()
