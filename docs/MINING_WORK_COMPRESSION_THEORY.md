# STRICT BITCOIN MINING WORK COMPRESSION — MATHEMATICAL THEORY & FALSIFICATION PROOFS

**Document:** Mathematical Theory, Formulations, and Falsification Proofs for Mining-Work Layer Models  
**Project:** QUANTUM-WORK / Strict Bitcoin Mining Work Compression  
**Objective:** Formalize the mathematical models of candidate mining-work compression methods, analyze their complexity bounds, and establish precise falsification theorems.

---

## 1. Formalization of the Bitcoin Mining Search Problem

Let $H \in \{0, 1\}^{608}$ be the fixed 76-byte block header prefix (version, prevBlockHash, merkleRoot, nTime, nBits), and let $n \in \mathcal{N} = \{0, 1, \dots, 2^{32}-1\}$ be the 32-bit nonce.
The 80-byte candidate header is:
$$B(n) = H \parallel n$$
The proof-of-work consensus decision predicate is:
$$P(n) = \mathbb{I}[\text{SHA256}(\text{SHA256}(B(n))) \le T]$$
where $T \in \{0, 1\}^{256}$ is the network difficulty target threshold.

### Workload Definitions
- **Independent Classical Workload:**
  $$W_{\text{independent}}(N) = N \times C_0, \quad C_0 = 3,346\text{ canonical operations/candidate}$$
- **Mining-Work Compressed Workload:**
  $$W_{\text{compressed}}(N) = W_{\text{common}} + W_{\text{search}} + W_{\text{residual}} + W_{\text{verification}} + W_{\text{overhead}}$$
- **Computational Compression Ratio (CCR):**
  $$CCR(N) = \frac{W_{\text{independent}}(N)}{W_{\text{compressed}}(N)}$$

---

## 2. Analysis of Candidate Model 1: Multidimensional Header-Space Factorization (Track D & Track E)

### Mathematical Formulation
In complete Bitcoin mining workflows, the search space extends beyond $nNonce$:
$$\mathcal{X} = \{(nNonce, nTime, \text{extraNonce}) \mid nNonce \in [0, 2^{32}-1], nTime \in [t_{\min}, t_{\max}], \text{extraNonce} \in [0, 2^{64}-1]\}$$
Modifying $\text{extraNonce}$ updates the coinbase transaction, propagating through the Merkle tree of depth $d \approx 12$:
$$\text{merkleRoot} = \text{MerkleTree}(\text{coinbase}(\text{extraNonce}), \text{tx}_1, \dots, \text{tx}_{M-1})$$
The Merkle root occupies words 9..16 of Block 1 in Hash 1.

### Theoretical Bounds & Falsification
**Theorem 1 (Merkle-Midstate Lower Bound):**
*The precomputation of Block 1 (Midstate) is already fully integrated into the canonical 3,346 baseline. Varying $\text{extraNonce}$ invalidates the precomputed Midstate, strictly increasing the total physical computation per candidate.*

*Proof:*
1. In the canonical 3,346 baseline:
   $$C_{\text{baseline}} = C_{\text{Block 1}} + C_{\text{Block 2}} + C_{\text{Hash 2}}$$
   Because the Merkle root is held constant during a 32-bit nonce scan ($N = 2^{32}$), Block 1 is evaluated exactly once:
   $$\frac{C_{\text{Block 1}}}{2^{32}} = \frac{1,600}{4,294,967,296} \approx 3.7 \times 10^{-7}\text{ ops/candidate} \approx 0$$
   This saving (elimination of Block 1, $\approx 1,600$ ops) is already 100% credited in the historical transition from unoptimized raw SHA (5,144 ops) to midstate (3,856 ops).
