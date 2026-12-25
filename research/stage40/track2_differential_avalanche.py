"""STAGE 40 - TRACK 2: Exact Differential-State Grouping & Sparse Residual Propagation.
Measures the cryptographic avalanche growth of state differentials Delta(r) round by round
for single-bit nonce perturbations (n' = n ^ (1 << bit)).
Determines whether differential sparsity can be exploited for computational compression.
"""

import numpy as np
import json
import struct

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

def sha256_chunk_trace(midstate, W):
    state = list(midstate)
    trace = [list(state)]
    for t in range(64):
        a, b, c, d, e, f, g, h = state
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
        state = [a, b, c, d, e, f, g, h]
        trace.append(list(state))
    return trace

def build_W(nonce):
    W = [0] * 64
    W[0] = 0x24118743  # arbitrary fixed header words
    W[1] = 0x67fa0912
    W[2] = 0x17021ec5
    W[3] = nonce
    W[4] = 0x80000000
    W[15] = 0x00000280
    for t in range(16, 64):
        W[t] = (sigma1(W[t-2]) + W[t-7] + sigma0(W[t-15]) + W[t-16]) & 0xFFFFFFFF
    return W

def measure_differential_avalanche(num_samples: int = 500):
    midstate = [
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    ]
    rng = np.random.default_rng(12345)
    nonces = rng.integers(0, 0xFFFFFFFF, size=num_samples, dtype=np.uint32)

    round_diffs = np.zeros(65, dtype=np.float64)

    for n in nonces:
        n = int(n)
        # 1-bit flip at bit 0
        n_prime = n ^ 1

        W1 = build_W(n)
        W2 = build_W(n_prime)

        trace1 = sha256_chunk_trace(midstate, W1)
        trace2 = sha256_chunk_trace(midstate, W2)

        for r in range(65):
            s1 = trace1[r]
            s2 = trace2[r]
            hd = sum(bin(w1 ^ w2).count('1') for w1, w2 in zip(s1, s2))
            round_diffs[r] += hd

    round_diffs /= num_samples

    # Find saturation round (round where hamming distance >= 120 bits)
    sat_round = -1
    sparse_rounds = []
    for r in range(65):
        if round_diffs[r] <= 10.0:
            sparse_rounds.append(r)
        if round_diffs[r] >= 120.0 and sat_round == -1:
            sat_round = r

    result = {
        "num_samples": num_samples,
        "round_diffs": [round(float(d), 2) for d in round_diffs[:20]],
        "sparse_rounds_count": len(sparse_rounds),
        "saturation_round": sat_round,
        "round_64_hamming_distance": float(round_diffs[64])
    }
    return result

if __name__ == "__main__":
    res = measure_differential_avalanche()
    print("Track 2 - Differential Avalanche Experiment:")
    print(json.dumps(res, indent=2))
