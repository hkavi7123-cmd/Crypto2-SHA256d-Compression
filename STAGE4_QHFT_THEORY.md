# STAGE 4 — QHFT MATHEMATICAL & THEORETICAL FOUNDATION

**Document:** Mathematical Theory and Formal Models for QHFT  
**Project:** QUANTUM-WORK / Computational Compression  
**Stage:** Stage 4 Only  

---

## 1. Formal Model of the SHA-256 Compression Dynamics

Let the state at compression round $t \in [0, 63]$ be denoted by:
$$S_t = (A_t, B_t, C_t, D_t, E_t, F_t, G_t, H_t) \in (\mathbb{F}_2^{32})^8 \cong \mathbb{F}_2^{256}$$

The state update equation is:
$$\begin{aligned}
T_1^{(t)} &= H_t +_{2^{32}} \Sigma_1(E_t) +_{2^{32}} \text{Ch}(E_t, F_t, G_t) +_{2^{32}} K_t +_{2^{32}} W_t \\
T_2^{(t)} &= \Sigma_0(A_t) +_{2^{32}} \text{Maj}(A_t, B_t, C_t) \\
A_{t+1} &= T_1^{(t)} +_{2^{32}} T_2^{(t)} \\
B_{t+1} &= A_t \\
C_{t+1} &= B_t \\
D_{t+1} &= C_t \\
E_{t+1} &= D_t +_{2^{32}} T_1^{(t)} \\
F_{t+1} &= E_t \\
G_{t+1} &= F_t \\
H_{t+1} &= G_t
\end{aligned}$$

Where the bitwise Boolean operations are:
$$\text{Ch}(E, F, G) = (E \wedge F) \oplus (\neg E \wedge G) = G \oplus E \wedge (F \oplus G)$$
$$\text{Maj}(A, B, C) = (A \wedge B) \oplus (A \wedge C) \oplus (B \wedge C)$$
$$\Sigma_0(A) = \text{ROTR}^2(A) \oplus \text{ROTR}^{13}(A) \oplus \text{ROTR}^{22}(A)$$
$$\Sigma_1(E) = \text{ROTR}^6(E) \oplus \text{ROTR}^{11}(E) \oplus \text{ROTR}^{25}(E)$$

---

## 2. Algebraic Degree Explosion and Carry Avalanche

Each operation introduces nonlinear algebraic structure over $\mathbb{F}_2$:
1. $\text{Ch}$ and $\text{Maj}$ have algebraic degree 2 over $\mathbb{F}_2$.
2. Modular addition $+_{2^{32}}$ is nonlinear over $\mathbb{F}_2$:
   $$(X + Y)_i = X_i \oplus Y_i \oplus c_i$$
   $$c_{i+1} = (X_i \wedge Y_i) \oplus (X_i \wedge c_i) \oplus (Y_i \wedge c_i)$$
   The carry bit $c_{i+1}$ has algebraic degree $i+1$ in the input bits.

### Compound Round Degree:
In round $t$, the algebraic degree of the state bits with respect to the input nonce $n$ grows according to:
$$\text{deg}(S_t) \approx \min\left(32, 2^t\right)$$
- At $t=1$: degree $\le 2$
- At $t=2$: degree $\le 4$
- At $t=3$: degree $\le 8$
- At $t=4$: degree $\le 16$
- At $t \ge 5$: degree reaches the maximum word width of 32.

Beyond round 4, every output bit is a dense multivariate polynomial of degree 32 in the nonce bits with $\sim 2^{31}$ monomials.

---

## 3. Quantum-Inspired Spectral Representation (Walsh-Hadamard)

Let $f: \mathbb{F}_2^n \to \mathbb{F}_2$ be a Boolean coordinate function of the hash state.
Its Walsh-Hadamard Transform $\hat{f}: \mathbb{F}_2^n \to \mathbb{R}$ is defined as:
$$\hat{f}(\omega) = \sum_{x \in \mathbb{F}_2^n} (-1)^{f(x) \oplus \langle \omega, x \rangle}$$

By Parseval's Theorem:
$$\sum_{\omega \in \mathbb{F}_2^n} \hat{f}(\omega)^2 = 2^{2n}$$

### Spectral Flatness Hypothesis:
- A linear or weakly nonlinear function possesses a sparse Walsh spectrum dominated by a few large spectral coefficients (low spectral entropy).
- A cryptographically secure pseudorandom permutation possesses an asymptotically flat Walsh spectrum with $\max_\omega |\hat{f}(\omega)| \approx 2^{n/2}$.
- **QHFT Test:** Compute the numerical rank and spectral entropy of state transition vectors across rounds $r \in [1, 2, 4, 8, 16, 32, 64]$. If spectral entropy approaches maximum, low-rank tensor/spectral compression is mathematically impossible without exact algebraic carry factoring.

---

## 4. Koopman Operator Formulation for Nonce Stepping

Consider the discrete dynamical system over nonces:
$$S(n+1) = F(S(n))$$
The Koopman operator $\mathcal{K}$ acts linearly on observables $g \in \mathcal{F}$:
$$(\mathcal{K} g)(S) = g(F(S))$$

If an invariant subspace $\mathcal{V} = \text{span}\{\psi_1, \dots, \psi_k\}$ exists such that $\mathcal{K} \mathcal{V} \subseteq \mathcal{V}$, then the nonlinear evolution of $S$ can be evaluated by a linear matrix multiplication:
$$\mathbf{z}(n+1) = \mathbf{K} \mathbf{z}(n)$$
Where $\mathbf{K} \in \mathbb{R}^{k \times k}$.

### Criterion for Exactness:
For exact reconstruction, $k$ must be finite and the reconstruction map $\psi^{-1}(\mathbf{z})$ must satisfy:
$$\|\psi^{-1}(\mathbf{K} \mathbf{z}(n)) - F(S(n))\| = 0 \quad \text{bitwise}$$
If $k \ge 256$, no dimensional compression occurs ($CCF \le 1$).

---

## 5. Sound Certificate Theory for Bitcoin Proof-of-Work

The Bitcoin target condition is:
$$P(n) = \left[\text{SHA256d}(H \parallel n) \le T\right]$$
Since $T$ is typically $2^{256 - \text{diff}}$, qualifying candidates must have $k \ge 32$ leading zero bits.

Let $H_0^{(2)}$ be the first 32-bit word of the final digest:
$$H_0^{(2)} = A_{64}^{(2)} +_{2^{32}} H0_{iv}$$
A necessary condition for $P(n) = 1$ is:
$$H_0^{(2)} = 0 \implies A_{64}^{(2)} = (2^{32} - H0_{iv}) \pmod{2^{32}}$$

### Soundness Requirement:
A candidate certificate $C(n) \in \{0, 1\}$ is **sound** if:
$$C(n) = 0 \implies P(n) = 0$$
$$\text{False Negatives (FN)} = |\{n \mid C(n) = 0 \wedge P(n) = 1\}| = 0$$
If $C(n)$ has even a single false negative, it cannot be used in production Bitcoin mining.
