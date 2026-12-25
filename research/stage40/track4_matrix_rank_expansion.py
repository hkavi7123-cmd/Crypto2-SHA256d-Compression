"""STAGE 40 - TRACK 4: Multi-Candidate Matrix Rank Expansion over GF(2).
Measures the algebraic rank over GF(2) of the N x 256 state matrix S^(r) for N = 256 candidates
as a function of round r in SHA-256 Block 1.
Determines whether low-rank or factorized tensor transformations can represent multi-candidate work.
"""

import numpy as np
import json
try:
    from .track2_differential_avalanche import sha256_chunk_trace, build_W
except ImportError:
    try:
        from research.stage40.track2_differential_avalanche import sha256_chunk_trace, build_W
    except ImportError:
        from track2_differential_avalanche import sha256_chunk_trace, build_W

def gf2_rank(matrix: np.ndarray) -> int:
    """Computes the matrix rank over GF(2) using Gaussian elimination."""
    A = matrix.copy() % 2
    nrows, ncols = A.shape
    rank = 0
    for col in range(ncols):
        # Find pivot in col at or below rank
        pivot_row = -1
        for row in range(rank, nrows):
            if A[row, col] == 1:
                pivot_row = row
                break
        if pivot_row == -1:
            continue
        # Swap rows
        A[[rank, pivot_row]] = A[[pivot_row, rank]]
        # Eliminate below and above
        for row in range(nrows):
            if row != rank and A[row, col] == 1:
                A[row] ^= A[rank]
        rank += 1
        if rank == nrows:
            break
    return rank

def measure_matrix_rank_expansion():
    midstate = [
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    ]
    N = 256  # 256 candidates, 256 state bits -> maximum rank is 256
    nonces = [n for n in range(N)]

    # Collect traces
    traces = []
    for n in nonces:
        W = build_W(n)
        trace = sha256_chunk_trace(midstate, W)
        traces.append(trace)

    ranks_by_round = []
    # Test rounds 0 to 16
    for r in range(17):
        # Construct N x 256 binary matrix
        mat = np.zeros((N, 256), dtype=np.uint8)
        for i in range(N):
            state_words = traces[i][r]
            # Convert 8 words to 256 bits
            bit_idx = 0
            for w in state_words:
                for b in range(32):
                    mat[i, bit_idx] = (w >> (31 - b)) & 1
                    bit_idx += 1
        r_rank = gf2_rank(mat)
        ranks_by_round.append(r_rank)

    return {
        "candidate_count_N": N,
        "state_dimension": 256,
        "ranks_by_round": {f"round_{r}": ranks_by_round[r] for r in range(17)},
        "full_rank_achieved_round": ranks_by_round.index(256) if 256 in ranks_by_round else -1
    }

if __name__ == "__main__":
    res = measure_matrix_rank_expansion()
    print("Track 4 - Matrix Rank Expansion over GF(2):")
    print(json.dumps(res, indent=2))