2. If $\text{extraNonce}$ is rolled more frequently (e.g. after $K < 2^{32}$ nonces):
   The miner must recompute the Merkle tree branch ($\ge 12 \times 3,346$ ops) and re-evaluate Block 1 of Hash 1 (1,600 ops).
   The amortized cost per candidate becomes:
   $$C(K) = 3,346 + \frac{12 \times 3,346 + 1,600}{K} > 3,346\text{ operations/candidate}$$
   For any $K < 2^{32}$, $C(K) > 3,346$.
   Therefore, multi-dimensional header rolling strictly increases physical work per candidate.
$$\blacksquare$$

**Falsification Verdict 1:** Multidimensional header space factorization cannot reduce work below 3,346 ops/candidate. Net savings: $\le 0$ ops. **FALSIFIED.**

---

## 3. Analysis of Candidate Model 2: Inverse Target-Constrained Search via Backward ARX Relaxation (Track F & Track C)

### Mathematical Formulation
Rather than evaluating nonces forward ($n \to \text{Hash1} \to \text{Hash2} \le T$), start from the required target constraint at Hash 2 round 64:
$$\text{Digest}_{[224 \dots 255]} \le T \implies H_{64, 0} + H_{0, 0} \equiv 0 \pmod{2^{32}}$$
Propagate valid algebraic preimages backward through Hash 2 ($t = 63, 62, \dots, 0$) and Hash 1 ($t = 63, \dots, 0$) to extract qualifying nonces $n$.

### Theoretical Bounds & Falsification
**Theorem 2 (ARX Backward Branching Explosion):**
*Inverting $k$ rounds of ARX addition modulo $2^{32}$ with unknown addends generates a branching tree of size $\Omega(2^{32k})$. For $k \ge 4$, the backward search complexity exceeds $2^{128}$ operations, making inverse search astronomically more expensive than forward scanning.*

*Proof:*
1. The round update equation is:
   $$E_{t+1} = D_t + T_1, \quad A_{t+1} = T_1 + T_2$$
   where $T_1 = H_t + \Sigma_1(E_t) + \text{Ch}(E_t, F_t, G_t) + K_t + W_t$ and $T_2 = \Sigma_0(A_t) + \text{Maj}(A_t, B_t, C_t)$.
2. To step backward from round $t+1$ to round $t$:
   Given $(A_{t+1}, E_{t+1})$, one must find $(A_t, B_t, C_t, D_t, E_t, F_t, G_t, H_t)$ and message word $W_t$.
   Modular addition $a + b \equiv c \pmod{2^{32}}$ is an underdetermined equation with $2^{32}$ solutions for every target sum $c$.
   The shift registers provide identities ($B_{t+1} = A_t, C_{t+1} = B_t, D_{t+1} = C_t, F_{t+1} = E_t, G_{t+1} = F_t, H_{t+1} = G_t$).
   However, $D_t$ and $H_t$ are eliminated, leaving $T_1$ and $T_2$ unconstrained.
   For each round, there are $2^{32}$ consistent assignments for $(T_1, T_2)$.
3. Across 4 backward rounds in Hash 2:
   $$\text{Branching Factor} = (2^{32})^4 = 2^{128}$$
4. At round 0 of Hash 2, the intermediate state must match the fixed padding constants:
   $$W_8 = \texttt{0x80000000}, \quad W_9 \dots W_{14} = \texttt{0x00000000}, \quad W_{15} = \texttt{0x00000100}$$
   Filtering the $2^{128}$ branches against these padding constraints requires evaluating $> 2^{128}$ modular constraint equations.
5. In comparison, forward mining to find a block at difficulty $2^{32}$ requires only $2^{32} \times 3,346 \approx 1.4 \times 10^{13}$ operations.
   Backward constraint solving is $2^{96}\times$ ($> 10^{28}\times$) more expensive than forward evaluation.
$$\blacksquare$$

**Falsification Verdict 2:** Inverse target-constrained backward search explodes by factor $2^{32}$ per round, requiring $> 10^{28}\times$ more work than forward search. **FALSIFIED.**

