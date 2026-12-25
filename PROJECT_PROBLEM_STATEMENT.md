# Project Problem Statement

## 1. Context & Background

The Bitcoin blockchain network relies on Proof-of-Work (PoW) consensus to secure transactions. Proof-of-Work requires miners to repeatedly compute the double SHA-256 hash function $\text{SHA256d}(H, n) = \text{SHA256}(\text{SHA256}(H \parallel n))$ over an 80-byte header $H$ and a 32-bit candidate nonce $n \in [0, 2^{32}-1]$. The computation succeeds when the resulting 256-bit digest satisfies a strict numerical difficulty target predicate:

$$\text{SHA256d}(H, n) \le T$$

Globally, Bitcoin mining operations evaluate trillions of nonces per second, consuming gigawatts of electrical power. The computational workload per candidate in standard implementations requires evaluating two full block compression passes (Pass 1 and Pass 2), comprising 128 compression rounds and 96 message expansion words, totaling **4,688 32-bit arithmetic operations per candidate nonce**.

---

## 2. The Computational Problem

In standard direct evaluation of SHA-256d:
1. **Redundant Re-evaluation**: Mining engines traditionally re-evaluate the full message schedule and compression pipeline for every candidate nonce $n$, treating each nonce evaluation as an independent 4,688-operation task.
2. **High Operation Floor**: Even when midstate optimization is applied to Chunk 1 of Pass 1 (saving Chunk 1 work), Chunk 2 of Pass 1 and the entirety of Pass 2 are re-evaluated from scratch for every candidate nonce.
3. **Hardware Burden**: Reducing power consumption currently relies heavily on physical manufacturing process nodes (e.g., 3nm ASICs) rather than fundamental algorithmic work elimination.

---

## 3. The Research Challenge

The central research challenge investigated by crypto2 is:

> **Is SHA-256d candidate evaluation an irreducible $O(N \times 4688)$ operation task, or do structural invariants in Bitcoin block headers and SHA-256 message expansion allow exact mathematical factorization, reducing the arithmetic work required per candidate nonce?**

### Key Challenges & Cryptographic Constraints:
* **Diffusion & Pseudorandomness**: SHA-256 is designed to exhibit full avalanche effects, where changing a single bit in the nonce completely alters subsequent compression round states and final digest outputs.
* **Preimage Resistance**: The function cannot be inverted or shortcut via analytical reverse mapping.
* **Exactness Requirement**: Any optimization or factorization must guarantee 100% exactness. Approximations or heuristic filter drops that miss valid nonces (False Negatives) or accept invalid nonces (False Positives) render the miner invalid.
* **Overhead Accounting**: Any algebraic precomputation introduces a setup overhead. The factorization is only computationally advantageous if:

$$\text{Gross Operations Saved per Candidate} \times N > \text{Setup Overhead}$$

---

## 4. Specific Research Objectives

To address this challenge, the project set out to answer five fundamental questions:
1. Can symbolic or decision diagram representations (BDDs, SAT, ANF) represent SHA-256d candidate evaluation sublinearly?
2. Can message schedule expansion in Chunk 2 be factorized using structural padding invariants?
3. Can intermediate round states or predicates be shared across nonces?
4. What is the theoretical and practical maximum arithmetic operation reduction (CCF) achievable?
5. How do physical energy optimization and hardware vectorization relate to genuine algorithmic compression?
