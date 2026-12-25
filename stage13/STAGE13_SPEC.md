# STAGE 13 SPECIFICATION: EXACT CROSS-NONCE COMPUTATION REDUCTION

## 1. Mathematical Formulation

Let $H_{76} \in \{0, 1\}^{608}$ be the 76-byte header prefix, and let $n \in \{0, 1\}^{32}$ be the nonce. The full 80-byte header is $H = H_{76} \parallel n$.
The Bitcoin Proof-of-Work predicate is defined as:
$$P(n) = [\text{SHA-256}(\text{SHA-256}(H_{76} \parallel n)) \le T]$$
where $T \in [0, 2^{256}-1]$ is the target threshold.

The established Stage 10 baseline is:
$$C_{\text{baseline}}(1) = 3,472 \text{ operations/candidate}$$
For a batch of $N$ candidates, the independent evaluation baseline is:
$$C_{\text{independent}}(N) = 3,472 \cdot N$$

---

## 2. Experiment 1: Computation DAG Sharing

### 2.1 Graph Structure
For $N$ sequential nonces $n \in \{0, 1, \dots, N-1\}$, let $G = (V, E)$ be the joint computation DAG over 32-bit words.
Each node $v \in V$ represents a deterministic arithmetic or Boolean operation:
$$v = \text{op}(u_1, u_2, \dots)$$
where $\text{op} \in \{\text{CONST}, \text{INPUT}, \text{AND}, \text{OR}, \text{XOR}, \text{NOT}, \text{ADD}, \text{ROTR}, \text{SHR}, \text{CH}, \text{MAJ}\}$.

### 2.2 Exact Optimization Passes
1. **Common-Subexpression Elimination (CSE):**  
   Two nodes $u, v \in V$ are merged if and only if $\text{signature}(u) == \text{signature}(v)$, where:
   $$\text{signature}(v) = (\text{op}, \text{canonical\_children}(v), \text{aux})$$
2. **Constant Propagation:**  
   If all children $u_i \in \text{children}(v)$ are constant nodes ($\text{op} = \text{CONST}$), $v$ is folded to a single constant node with value $\text{eval}(\text{op}, \text{const\_vals})$.
3. **Dead-Node Elimination:**  
   Only nodes in the backwards dependency cone of the $8N$ output words $H^{(2)}_0(n) \dots H^{(2)}_7(n)$ are preserved.
4. **Canonicalization of Commutative Operands:**  
   For symmetric operators ($\text{ADD}, \text{XOR}, \text{AND}, \text{OR}, \text{MAJ}$), operand IDs are sorted in ascending order before signature lookup.
5. **Identical Rotation/Shift Simplification:**  
   $\text{ROTR}(x, 0) \to x$, $\text{SHR}(x, 0) \to x$, and $\text{ROTR}(\text{CONST}(c), s) \to \text{CONST}(\text{rotr}(c, s))$.

### 2.3 Sharing Theorem
> **Theorem 1 (Static Prefix Sharing):**  
> In Block 1, words $W_0, W_1, W_2$ are static header constants. Nonce $n$ enters only at word $W_3$.  
> Compression rounds 0, 1, and 2 depend exclusively on the static midstate and words $W_0, W_1, W_2$.  
> Therefore, rounds 0, 1, 2 and schedule words $W_{16}, W_{17}$ are strictly invariant across all $N$ nonces and are evaluated exactly once (cost = 82 operations).  
> For rounds $t \ge 4$, all 8 state words depend non-linearly on $W_3 = n$, precluding further cross-nonce node sharing under exact equivalence.

---

## 3. Experiment 2: Exact Partial Evaluation

### 3.1 Nonce Block Partitioning
A nonce block of size $2^k$ ($k \in [1, 16]$) is represented as:
$$n = n_0 + x, \quad x \in [0, 2^k - 1]$$
where $n_0$ is aligned to a multiple of $2^k$.