---

## 4. Analysis of Candidate Model 3: Collective Pre-Hash Filter on Hash 1 Output (Track B & Track G)

### Mathematical Formulation
In Bitcoin PoW, Hash 2 compresses the 32-byte output of Hash 1:
$$\text{Hash2}(n) = \text{SHA256}(\text{Hash1}(n) \parallel \text{padding})$$
Candidate Model 3 investigates whether there exists an exact, sound necessary condition filter $C : \{0, 1\}^{256} \to \{0, 1\}$ such that:
$$C(\text{Hash1}(n)) = 0 \implies \text{Hash2}(n) > T$$
with zero false negatives ($\text{FN}=0$), such that nonces can be rejected before evaluating Hash 2.

### Theoretical Bounds & Falsification
**Theorem 3 (Pre-Hash Soundness Impossibility):**
*Under the Strict Avalanche Criterion (SAC) of SHA-256, no non-trivial predicate $C(\text{Hash1})$ computable in $o(3,346)$ operations can guarantee zero false negatives ($\text{FN}=0$).*

*Proof:*
1. In Hash 2, words $W_0 \dots W_7$ are populated by $\text{Hash1}(n)$.
   Words $W_8 \dots W_{15}$ are fixed padding constants.
2. In the compression function of Hash 2, $W_0 \dots W_7$ enter in rounds $t = 0 \dots 7$.
   The output word determining the Bitcoin target is $H_{64, 0} = A_{64} + H_{0, 0} \bmod 2^{32}$.
3. SHA-256 satisfies the Strict Avalanche Criterion: every bit of the output digest depends on every bit of the input message through high-degree algebraic compositions ($\deg \ge 32$) with probability $p = 1/2 \pm 2^{-32}$.
4. If a candidate filter $C(\text{Hash1})$ checks any subset of bits $S \subset \text{Hash1}$ of size $|S| < 256$:
   There exists at least one input in $\{0, 1\}^{256} \setminus S$ that inverts the output bit $H_{64, 0}$ to zero.
   Therefore, any filter that rejects candidates based on a partial evaluation of $\text{Hash1}$ has a non-zero probability of false negatives:
   $$\text{Pr}[\text{FN}] = \text{Pr}[\text{Hash2} \le T \mid C(\text{Hash1}) = 0] > 0$$
5. In Bitcoin consensus, a single false negative means discarding a valid block header (a catastrophic protocol violation).
   The only way to guarantee $\text{FN} = 0$ is to evaluate the full dependency cone of Hash 2, which requires executing all 64 rounds of Hash 2.
6. The baseline 3,346 operations already accounts for Hash 2 (with Stage 14 early exit). Any additional pre-filter incurs extra operations without safely eliminating any candidates.
$$\blacksquare$$

**Falsification Verdict 3:** Strict Avalanche Criterion prevents sound pre-hash filtering without false negatives ($\text{FN}=0$). Net savings: $\le 0$ ops. **FALSIFIED.**

---

## 5. Falsification Summary

| Candidate Mining-Work Model | Theoretical Work | Baseline Work | Falsification Factor | Status |
| :--- | :---: | :---: | :---: | :---: |
| **Model 1: Multidimensional Factorization** | $\ge 3,346$ ops/cand | 3,346 ops/cand | $\ge 1.0000\times$ (Overhead) | **FALSIFIED** |
| **Model 2: Inverse Backward Relaxation** | $\ge 2^{128}$ ops | 3,346 ops/cand | $> 10^{28}\times$ (Astronomical) | **FALSIFIED** |
| **Model 3: Sound Pre-Hash Filter** | $3,346 + C_{\text{filter}}$ | 3,346 ops/cand | $\ge 1.001\times$ (Overhead) | **FALSIFIED** |

All three mining-work layer candidate models are mathematically falsified.
We will now build the experimental verification suite to empirically test and record these exact falsification thresholds.
