# Research Methodology — Crypto2

## Core Rules
1. **Dynamic Instrumentation Over Manual Comments:** Every primitive operation count comes from `OpCounter`, which increments on each executed `add32`, `xor`, `and`, `or`, `not`, `shr`, or `rotr`.
2. **Independent Oracle Exactness:** Optimized outputs are verified bit-for-bit against both `research.stage51` (`sha256d_reference`) and Python's `hashlib.sha256` (C/OpenSSL).
3. **Explicit Category Separation:**
   - **Algorithmic Factorization (Stages 57, 61, 62, 63, 64):** Eliminates header/padding-invariant arithmetic and modular additions (`4,592 → 4,233` primitive ops; `1,200 → 1,092` `add32` ops).
   - **Boolean-Gate Minimization (Stage 70):** Rewrites `Ch` (`4→3`), `Maj` (`5→4`), and constant-pair `Ch` (`4→2`), reducing abstract Boolean ops (`4,233 → 3,987`) while leaving `add32` unchanged. **ISA caveat:** x86-64 `ANDN` (BMI1), ARM `BIC`, and `SHA-NI` alter machine instruction counts.
   - **Throughput / Parallelism (Stages 86–90):** Multi-lane NumPy `uint32` vectorization and multithreading scale hashes/second without reducing per-candidate arithmetic ops.
   - **Memory & Layout (Stages 91–92):** Heap footprint (`tracemalloc`) and 64-byte alignment / contiguity benchmarks.
   - **Physical Hardware Telemetry (Stages 93, 95, 96, 97):** Explicitly marked `NOT MEASURED ON CURRENT HARDWARE` where privileged RAPL, MSR, thermal, or PMC drivers are unavailable.
4. **Honest Status Classification:**
   - `PASS`: Experiment executed cleanly, invariants verified, exactness preserved (note: a `PASS` experiment can `FALSIFIED` an optimization hypothesis!).
   - `INCONCLUSIVE`: Cannot be concluded due to missing hardware sensors or lack of universal mathematical proof.
   - `FAIL`: Verification error or execution failure.
5. **Statistical Honesty:** Exact one-sided Clopper-Pearson zero-error upper bound `p_upper = 1 - (1 - conf)^(1/N)` and Wilson 95% score intervals are computed from measured `N` and observed error count `k`.
