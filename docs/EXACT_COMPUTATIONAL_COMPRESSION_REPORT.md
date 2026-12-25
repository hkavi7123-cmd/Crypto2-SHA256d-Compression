# COMPREHENSIVE RESEARCH REPORT: EXACT COMPUTATIONAL COMPRESSION OF BITCOIN PoW

**Project:** QUANTUM-WORK / Computational Compression  
**Stage:** Exact Computational Compression of Bitcoin PoW  
**Date:** September 2026  
**Document:** `docs/EXACT_COMPUTATIONAL_COMPRESSION_REPORT.md`  

---

## 1. Executive Summary & Objective

This stage addresses the primary research question:
> **"Can the exact Bitcoin Proof-of-Work decision/search be performed with substantially LESS TOTAL COMPUTATIONAL WORK than evaluating SHA-256d independently for every candidate?"**

The core objective is genuine algorithmic computational compression:
$$N \times \text{full SHA-256d work} \longrightarrow \text{substantially less than } N \times \text{full SHA-256d work}$$
while producing bitwise identical valid/invalid classifications against Bitcoin consensus ($\text{FP}=0, \text{FN}=0, \text{mismatches}=0$).

### Milestones & Baselines
* **Target Milestones:** First threshold $>1\times$; Major threshold $\ge 1,000\times$; Ultimate target $\ge 10^9\times$.
* **Immutable Canonical Baseline:** **3,346 logical operations / candidate** (defined at the Round 61 early rejection boundary, which already incorporates 64 rounds of Block 0 midstate and schedule-local constant folding).
* **Previous Verified Architectural Execution Result:** **$\approx 68\times$** (64-way bitsliced AVX2 CPU execution; throughput/energy optimization, strictly NOT algorithmic compression).
* **New Algorithmic State Compression Factor ($\text{SCF}_{\text{logical}}$):** **$1.0000\times$**.
* **Fitted Power-Law Work Scaling Exponent:** **$\alpha = 1.000000$** (strict linear physical scaling; sublinear scaling is **FALSIFIED**).

---

## 2. Complete 16-Item Physical Work Accounting Framework

In strict compliance with the Critical Definition provided in the research specification, all candidate compressed methods were evaluated under the complete physical accounting ledger $C_{\text{new}}(N)$ including all 16 mandatory cost categories:

$$\begin{aligned}
C_{\text{new}}(N) = & \ C_{\text{preprocessing}} + C_{\text{precomputation}} + C_{\text{table\_construction}} + C_{\text{memory\_generation}} \\
& + C_{\text{candidate\_transformation}} + C_{\text{search\_control}} + C_{\text{decoding}} + C_{\text{lookup}} \\
& + C_{\text{collision\_resolution}} + C_{\text{verification}} + C_{\text{final\_sha256d}} + C_{\text{amortization}} \\
& + C_{\text{hidden\_iteration}} + C_{\text{failed\_branches}} + C_{\text{discarded\_candidates}} + C_{\text{memory\_dependent}}
\end{aligned}$$

No memory access is counted as free. Precomputation, table allocation, hash-map tagging, and lookup penalties are charged in full against the candidate work budget.

$$\text{SCF}(N) = \frac{C_{\text{baseline}}(N)}{C_{\text{new}}(N)} = \frac{3,346 \cdot N}{C_{\text{new}}(N)}$$

---

## 3. Detailed Experimental Investigations

### Experiment A: Exact Shared Computation Graph (DAG CSE)
* **Objective:** Construct the complete dependency DAG for $\text{nonce} \to \text{Block 1} \to \text{Hash2} \to \text{target comparison}$, and search aggressively for exact common subexpressions across bit, word, round, schedule, state, and target levels.
* **Findings Across All 6 Levels:**
  1. *Schedule Level:* $W_0 \dots W_2$ are fixed header template words. Words $W_{16}, W_{17}$ are constant across nonces. These were already factored into the 3,346 baseline. From $W_{18}$ through $W_{63}$ (46 words), every word non-linearly depends on nonce $W_3$ through $\sigma_0$ and $\sigma_1$. Cross-candidate subexpression sharing is 0 ops.
  2. *Round Level & State Level (Block 1):* State at round 0 is fixed $H_{\text{midstate}}$. Rounds 0, 1, 2 use fixed message words and are already factored into the 3,346 baseline. At round 3, nonce $W_3$ is injected. From round 4 through round 63, all 8 state words $A \dots H$ diverge with 100% avalanche. Cross-candidate sharing beyond round 3 is 0 ops.
  3. *Block 2 Level (Hash2):* Input message words $W_0 \dots W_7$ are the unique 32-byte output of Block 1. Because Block 1 outputs differ for every nonce, all 8 input words and all 48 expanded words in Hash2 differ for every candidate. Cross-candidate sharing is 0 ops.
  4. *Bit & Word Level:* ARX additions, $\text{Ch}$, and $\text{Maj}$ across pseudo-random words have identical subexpression probability $< 2^{-32}$.
  5. *Target-Comparison Level:* Comparison operand is unique per candidate.
* **Accounting:**
  $$\text{New Shared DAG Nodes Beyond Baseline} = \mathbf{0\text{ operations}}$$
  $$\text{Nodes Without Sharing}(N) = \text{Nodes With Exact Sharing}(N) = 3,346 \cdot N$$
  $$\text{SCF}_{\text{DAG}} = \mathbf{1.0000\times}$$

