# STAGE 9 — ROUTE G: EXACT SEARCH USING THE SECOND HASH STRUCTURE

## 1. Executive Summary & Objective

In Bitcoin Proof-of-Work, the second hash input is a 32-byte digest $H^{(1)}(n)$ produced by the first hash.
Because the second hash message has fixed length (32 bytes), only Block 0 is hashed; Block 1 is never executed.
Route G investigated whether the first-hash output space $\{H^{(1)}(n) : n \in [0, N-1]\}$ can be symbolically grouped or clustered in an exact state graph (prefix trie / DAG) to solve multiple candidates jointly rather than hashing each independently.

### Conclusion & Classification
$$\boxed{\mathbf{ROUTE\ G:\ KILLED}}$$
**Result**: Pseudo-random cryptographic uniformity of the first hash makes state collisions effectively non-existent. Across 50,000 candidates, exactly 50,000 distinct $W_0$ words were observed (0 collisions, 0.000% sharing). The fundamental algorithmic gain is **1.000000×**, while prefix trie construction adds substantial memory and runtime overhead.

---

## 2. Mathematical Formulation & Collision Probability

Let $N$ denote the number of candidate nonces evaluated in a batch.
Each nonce produces an intermediate 256-bit hash:
$$H^{(1)}(n) = (W_0, W_1, \dots, W_7) \in (\mathbb{F}_2^{32})^8$$
Because SHA-256 satisfies the Strict Avalanche Criterion (SAC) with near-ideal pseudo-randomness, the outputs are modeled as independent, uniformly distributed random 256-bit variables with min-entropy:
$$H_\infty(H^{(1)}) \approx 256 \text{ bits}$$

### Expected Sharing in the Second Hash
To share the execution of round $t$ of the second hash across two nonces, they must share the message words $W_0, \dots, W_t$.
- For round 0 ($t=0$): requires $W_0(n_1) = W_0(n_2)$ (a 32-bit collision).
- By the Birthday Paradox, the expected number of pairwise collisions in $W_0$ across $N$ candidates is:
  $$\mathbb{E}[\text{Collisions}] = \binom{N}{2} 2^{-32} = \frac{N(N-1)}{2 \times 2^{32}} = \frac{N(N-1)}{8.59 \times 10^9}$$

### Theoretical Collision Counts:
- For $N = 1,000$: $\mathbb{E} = 0.000116$ collisions.
- For $N = 10,000$: $\mathbb{E} = 0.0116$ collisions (over 98.8% probability of zero collisions).
- For $N = 50,000$: $\mathbb{E} = 0.291$ collisions.

For round 1 ($t=1$): requires a 64-bit collision in $(W_0, W_1)$, where collision probability is $2^{-64} \approx 5.4 \times 10^{-20}$.

---

## 3. Empirical Experimental Results

We evaluated batches $N \in \{100, 1000, 10000, 50000\}$ candidates on historical block headers ([stage9/route_g_second_hash/second_hash_search.py](file:///d:/crypto2/stage9/route_g_second_hash/second_hash_search.py)):

| Candidates ($N$) | Distinct $W_0$ Count | Merged States ($N - |W_0|$) | Merge Ratio | Distinct Full Hashes | Approx Trie Memory | Ops Saved / Cand | Fundamental Gain |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$N = 100$** | 100 | 0 | **0.000%** | 100 | 6.25 KB | 0.0000 ops | **1.000000×** |
| **$N = 1,000$** | 1,000 | 0 | **0.000%** | 1,000 | 62.50 KB | 0.0000 ops | **1.000000×** |
| **$N = 10,000$** | 10,000 | 0 | **0.000%** | 10,000 | 625.00 KB | 0.0000 ops | **1.000000×** |
| **$N = 50,000$** | 50,000 | 0 | **0.000%** | 50,000 | 3,125.00 KB | 0.0000 ops | **1.000000×** |

### Evaluation
Across 50,000 candidates:
- Exactly 50,000 distinct $W_0$ words occurred.
- Zero state mergers occurred at round 0.
- Zero state mergers occurred at round 1.
- Operations saved = 0.
- Fundamental Gain = **1.000000×**.
Route G is **KILLED**.
