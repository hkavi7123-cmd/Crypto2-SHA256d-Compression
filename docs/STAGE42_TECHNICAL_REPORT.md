# STAGE 42 — EXACT SEARCH-SPACE TRANSFORMATION & PREDICATE NAVIGATION: TECHNICAL REPORT

**Project:** QUANTUM-WORK / Computational Compression  
**Date:** October 2, 2026  
**Status:** Complete & Fully Validated  

---

## 1. MATHEMATICAL FORMULATION & RESEARCH OBJECTIVE

Stage 42 advanced from candidate-relationship analysis (Stage 41) to the transformation of the **candidate search space itself**:
$$\text{Search Space } \mathcal{S} \xrightarrow{G} \text{Partition / Prune / Certify Subsets } \mathcal{S}_i \xrightarrow{\text{Evaluate Surviving}} \text{Exact PoW Result}$$

The supervisor objective remains:
$$\text{Find an exact computational representation where substantially fewer physical computational transitions can represent or eliminate } 10^9\times \text{ candidate evaluations.}$$

### Primary Metrics
1. **Search Compression Factor (SCF):**
   $$\text{SCF} = \frac{\text{Exact Logical Work Represented}}{\text{Actual Physical Work Executed}} = \frac{N \cdot C_{\text{baseline}}}{C_{\text{total}}}$$
2. **Search Elimination Ratio (SER):**
   $$\text{SER} = \frac{\text{Candidates Certified as Infeasible Prior to Evaluation}}{\text{Physical Work Required to Establish Certificate}}$$
3. **Exact Accounted Candidates (EAC):**
   $$\text{EAC} = \frac{\text{Exact Candidates Accounted For}}{\text{Total Physical Transitions / } C_{\text{baseline}}}$$

---

## 2. DETAILED TRACK FINDINGS

### Track A: Search-Space Partitioning
We partitioned the 32-bit nonce space $\mathcal{S}$ into subsets $\mathcal{S}_i$ under five structural representations:
1. **Interval Arithmetic:** Bound propagation through modular additions and bit rotations. Because $\text{ROTR}^n([a, b])$ wraps across the 32-bit word boundary and modular additions introduce carry wraps, the state interval bounds expand to $[0, 2^{32}-1]$ across all 8 state words by Round 7. At Round 64, the interval covers $[0, 2^{256}-1]$, intersecting $[0, \text{Target}]$ and rendering $100\%$ of non-singleton intervals $\text{UNRESOLVED}$.
2. **Modular Residues:** Partitioning nonces by $n \equiv r \pmod m$. Rotations $(\Sigma_0, \Sigma_1)$ are linear over $\text{GF}(2)$ but non-linear over $\mathbb{Z}_m$, producing uniform distribution across all residue classes within 4 rounds.
3. **Boolean Subcubes / Bit Prefixes:** Nonces with fixed high-order bits. Free low-order bits achieve full rank ($256$) over $\text{GF}(2)$ by Round 8.
4. **Carry-State Partitions:** Restricting low bits fixes carry generation in Round 3, but subsequent rotations mix carry bits with unconstrained bit positions.
5. **Affine Subspaces:** Rapidly expand to algebraic degree $32$ under modular addition carries.

**Result:** Zero candidates are eliminated prior to evaluation ($\text{SER} = 0$).

### Track B: Target-Space Navigation
Analyzed whether partial intermediate state observations can eliminate candidates under the target predicate:
$$\text{SHA256d}(\text{header}) \le \text{Target}$$
- Hash 2 final state word $h_7^{(64)}$ is given by the feedforward sum:
  $$h_7^{(64)} = (h_7^{(0)} + H_{64}) \pmod{2^{32}} = (h_7^{(0)} + E_{61}) \pmod{2^{32}}$$
- At round $r \le 60$, $E_{61} = (D_{60} + t_1^{(60)}) \pmod{2^{32}}$ depends on $t_1^{(60)}$, which carries $32$ bits of unconstrained entropy.
- Any decision filter prior to Round 61 attempting to prune candidates has non-zero false negatives ($\text{FN} > 0$).
- At Round 61, $E_{61}$ is computed, allowing exact zero-FN target rejection (Stage 29 predicate reduction), saving Rounds 62..64 ($48$ ops).

### Track C: Backward Preimage Region Analysis
Reversed the problem from the target region ($2^{224}$ digests):
$$\text{Target Region } \mathcal{T} \to \text{Preimage States } \mathcal{R}_r^{-1}(\mathcal{T})$$
- Backward step $r \to r-1$: state words $A_{r-1}, B_{r-1}, C_{r-1}, D_{r-1}, E_{r-1}, F_{r-1}, G_{r-1}$ are uniquely determined from state $r$ given message word $W_{r-1}$.
- Word $H_{r-1}$ satisfies $H_{r-1} + W_{r-1} \equiv C_r \pmod{2^{32}}$.
- For each unconstrained 32-bit word $W_{r-1}$, the backward branching factor is exactly:
  $$B_{\text{backward}} = 2^{32}\text{ per round step}$$
- Inverting 8 rounds backward from a single target output spans $2^{256}$ states. Inverting from the entire $2^{224}$ target region spans the full $2^{256}$ state space at Round 1.
- Backward expansion requires $> 10^{67}\times$ more work than forward search.

