# STAGE 4 — QHFT PRIOR WORK AND REDISCOVERY AUDIT MAP

**Document:** Stage 4 QHFT Prior Work & Historical Ledger Map  
**Project:** QUANTUM-WORK / Computational Compression  
**Objective:** Map all historical findings, credited operations, baseline-integrated optimizations, and failed routes to prevent rediscovery and double-counting.

---

## 1. Authoritative Classical SHA-256d Baseline

The authoritative full classical SHA-256d baseline for this research project is strictly:
$$\boxed{C_{\text{baseline}} = 3,346\text{ canonical operations / candidate}}$$

Historical baseline progression:
- **Pre-Stage 10 Classical Baseline:** $3,856\text{ operations/candidate}$
- **Stage 10:** $-384\text{ operations}$ (message schedule prefix sharing) $\to 3,472\text{ operations}$
- **Stage 13:** $-105\text{ operations}$ (cross-nonce schedule amortization) $\to 3,367\text{ operations}$
- **Stage 14:** $-21\text{ operations}$ (state propagation factorization) $\to 3,346\text{ operations}$
- **Total Historical Unique Savings:** $384 + 105 + 21 = 510\text{ operations}$
- **All Later Stages (Track B, Track C+D, Phase I, Phase II, Stages 1–4):** $\Delta C = 0$ new operations eliminated.
- **Current Authoritative Baseline:** $\mathbf{3,346\text{ operations/candidate}}$.

---

## 2. Exhaustive Matrix of Prior Evaluated Approaches

| Stage / Track | Evaluated Technique | Claimed / Hypothesized Mechanism | Experimental Outcome | Classification | Operations Credited |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Stage 10** | Message schedule prefix sharing | Rounds 0–2 of $W_t$ invariant across nonces | Valid, exact speedup measured | `BASELINE_INTEGRATED` | 384 (historical) |
| **Stage 11** | Threshold partitioning & Gray code | Ordering nonces by single-bit flips | Marginal saving outweighed by reordering | `FAILED_ROUTE` | 0 |
| **Stage 12** | Boolean ANF / AI circuit synthesis | Algebraic Normal Form simplification | Degree explodes exponentially past round 4 | `FAILED_ROUTE` | 0 |
| **Stage 13** | Cross-nonce schedule amortization | Interleaved $W_t$ computation across 4-way vector | Valid, exact reduction | `BASELINE_INTEGRATED` | 105 (historical) |
| **Stage 14** | State transition early-exit | Early abort on impossible carry patterns | 21 canonical operations factored | `BASELINE_INTEGRATED` | 21 (historical) |
| **Stage 15A** | Meet-in-the-Middle (MITM) | Backward computation from target meeting forward | Boundary matching space $2^{128}$ intractable | `NO_ADDITIONAL_REDUCTION` | 0 |
| **Track B** | Bitsliced SIMD SHA | Parallel bit-plane evaluation | High throughput, zero logical work reduction | `EXECUTION_SPEEDUP_ONLY` | 0 |
| **Track C+D**| Exact nonce-to-nonce operators | Linearized transfer functions $S(n+1) = U(S(n))$ | Nonlinear carry avalanche prevents linear map | `OVERHEAD_DOMINATED` | 0 |
| **Phase I** | Work-DAG semantic factorization | Common subexpression elimination across candidates | 247 shared nodes; 208 baseline, 39 overhead | `LINEAR_NO_MEANINGFUL_REUSE`| 0 |
| **Phase II**| Algebraic carry decomposition | Modular arithmetic carry-chain factoring | Carries cannot be decoupled without full ALU | `OVERHEAD_DOMINATED` | 0 |
| **Stage 1** | ENTROPY-IR & Accounting Engine | Formal Work Quantum $(I, F, O, \Gamma)$ & cost ledger | Foundation for multi-resource accounting | `INFRASTRUCTURE` | 0 |
| **Stage 2** | Three-Tier Benchmark Suite | N-body, FDTD, SHA-256d entropy spectrum | N-body: 19.01x; FDTD: 9.29x; SHA: 1.0000x | `BENCHMARK_VERIFIED` | 0 |
| **Stage 3** | Compression Compiler | Work-DAG factorization & cost auditor | Automated compiler verifies structured compression | `COMPILER_VERIFIED` | 0 |
| **Stage 4** | Transformation Cache Engine | Types A–F transformation reuse across instances | Nonce delta transitions cost 3350 ops (> 3346) | `NO_ADDITIONAL_REDUCTION` | 0 |

---

## 3. Classification Taxonomy for QHFT Operations

Every operation evaluated in Stage 4 QHFT must be audited against the Global Compiler Ledger and assigned one of four mutually exclusive statuses:

1. **`NEW`:** A genuinely new operation eliminated from full SHA-256d evaluation that was never factored in Stages 10, 13, 14, Phase I/II, or Stages 1–4. Must have a deterministic canonical ID: `STAGE4.QHFT.*`.
2. **`OVERLAP`:** An operation previously claimed or evaluated in another stage. Receives **0 credit**.
3. **`BASELINE_INTEGRATED`:** Historical optimization (e.g. Stage 10/13/14 message schedule prefix) already incorporated into the 3,346 baseline. Receives **0 credit**.
4. **`REDISCOVERY`:** Independent rediscovery of a previously failed route (e.g., linear delta approximations, bitslice throughput without operation reduction, approximate neural predictors). Receives **0 credit** and must be classified accordingly.

---

## 4. Key Lessons & Constraints for Stage 4 QHFT

1. **The Round Diffusion Barrier:**
   In SHA-256, word 3 of block 2 is the nonce. Within rounds $t=0 \dots 4$, perturbation is localized. Beyond round $t=5$, bitwise choice ($\text{Ch}$), majority ($\text{Maj}$), rotations ($\Sigma_0, \Sigma_1$), and modular additions ($+_{2^{32}}$) generate exponential bit diffusion. By round 16, every internal state bit depends nonlinearly on the nonce bits.
2. **Reduced-Round Laboratory is Essential:**
   Full 64-round SHA cannot be directly simplified by inspection. Investigating round counts $r \in [1, 2, 4, 8, 16, 32, 64]$ allows us to observe the exact round boundary where linear, spectral, or low-rank representations break down.
3. **Prediction is Not Proof:**
   A predictor $q(n)$ that ranks nonces can improve average search order, but unless an exact certificate $C(n)=0 \implies P(n)=0$ is proven mathematically with $\text{FP}=0$ and $\text{FN}=0$, every candidate must still be verified with full SHA-256d.
4. **Total Work Accounting:**
   $C_{\text{QHFT}} = C_{\text{basis}} + C_{\text{representation}} + C_{\text{transform}} + C_{\text{transition}} + C_{\text{prediction}} + C_{\text{certificate}} + C_{\text{decode}} + C_{\text{exact\_verification}} + C_{\text{memory}} + C_{\text{lookup}} + C_{\text{control}} + C_{\text{transfer}} + C_{\text{construction}}$.
   If $C_{\text{QHFT}} \ge C_{\text{independent}}$, the method must be reported as having failed.