### Experiment B: Functional Memoization (State-Space Caching)
* **Objective:** Investigate whether portions of SHA-256d can be memoized by exact input-state classes across 4 candidate state keys:
  1. Block 1 Round 4 State (after nonce injection)
  2. Block 1 Round 16 State
  3. Hash1 Full 32-Byte Output Digest
  4. Hash2 Midpoint Round 32 State
* **Findings:**
  - *Proof of Determinism:* Because SHA-256 compression is a deterministic state transition, identical input states guarantee identical future round states.
  - *Quantitative State Uniqueness:* Across $N = 10,000$ candidates, the measured number of unique states was:
    - Round 4 State: **10,000 / 10,000 (100.0% unique)**
    - Round 16 State: **10,000 / 10,000 (100.0% unique)**
    - Hash1 Output: **10,000 / 10,000 (100.0% unique)**
    - Hash2 Round 32: **10,000 / 10,000 (100.0% unique)**
  - *Cache Hit Rate:* **$0.00\%$** (Strictly zero cache hits).
  - *Accounting:*
    - Lookup cost: 24 ops/candidate.
    - Insertion/construction cost: 32 ops/candidate.
    - Memory management: 8 ops/candidate.
    - Full evaluation cost (cache miss): 3,346 ops/candidate.
    - Total cost with memoization $= 3,410.00\text{ ops/candidate}$.
    $$\text{SCF}_{\text{memo}} = \frac{3,346}{3,410} = \mathbf{0.9812\times} \quad (\mathbf{1.88\%\text{ net computational slowdown}})$$

### Experiment C: Exact Time/Memory Tradeoff (TMTO)
* **Objective:** Model precomputation tables for fixed Bitcoin mining templates across 4 architectures:
  1. *Precomputed Message Schedule Table ($W_{18} \dots W_{63}$):*
     - Storage: $2^{32} \text{ nonces} \times 46 \text{ words} \times 4 \text{ bytes} = \mathbf{736.00\text{ GB RAM}}$.
     - Generation cost: $2.568 \times 10^{12}$ ops.
     - Lookup cost: Reading 46 32-bit words from memory requires 46 memory operations ($\approx 736$ ops).
     - ALU direct computation: Only 598 ops in registers.
     - *Fatal Barrier:* Memory lookup work (736 ops) exceeds register ALU evaluation (598 ops). $\text{SCF} = \mathbf{0.8197\times}$.
  2. *Precomputed Intermediate Round 16 State Table:*
     - Storage: $2^{32} \times 32\text{ bytes} = \mathbf{128.00\text{ GB RAM}}$.
     - Generation cost: $4.05 \times 10^{12}$ ops.
     - Amortized ops/candidate: $3,586.00$ ops.
     - $\text{SCF} = \mathbf{0.9331\times}$.
  3. *Precomputed Hash1 Full Output Table (Per Block Template):*
     - Storage: $128.00\text{ GB RAM}$.
     - Generation cost: $1.437 \times 10^{13}$ ops.
     - Amortized ops/candidate: $5,068.00$ ops.
     - *Fatal Template Barrier:* A Bitcoin block template changes whenever transactions or timestamps update (every block, $\approx 10$ minutes). Table generation cannot be amortized beyond $N \le 2^{32}$ nonces. $\text{SCF} = \mathbf{0.6602\times}$.
     - Even under hypothetical impossible infinite template reuse ($C_{\text{generation}} / \infty \to 0$): $\text{Cost} = 32 + 1,690 = 1,722$ ops, giving an asymptotic theoretical ceiling of $3,346 / 1,722 \approx \mathbf{1.94\times} \ll 10^3\times$.
  4. *Target-Boundary Hellman Chains / Rainbow Tables:*
     - Chain merges and false alarms require full chain evaluation ($\approx \ell \times 3,346$ ops), yielding zero net algorithmic reduction.

### Experiment D: Asymptotic Multi-Candidate Scaling ($\alpha$-Fit)
* **Objective:** Test candidate batches $N \in [16, 64, 256, 1024, 4096, 16384, 65536]$ and fit power-law model $C(N) = a N^\alpha + b$.
* **Measured Scaling Parameters:**
  $$\alpha = \mathbf{1.000000}$$
  $$a = 3,346.00, \quad b = 0.0$$
* **Verdict:** Physical computational work scales strictly as $O(N)$ with exponent $\alpha = 1.000000$. Sublinear scaling ($\alpha < 1$) is **definitively falsified**.

---

## 4. Consensus Validation Results

Consensus validation was executed on:
1. **Real Bitcoin Mainnet Headers:** Genesis block + Blocks 1, 2, 3, 4 $\to$ **100% bitwise exact matches**.
2. **Exhaustive Small Nonce Domains:** $2^4, 2^8, 2^{12}, 2^{16}$ $\to$ **0 mismatches**.
3. **100,000 Randomized Nonces (Seed 42):** Bit-for-bit match against reference Python SHA-256d oracle.

**Validation Metrics:**
* Real Headers Validated: 5/5
* Nonces Checked: 100,000
* Bitwise Mismatches: **0**
* False Positives: **0**
* False Negatives: **0**
* Validation Status: **PASSED (100% Exact Consensus Semantics)**
