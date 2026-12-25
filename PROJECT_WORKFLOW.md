# Project Workflow

## Step-by-Step Execution Workflow

```
Bitcoin Header Template
       │
       ▼
Nonce Candidate Generation (N = 16 to 4,096 per batch)
       │
       ▼
SHA-256d Baseline Computation (4,688 ops / candidate reference)
       │
       ▼
Identify Reusable Invariant Computation (Header Chunk 1 Midstate & Chunk 2 Zero Padding)
       │
       ▼
Second-Order Message-Schedule Factorization (Stage 57 Setup: 57 header precomputations)
       │
       ▼
Candidate-Specific Residual Schedule Expansion (Words W[18..32] expanded at 1–7 ops / word)
       │
       ▼
Exact Reconstruction of Chunk 2 Message Schedule & Compression Rounds
       │
       ▼
Independent Oracle Comparison (Zero Mismatch Gate: states, digests, predicates)
       │
       ▼
Strict Operation Accounting (Gross: 151 ops saved / candidate, Setup: 57 ops charged)
       │
       ▼
Final Verified Result (CCF = 1.033275, Scaling Alpha = 0.967797, Net Ops Saved = 4,941,426)
```

---

## Detailed Step Descriptions

### 1. Bitcoin Header Input
* Input 80-byte Bitcoin block header template containing 76 invariant header bytes (version, prevhash, merkle root, timestamp, bits).

### 2. Nonce Candidates
* Candidate 32-bit nonces $n \in [0, N-1]$ inserted into bytes 76–79 of Block Header Chunk 2.

### 3. SHA-256d Baseline
* Establish canonical reference trace using direct SHA-256d double hashing (4,688 32-bit operations per candidate).

### 4. Identify Reusable Computation
* Extract invariant midstate for Pass 1 Chunk 1 (64 bytes header constant).
* Analyze Pass 1 Chunk 2 zero-padding structure ($W[5..14] = 0$).

### 5. Factorization
* Precompute first-order schedule constants $W[16], W[17]$ and second-order constants $K_{18}, K_{19}, K_{31}, K_{32}$ during header setup (57 setup operations).

### 6. Candidate-Specific Residual
* Evaluate candidate-dependent terms ($\sigma_0(W[3])$) and combine with precomputed constants to form residual schedule expansion for words $W[18..32]$.

### 7. Exact Reconstruction
* Reconstruct full 64-word Chunk 2 message schedule and execute 64 compression rounds plus feed-forward addition.

### 8. Independent Oracle Comparison
* Compare factorized output against canonical reference oracle (`sha256d_reference`) to confirm zero reconstruction, state, digest, or predicate mismatches.

### 9. Operation Accounting
* Compute gross operations saved (151 ops/cand), charge header setup cost (57 ops/header), and evaluate net operation reduction across batch sweep $N$.

### 10. Final Verified Result
* Synthesize cumulative metrics: Maximum Engine CCF = 1.033275, Scaling Alpha = 0.967797, Cumulative Net Operations Eliminated = 4,941,426 net ops across 32,736 candidate evaluations.
