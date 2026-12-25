# Stage 68: Message-Schedule Dependency Graph Compression

- **Outcome:** `PASS`
- **Hypothesis Status:** `FALSIFIED`
- **P1 Chunk 2 Taint:** 46 NONCE / 2 HEADER / 0 CONST
- **P2 Chunk 1 Taint:** 48 NONCE / 0 CONST
- **Duplicate sigma0/sigma1 CSE Ops Saved:** `0`
- **Exactness Verified:** `True`

## Findings
DAG taint analysis shows W[0..63] has 46 nonce-tainted and 2 header-invariant expanded words (saturated with 4/4 nonce deps at W[34]). Pass 2 U[0..63] has 48/48 nonce-tainted words (saturated at U[32]). Because sigma0(W[i-15]) and sigma1(W[i-2]) map each index bijectively at distinct offsets, duplicate CSE hits = 0 (additional ops eliminated: 0, FALSIFIED).
