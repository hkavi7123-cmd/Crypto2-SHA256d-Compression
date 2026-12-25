# STAGE 9 — ROUTE E: EXACT MULTI-NONCE BATCH REPRESENTATION

## 1. Executive Summary & Objective

Route E investigated whether an arithmetic progression of nonces:
$$\text{nonce}(k) = \text{base} + k, \quad k \in \{0, 1, \dots, B-1\}$$
can be represented as an exact incremental symbolic recurrence across:
- Block 1 message schedule expansion
- Block 1 compression rounds
- Second hash compression rounds
- Final target predicate

The goal was to determine if incremental state updates $\Delta \text{State}(k)$ can be computed with substantially fewer operations than full re-evaluation.

### Conclusion & Classification
$$\boxed{\mathbf{ROUTE\ E:\ KILLED}}$$
**Result**: While an exact linear recurrence exists for rounds 0..3 of Block 1 (saving at most 82 operations out of 3,540), the algebraic difference terminates abruptly at round 4 when $\Sigma_0$ and $\Sigma_1$ rotations couple the arithmetic addition with non-linear bitwise XOR. The maximum asymptotic gain is bounded by **1.0237×** ($3540 / 3458$), far below the Stage 9 milestone targets ($10\times, 100\times, 1000\times$).

---

## 2. Mathematical Formulation of the Arithmetic Recurrence

In Block 1 of a Bitcoin block header, $W_0, W_1, W_2$ are constant, and $W_3(k) = W_3(0) + k$.

### 1. Message Schedule Expansion
- $W_{16}, W_{17}$ do not depend on $W_3$.
- $W_{18}$ depends on $\gamma_0(W_3(k))$. Because $\gamma_0(x) = \text{rotr}(x, 7) \oplus \text{rotr}(x, 18) \oplus (x \gg 3)$, the difference $\Delta \gamma_0(W_3 + k)$ is non-linear and requires full evaluation.
- $W_{19}$ depends linearly on $W_3$:
  $$W_{19}(k) = \sigma_1(W_{17}) + W_{12} + \sigma_0(W_4) + W_3(k) \implies W_{19}(k) = W_{19}(0) + k$$
  This saves **3 addition operations** for each candidate $k \ge 1$.
- For $t \ge 20$, $\gamma_0$ and $\gamma_1$ non-linear terms diffuse into all subsequent words.

### 2. Block 1 Compression Loop
- **Rounds 0..2**: State updates depend only on constants $W_0, W_1, W_2$. State is identical across the entire batch:
  $$\text{Saved Operations} = 3 \text{ rounds} \times 25 \text{ ops/round} = \mathbf{75\text{ operations}}$$
- **Round 3**:
  $$T_1(k) = h_3 + \Sigma_1(e_3) + \text{Ch}(e_3, f_3, g_3) + K_3 + W_3(k) = T_1(0) + k \pmod{2^{32}}$$
  $$a_4(k) = a_4(0) + k, \quad e_4(k) = e_4(0) + k$$
  This saves **4 addition operations** for each candidate $k \ge 1$.
- **Round 4**:
  $$T_2(k) = \Sigma_0(a_4(0) + k) + \text{Maj}(a_4(0) + k, b_4, c_4)$$
  Because $\Sigma_0$ is linear over $(\mathbb{F}_2)^{32}$ while $(+ k)$ is linear over $\mathbb{Z}/2^{32}\mathbb{Z}$, the carry bits of $a_4(0) + k$ scramble all output bits of $\Sigma_0$. The incremental difference $\Delta \Sigma_0$ cannot be computed in fewer operations than evaluating $\Sigma_0$ directly (25 ops).
- **Rounds 5..63 & Hash 2**: Must be computed independently for every candidate in the batch.

### Maximum Theoretical Operations Saved
$$\text{Total Saved Operations} = 75 \text{ (R0..2)} + 4 \text{ (R3)} + 3 \text{ (W19)} = \mathbf{82\text{ operations}}$$
$$\text{Optimized Cost per Extra Candidate} = 3540 - 82 = \mathbf{3458\text{ operations}}$$

---

## 3. Empirical Benchmark Results

We benchmarked batch sizes $B \in \{1, 2, 4, 8, 16, 32, 64\}$ across 20,000 candidates ([stage9/route_e_batch/multi_nonce_batch.py](file:///d:/crypto2/stage9/route_e_batch/multi_nonce_batch.py)):

| Batch Size ($B$) | Operations / Candidate | Fundamental Algorithmic Gain | Operations Saved / Cand | Measured Throughput (cands/s) |
| :---: | :---: | :---: | :---: | :---: |
| **$B = 1$** (Baseline) | 3,540.0 ops | **1.0000×** | 0.0 ops | 789,755 cands/s |
| **$B = 2$** | 3,499.0 ops | **1.0117×** | 41.0 ops | 840,926 cands/s |
| **$B = 4$** | 3,478.5 ops | **1.0177×** | 61.5 ops | 835,471 cands/s |
| **$B = 8$** | 3,468.2 ops | **1.0207×** | 71.8 ops | 893,683 cands/s |
| **$B = 16$** | 3,463.1 ops | **1.0222×** | 76.9 ops | 896,302 cands/s |
| **$B = 32$** | 3,460.6 ops | **1.0230×** | 79.4 ops | 879,693 cands/s |
| **$B = 64$** | 3,459.3 ops | **1.0233×** | 80.7 ops | 765,947 cands/s |
| **$B \to \infty$** (Asymptote) | **3,458.0 ops** | **1.0237×** | **82.0 ops** | Asymptotic limit |

### Evaluation
The observed gain ($1.0233\times$, asymptote $1.0237\times$) is a genuine exact mathematical reduction, but it is strictly bounded below $1.03\times$ and does not approach the Stage 9 targets ($10\times \to 1000\times$).
Route E is therefore classified as **KILLED**.
