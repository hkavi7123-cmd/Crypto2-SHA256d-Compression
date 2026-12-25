# NOVEL COMPUTATIONAL PRIMITIVE DISCOVERY — EXPERIMENTAL PLAN

**Document:** Master Experimental Plan for Candidate Primitive Verification  
**Project:** QUANTUM-WORK / Computational Compression  
**Objective:** Empirically verify the falsification thresholds of the three candidate novel primitives, validate exactness on Bitcoin block headers, execute multi-resource cost accounting, and run the scaling suite against the 3,346 baseline.

---

## 1. Experimental Methodology & Step-by-Step Sequence

In strict compliance with Section 27 of the research mandate, the experiment follows this exact workflow:

1. **Step 1: Prior-Work & Novelty Map** (`docs/NOVEL_PRIMITIVE_PRIOR_WORK_MAP.md`): Completed.
2. **Step 2: Mathematical Formulation & Falsification Analysis** (`docs/NOVEL_PRIMITIVE_THEORY.md`): Completed.
3. **Step 3: Implementation of Cheap Empirical Falsification Tests** (`experiments/novel_primitive/`):
   - **Module 1 (`monoid_trajectory_engine.py`):** Measure exact transition costs for Candidate 1 across trajectories $\{S_t(n)\}$.
   - **Module 2 (`multipoint_degree_engine.py`):** Measure algebraic degree expansion and subproduct tree division cost for Candidate 2.
   - **Module 3 (`residue_sieve_engine.py`):** Measure CRT reconstruction frequency and arithmetic penalty for Candidate 3.
   - **Module 4 (`master_novel_experiment.py`):** Orchestrate all tests, execute scaling suite across $N \in [2 \dots 65536]$, and emit all JSON artifacts to `results/`.
4. **Step 4: Exactness Battery (`tests/test_novel_primitive.py`):**
   - Verify bitwise exactness against Bitcoin Genesis block.
   - Test 13 nonce patterns with $\text{FP}=0$ and $\text{FN}=0$.
5. **Step 5: Weak-Hardware Profiling:**
   - Execute single-core / low-resource benchmark on local hardware (Intel i5-12450HX).
6. **Step 6: Regression Testing:**
   - Execute full repository test suite (311 tests) with 0 regressions.
7. **Step 7: Final Reporting & Stop Condition:**
   - Produce `docs/NOVEL_PRIMITIVE_RESULTS.md` and `docs/NOVEL_PRIMITIVE_AUDIT.md`.
   - Halt execution.

---

## 2. Experimental Metrics & Formulas

- **Authoritative Classical Baseline:**
  $$C_{\text{baseline}}(N) = 3,346 \times N$$
- **Computational Compression Ratio (CCR):**
  $$CCR(N) = \frac{C_{\text{baseline}}(N)}{C_{\text{total\_physical}}(N)}$$
- **Marginal Computational Cost:**
  $$\mu(N) = \frac{C_{\text{total}}(N) - C_{\text{total}}(N/2)}{(N/2) \times 3,346}$$
- **Power-Law Scaling Exponent:**
  $$\log C_{\text{total}}(N) = \log a + \alpha \log N \implies C(N) = a N^\alpha$$

---

## 3. Stop Conditions

If all three candidate primitives demonstrate $CCR \le 1.0000$ and $\mu(N) \ge 1.0000$ after comprehensive accounting:
- Enforce the stop condition.
- Classify the outcome strictly as `NOVEL_PRIMITIVE_NO_MEANINGFUL_COMPRESSION`.
- Report the definitive empirical findings without fabricating results.
