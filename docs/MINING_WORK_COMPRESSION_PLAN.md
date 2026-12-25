# STRICT BITCOIN MINING WORK COMPRESSION — EXPERIMENTAL PLAN

**Document:** Master Experimental Plan for Mining-Work Layer Verification  
**Project:** QUANTUM-WORK / Strict Bitcoin Mining Work Compression  
**Objective:** Empirically verify the falsification thresholds of the three candidate mining-work models, validate exact Bitcoin consensus compliance on real block headers, execute complete physical-work accounting, and run the scaling suite against the 3,346 canonical baseline.

---

## 1. Experimental Methodology & Step-by-Step Sequence

In strict compliance with Section 24 of the research instructions, the execution proceeds as follows:

1. **Step 1: Audit Repository & Build Prior-Work Map** (`docs/MINING_WORK_COMPRESSION_PRIOR_WORK_MAP.md`): Completed.
2. **Step 2: Mathematical Formulations & Complexity Bounds** (`docs/MINING_WORK_COMPRESSION_THEORY.md`): Completed.
3. **Step 3: Implementation of Cheap Empirical Falsification Tests** (`experiments/mining_work_compression/`):
   - **Module 1 (`multidimensional_factorization.py`):** Measure cost of multi-dimensional header rolling across $(nNonce, \text{extraNonce}, nTime)$ vs the 3,346 baseline.
   - **Module 2 (`inverse_backward_search.py`):** Measure backward ARX branching factor and state space explosion from target $H_{64} \le T$.
   - **Module 3 (`prehash_filter.py`):** Measure Strict Avalanche Criterion false negative rate ($\text{FN} > 0$) for candidate pre-hash filters on Hash 1.
   - **Module 4 (`master_mining_experiment.py`):** Master experiment coordinator, running scaling suite across $N \in [2 \dots 65536]$, validating Bitcoin Genesis block, and emitting all JSON datasets to `results/`.
4. **Step 4: Exactness Battery (`tests/test_mining_work_compression.py`):**
   - Validate bitwise exactness against Bitcoin Genesis block (block 0).
   - Test 13 nonce patterns with $\text{FP}=0$ and $\text{FN}=0$.
5. **Step 5: Physical Work Accounting & Scaling:**
   - Audit all operations against the Global Ledger.
   - Fit empirical power-law exponent $\alpha$.
6. **Step 6: Regression Testing:**
   - Execute the complete repository test suite (316 tests) to ensure zero regressions.
7. **Step 7: Final Reporting & Enforced Stop Condition:**
   - Produce `docs/MINING_WORK_COMPRESSION_RESULTS.md` and `docs/MINING_WORK_COMPRESSION_AUDIT.md`.
   - Halt execution.

---

## 2. Experimental Formulas & Accounting Metrics

- **Authoritative Baseline Work:**
  $$W_{\text{independent}}(N) = 3,346 \times N$$
- **Mining-Work Total Work:**
  $$W_{\text{total}}(N) = W_{\text{common}} + W_{\text{search}} + W_{\text{residual}} + W_{\text{verification}} + W_{\text{overhead}}$$
- **Computational Compression Ratio (CCR):**
  $$CCR(N) = \frac{W_{\text{independent}}(N)}{W_{\text{total}}(N)}$$
- **Marginal Computational Cost:**
  $$\mu(N) = \frac{W_{\text{total}}(N) - W_{\text{total}}(N/2)}{(N/2) \times 3,346}$$
- **Power-Law Scaling Exponent:**
  $$\log W_{\text{total}}(N) = \log a + \alpha \log N \implies W(N) = a N^\alpha$$

---

## 3. Stop Conditions

If all candidate models fail to produce $CCR > 1.0000$ and $\mu(N) < 1.0000$:
- Halt execution immediately.
- Classify the outcome strictly as `NO_MEANINGFUL_MINING_WORK_COMPRESSION`.
- Never manipulate or fabricate results to meet the $10^9$ target.
