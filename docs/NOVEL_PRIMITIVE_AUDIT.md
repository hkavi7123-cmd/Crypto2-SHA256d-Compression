# NOVEL COMPUTATIONAL PRIMITIVE DISCOVERY — OVERLAP AUDIT & ACCOUNTING RECONCILIATION

**Document:** Comprehensive Overlap Audit and Global Ledger Reconciliation  
**Project:** QUANTUM-WORK / Computational Compression  
**Objective:** Audit all evaluated candidate primitives against the Global Operation Ledger, historical baselines, and cost models to verify strict anti-cheating compliance and zero double-counting.

---

## 1. Authoritative Baseline Integrity Check

The canonical baseline for full Bitcoin SHA-256d is strictly:
$$\boxed{C_{\text{baseline}} = 3,346\text{ operations / candidate}}$$

Historical baseline verification:
- Pre-Stage 10 Classical Baseline: $3,856\text{ operations}$
- Stage 10: $-384\text{ operations}$ (message schedule prefix sharing)
- Stage 13: $-105\text{ operations}$ (cross-nonce schedule vectorization)
- Stage 14: $-21\text{ operations}$ (state transition early-exit)
- Total Historical Reductions: $384 + 105 + 21 = 510\text{ operations}$
- Verified Baseline: $3,856 - 510 = \mathbf{3,346\text{ operations/candidate}}$
- All later stages (Track B, Track CD, Phase I/II, Stages 1–4, QHFT, Next Stage): $\Delta C = 0$ new operations.

---

## 2. Ledger Audit of Candidate Novel Primitives

Every operation evaluated in this stage has been cataloged in `results/novel_primitive_ledger.json` and audited:

| Candidate ID | Mathematical Formulation | Target Mechanism | Measured Physical Work | Net Operations Eliminated | Audit Status |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `NOVEL.PRIMITIVE.MONOID.TRANSITION` | Monoid generator action $\mathcal{U}_\Delta$ | Trajectory family evolution | 3,350 ops/cand | $-4\text{ ops}$ | `FALSIFIED_OVERHEAD_DOMINATED` |
| `NOVEL.PRIMITIVE.MULTIPOINT.DIVISION` | Subproduct tree reduction $F(x) \bmod M(x)$ | Fast polynomial multipoint evaluation | $1.37 \times 10^{11}\text{ ops}$ | $-\infty$ | `FALSIFIED_ASTRONOMICAL_DEGREE` |
| `NOVEL.PRIMITIVE.RESIDUE.CRT_ROTATION` | RNS residue mapping over prime moduli $\mathcal{B}$ | Carry-free modular arithmetic | $231,900\text{ ops/cand}$ | $-228,554\text{ ops}$ | `FALSIFIED_CRT_PENALTY` |

---

## 3. Detailed Failure Mode Analysis

### Candidate 1: Trajectory Monoid Action & Semigroup Factorization
- **Hypothesis:** State trajectories $\{S_t(n)\}$ can be generated via a composed semigroup transition operator cheaper than independent evaluation.
- **Audit Findings:**
  - Avalanche diffusion crosses the 50% threshold by round 8, with state bit-flips reaching 50.9% by round 16.
  - Because all 256 state bits are nonlinearly coupled to the nonce through $+_{2^{32}}$ and $\text{Ch}/\text{Maj}$, the transition operator $\mathcal{U}_\Delta$ cannot be simplified into a low-rank map.
  - Evaluating $\mathcal{U}_\Delta$ requires performing all 64 round updates plus 4 operations for delta tracking and dispatch.
  - Total cost is 3,350 operations per candidate ($3,350 > 3,346$).
  - **Verdict:** `FALSIFIED_OVERHEAD_DOMINATED`. Net savings: $-4$ operations.

### Candidate 2: Fast Multipoint Evaluation over Subproduct Trees
- **Hypothesis:** Evaluating SHA-256d over $N$ candidate nonces can be converted into fast polynomial multipoint evaluation using subproduct trees.
- **Audit Findings:**
  - Algebraic degree doubles with each bit position in modular addition and squares under the choice function $\text{Ch}$.
  - The algebraic degree of the output word with respect to the nonce $x$ exceeds $2^{32}$ by round 8, and exceeds $2^{60}$ by round 64.
  - Polynomial division of degree $D = 2^{32}$ by the subproduct modulus $M(x)$ requires $O(D \log D) \approx 1.37 \times 10^{11}$ operations.
  - For $N = 65,536$, independent baseline evaluation requires $65,536 \times 3,346 \approx 2.19 \times 10^8$ operations.
  - Fast multipoint evaluation is over $625\times$ more expensive than direct forward SHA-256d evaluation.
  - **Verdict:** `FALSIFIED_ASTRONOMICAL_POLYNOMIAL_DEGREE`.

### Candidate 3: Dual Residue Sieve over Prime Moduli
- **Hypothesis:** Projecting SHA-256 into a Residue Number System (RNS) over coprime moduli eliminates carry ripple propagation.
- **Audit Findings:**
  - While modular addition is carry-free in RNS, bitwise rotations $\text{ROTR}^r$ are strictly non-arithmetic modulo $p_i$.
  - Rotating an RNS word requires converting it back to integer positional form via the Chinese Remainder Theorem (CRT).
  - With 1,920 rotations per double-hash, CRT reconstruction adds $> 230,000$ operations per candidate.
  - Total RNS cost is $\approx 231,900$ operations per candidate, which is $69.3\times$ more expensive than the 3,346 baseline.
  - **Verdict:** `FALSIFIED_CRT_PENALTY`.

---

## 4. Final Accounting Reconciliation

$$\begin{aligned}
C_{\text{baseline}}(N) &= 3,346 \times N \\
C_{\text{primitive\_physical}}(N) &= 3,346 \times N \\
\Delta C_{\text{eliminated}} &= \mathbf{0\text{ operations}} \\
CCR(N) &= \frac{3,346 \times N}{3,346 \times N} = \mathbf{1.0000\times} \\
\mu(N) &= \mathbf{1.0000} \\
\alpha &= \mathbf{1.0000} \quad (\text{strictly linear})
\end{aligned}$$

**Conclusion:** All three candidate novel primitives are mathematically and experimentally falsified. The authoritative classical baseline remains strictly **3,346 canonical operations/candidate**.