### 3.2 Residual Function $F_{n_0}(x)$
By precomputing the invariant state at Round 2 ($a_2, b_2, c_2, d_2, e_2, f_2, g_2, h_2$), Round 3 is folded:
$$T_{1,\text{base}} = h_2 + \Sigma_1(e_2) + \text{Ch}(e_2, f_2, g_2) + K_3 \pmod{2^{32}}$$
$$T_{2,3} = \Sigma_0(a_2) + \text{Maj}(a_2, b_2, c_2) \pmod{2^{32}}$$
For each candidate $x$, with big-endian message word $w_3 = \text{nonce\_to\_w3}(n_0 + x)$:
$$T_1 = (T_{1,\text{base}} + w_3) \pmod{2^{32}}$$
$$a_3 = (T_1 + T_{2,3}) \pmod{2^{32}}, \quad e_3 = (d_2 + T_1) \pmod{2^{32}}$$
This completely eliminates $\Sigma_1, \Sigma_0, \text{Ch}, \text{Maj}$ in Round 3, reducing Round 3 to two modular additions.

Together with precomputed schedule words $W_{16}, W_{17}$ and linear folding of $W_{18}, W_{19}$, this saves **105 operations per candidate**, lowering the marginal cost from 3,472 ops to:
$$C_{\text{marginal}} = 3,367 \text{ operations/candidate}$$

---

## 4. Experiment 3: Multi-Nonce Bitslicing

### 4.1 Bit-Plane Architecture
A 32-bit word across $W$ candidates ($W \in \{32, 64, 128, 256, 512\}$) is mapped to 32 bit-planes $B_0, \dots, B_{31}$, where each $B_i \in \{0, 1\}^W$.
* **Rotations / Shifts:** Pure pointer permutation (0 bit-plane operations).
* **Boolean Operations:** Bitwise across $W$ bits (32 operations per word).
* **32-Bit Addition:** Synthesized using a 32-bit ripple-carry adder:
  $$S_0 = A_0 \oplus B_0, \quad C_1 = A_0 \land B_0 \quad (2 \text{ ops})$$
  $$S_i = A_i \oplus B_i \oplus C_i, \quad C_{i+1} = (A_i \land B_i) \lor (C_i \land (A_i \oplus B_i)) \quad (5 \text{ ops/bit})$$
  Total gate operations per 32-bit addition: $2 + 31 \times 5 = 157$ operations.

### 4.2 Algorithmic vs Hardware Accounting
* Bitslicing processes $W$ candidates in parallel using wide bitwise hardware instructions.
* However, because addition expands from 1 scalar ALU instruction to 157 bit-level gate operations, total logic operations expand from $3,472 \times W$ to $\approx 249,840$ gate operations.
* Therefore, bitslicing provides **vector parallelism ($W\times$)**, but does **not** reduce algorithmic work.

---

## 5. Experiment 4: Scaling & Asymptotic Bounds

### 5.1 Affine Cost Model
Total computation cost for $N$ candidates scales as:
$$C(N) = C_{\text{setup}} + N \cdot C_{\text{marginal}}$$
Amortized cost per candidate:
$$A(N) = \frac{C(N)}{N} = C_{\text{marginal}} + \frac{C_{\text{setup}}}{N} \xrightarrow{N \to \infty} C_{\text{marginal}}$$
Asymptotic computational gain:
$$G(\infty) = \frac{3,472}{C_{\text{marginal}}}$$

### 5.2 The 10⁹× Impossibility Theorem for Sequential Nonces
> **Theorem 2 (Sequential Nonce Obstruction):**  
> To achieve an exact gain of $G \ge 10^9\times$, the marginal cost per candidate must satisfy:  
> $$C_{\text{marginal}} \le \frac{3,472}{10^9} = 3.472 \times 10^{-6} \text{ operations/candidate}$$  
> In any sequential nonce evaluation, the state at Round 4 differs across nonces.  
> Evaluating Rounds 4..63 in Block 1 and all 64 rounds of Hash 2 requires at least 3,367 operations.  
> Since $C_{\text{marginal}} \ge 3,367 > 3.472 \times 10^{-6}$, the asymptotic gain is strictly bounded by:  
> $$G \le \frac{3,472}{3,367} \approx 1.0312\times$$  
> Reaching $10^9\times$ via cross-nonce DAG sharing or partial evaluation is **provably impossible**.