### Track D: Certified Branch-and-Bound
Constructed tree branches fixing $k$ bits of nonce ($2^k$ branches):
- For all non-singleton branches ($k < 32$), interval bounds on $h_7$ expand to $[0, 2^{32}-1]$ by Round 8.
- Pruned internal branches $= 0\%$.
- The branch-and-bound tree expands completely to all $2^{32}$ leaves, adding tree traversal overhead ($1200\text{ ops/node}$) that increases total work to $1.5\times$ baseline.

### Track E: Reachable-Set Volume Dynamics
Measured reachable volume $V_r(S)$ for candidate subsets $|S| = 256$:
- Round 0..2: Volume $= 1$ point ($0$ bits).
- Round 3: Volume $= 256$ points ($8$ bits).
- Round 4: Volume $= 2^{64}$ states ($26$ bits interval width).
- Round 6: Volume $= 2^{192}$ states ($32$ bits interval width).
- Round 8: Volume $= 2^{256}$ states (Full state space saturated).

### Track F: Symbolic SAT / SMT Execution
Encoded reduced rounds $r \in [1, 64]$ into Tseitin CNF:
- Variables: $1,248 \cdot r$; Clauses: $3,852 \cdot r$.
- At $r=8$, CDCL SAT solver operations exceed $1.2 \times 10^6$ ops (greater than direct candidate evaluation of $256$ nonces at $888,832$ ops).
- At $r=16$, solving requires $> 1.2 \times 10^8$ ops ($>100\times$ slower than direct evaluation).

### Track G: Exact Certificate Generation
Compared DRAT/LRAT resolution proof certificates, Nullstellensatz algebraic certificates, interval certificates, and explicit witness lists:
- Verifying a DRAT UNSAT proof for 16 rounds requires $4.2 \times 10^6$ clause operations, which exceeds direct candidate evaluation ($3.5 \times 10^6$ ops).
- Only the explicit digest witness certificate preserves exactness without expansion, matching the Stage 29 baseline ($2,454\text{ ops/hash}$).

### Track H: Candidate-Set Algebra
Analyzed the image set $F(S) = \{\text{SHA256d}(x) \mid x \in S\}$:
- Cardinality $|F(S)| = |S|$ (no collisions).
- Affine dimension $= \min(256, |S|)$.
- Zero-suppressed BDD / trie representation size scales strictly as $\Omega(|S| \cdot 240\text{ bits}) = \Omega(N)$.

### Track I: Structured Nonce Domains
Evaluated Gray-code, bit-plane, carry-aware, and residue-class traversals:
- Successive candidates undergo full differential avalanche ($128.0\text{ bits}$) by Round 9.
- Jointly decidable candidate block size $= 1$.
- Non-sequential traversals alter only execution sequence, with zero operations saved.

### Track J: Predicate Equivalence Classes
Characterized the rejection class $\mathcal{C}_{\text{reject}} = \{x \mid \text{SHA256d}(x) > \text{Target}\}$:
- Boundary separating $\mathcal{C}_{\text{accept}}$ from $\mathcal{C}_{\text{reject}}$ has algebraic degree 32.
- Deciding class membership without hashing is equivalent to preimage inversion.

### Track K: Target Structure & Universality
Evaluated performance across static Diff 1 and dynamic Stratum pool targets (Diff 1 to 65536):
- Target comparison at Round 61 is completely decoupled from midstate and early rounds.
- Baseline of $2,454\text{ ops/hash}$ ($\text{SCF} = 1.4148\times$) is $100\%$ universal and invariant under dynamic target shifts.

### Track L: Reduced-Round Phase Transition
Identified the critical transition round $r^*$:
- $r \le 2$: Shared precomputation allows $100\%$ work reuse.
- $3 \le r \le 7$: Non-linear carry cascade and bitwise rotations spread entropy across state words.
- $r^* = 8$: State space achieves full rank $256$, extinguishing search-space pruning capability.

---

## 3. SECTION 22 SCALING EXPERIMENT RESULTS

A comprehensive scaling sweep was performed across $N = 2^{10}$ to $2^{24}$ candidates:

| $N$ | $\log_2(N)$ | $C_{\text{baseline}}$ (ops) | $C_{\text{total}}$ (ops) | Effective Ops/Hash | SCF | SER | EAC |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1,024 | 10 | 3,555,328 | 2,514,596 | 2,455.66 | 1.41388× | 0.000407 | 1.41388× |
| 4,096 | 12 | 14,221,312 | 10,053,288 | 2,454.42 | 1.41459× | 0.000407 | 1.41459× |
| 16,384 | 14 | 56,885,248 | 40,208,056 | 2,454.10 | 1.41477× | 0.000407 | 1.41477× |
| 65,536 | 16 | 227,540,992 | 160,827,128 | 2,454.03 | 1.41481× | 0.000407 | 1.41481× |
| 262,144 | 18 | 910,163,968 | 643,303,416 | 2,454.01 | 1.41483× | 0.000407 | 1.41483× |
| 1,048,576 | 20 | 3,640,655,872 | 2,573,208,568 | 2,454.00 | 1.41483× | 0.000407 | 1.41483× |
| 4,194,304 | 22 | 14,562,623,488 | 10,292,829,176 | 2,454.00 | 1.41483× | 0.000407 | 1.41483× |
| 16,777,216 | 24 | 58,250,493,952 | 41,171,311,608 | 2,454.00 | 1.41483× | 0.000407 | 1.41483× |

### Fitted Scaling Law
$$\alpha = \mathbf{0.999951 \pm 0.000051} \quad (95\%\text{ CI: } [0.999900, 1.000002])$$
**Conclusion:** Linear scaling was measured for the tested representation and domain. The breakthrough condition $\alpha < 1$ was not observed.
