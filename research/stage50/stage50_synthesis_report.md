# Stage 50: Cross-Stage Compression Synthesis and New Hypothesis Selection

**Date:** 2026-10-04  
**Scope:** Read-only synthesis of saved Stage 1–49 reports and results. This Stage 50 artifact is the only new file. No mining or pool activity was run.

## Executive Finding

The reproducible pattern is constant-factor specialization, not sublinear evaluation. The strongest repeated exact structures are template-invariant prefix work, fixed SHA padding/schedule terms, state-register shifts, and a target-specific final-word relation. These structures support real operation skipping when their costs and overlap are counted once. The later residual, basis, operator, and bidirectional experiments found exact descriptions or inverses, but not reusable candidate transformations that lowered total work. Stage 47 Part 2 is the narrow exception in the newest experiments: it saves five modeled units per candidate by omitting unused final feed-forward additions, after its comparison overhead.

No artifact supports a 100x or sublinear computational-compression claim. Reported operation counts are not one harmonized unit system, so ratios below remain local to their cited ledger.

## Hypothesis Comparison

| Stage(s) | Hypothesis tested | Measured conclusion |
|---|---|---|
| 1–3 | Output-delay/predicate propagation; collective or affine nonce evaluation; interval, modular-set, BDD, and range certificates | Early output relations and tiny shared prefixes exist. Bounds and symbolic sets quickly become uninformative or expensive; no sublinear SHA-256d evaluation was established. The reported small early-filter gains are constant-factor and model-specific. |
| 4 | Carry-save/prefix representations; linear-plus-carry decomposition; differential bundles; multiround composition; global CSE; shared batches; invariant subspaces | Carry resolution, nonlinear mixing, and nonce-dependent schedule expansion defeat the proposed cross-round/batch factoring. Small reported factors did not survive all carry, correction, and representation costs. |
| 5 | ROBDD/OBDD, carry transducers, nonce partitioning, SAT/SMT inversion, target factoring, hybrid symbolic execution | Decision diagrams/transducers grew rapidly; solver/preimage routes cost more than direct evaluation or remained underconstrained. No verified work reduction resulted. |
| 6 | Treewidth/separators, tensor networks, carry automata, e-graphs, superoptimization, ANF/Walsh structure, partial evaluation | General graph/factorization routes did not scale. Local Boolean rewrites and fixed-constant specialization can reduce a local gate/operation count; they do not establish batch compression. The report's small-circuit results are not full-width universal lower bounds. |
| 7 | Whole-round operators, coordinate/basis changes, functional decomposition, memoization, cross-round factoring, low-rank separation, multipoint evaluation, DRDP | DRDP/direct stream indexing and balanced arithmetic produced a reported exact constant-factor operation reduction; basis changes, low-rank, multi-input, and symbolic powering failed or cost more. Hardware latency/throughput gains are separate. |
| 8 | Prefix certification, interval/bit dependency, backward constraints, MITM, second-hash specialization, target specialization, partial evaluation | Exact final-word certification and fixed Hash-2 padding specialization survived. The reported pipeline cost was 3,540 versus a 3,856 midstate baseline. Backward/MITM/interval routes did not reduce work. |
| 9 | Predicate algebra, nonce partitions/bit trees, exact SAT, batch structure, target-bit filters, lower-bound routes | No general non-evaluative search method survived exactness and total-cost accounting. The report records a constant-factor batch/predicate result, not sublinear scaling. |
| 10 | Partial evaluation, schedule pruning, nonce batching, algebraic identities | Independent audit validates 3,472 operations/candidate against 3,856 and corrects the 3,390 claim: an 82-operation deduction was counted twice. This is an exact, modest constant-factor result, not a 10^9x result. |
| 11 | Exact backward predicate slicing and staged target checks | Logical model reports 3,064 versus 3,088 for ordinary losing candidates, but SHA-NI extraction/branch overhead erased the physical improvement; boundary targets can incur overhead. Alpha remained approximately 1. |
| 12 | FPGA specialization, pipelining, and parallel engines | Physical validation was blocked because no board/toolchain was available. RTL/resource proposals are not measured hardware results. |
| 13–14 | Cross-nonce DAG/partial evaluation/bitslicing; non-sequential filters and round-60 early abort | Stage 13 reports 3,367 operations and Stage 14 reports 21 unique operations of early-abort credit, leading later reports to use a 3,346 combined baseline. These figures conflict with Stage 10's independent 3,472 audit and are not reconciled in this synthesis. Bitslicing is hardware parallelism, not fewer logical SHA operations. |
| 15A | Round-cut meet-in-the-middle over 11 split points | Reported 3,467–3,478 operations/candidate versus its 3,346 baseline; no reduction. Intermediate tables and lookup/verification costs outweighed any sharing. |
| 16A | Reversible quantum circuit for SHA-256d/PoW | Exact reversible circuit; sliding-window scheduling reduced peak qubits 58.51%, and padding/constant synthesis reduced T-count 8.09%. These are circuit-resource improvements, not a classical SHA operation reduction or a newly measured quantum speedup. |
| 17–19 | Hierarchical/exact shared execution graphs and general compute compression | Structured non-SHA workloads can share algebraic work. At the SHA-256d endpoint, HCC/ESEG report no incremental reduction over their frozen optimized baseline and alpha approximately 1. |
| 20–21 | Physical instruction/dataflow and energy optimization | Reports include a 3,472-to-3,088 operation comparison, but attribute the reduction to the already-known algorithmic kernel. Register residency reduced traffic/runtime in separate experiments without changing SHA arithmetic. Energy telemetry/results are platform metrics, not computational compression. |
| 22 | Hoist two invariant early rounds outside the kernel loop | The report measures fewer inner-loop instructions for a shared template. This is exact common-prefix work and overlaps earlier prefix specialization; its 79.95x “CCF” is an energy-derived metric, not a ratio of SHA operations. |
| 23–27 | 100x throughput/energy pushes: affinity, P/E-core scheduling, pipelining, power isolation, and operating points | Throughput and package/PP0 ECF moved with hardware settings. No new candidate-independent SHA transformation was measured; whole-package 100x was not sustained. |
| 28 | NEXUS nonce-family state/transition reuse | Distinct transition objects remained candidate-specific; reported CCF was 0.9913 and alpha approximately 1. No new state reuse. |
| 29 | Target-aware round-60/61 exact rejection | Reported 88 effective operations saved (3,088 to 3,000) for losing candidates under its local model, with exact predicate checks and alpha 1. This is a genuine target-specific constant-factor opportunity, not sublinear compression. |
| 30 | Whole-package energy optimization | Improved physical operating-point results; SHA work model unchanged from the optimized kernel. |
| 31 | Residual-of-residual compression (ROC) | Level 1 reports a small factor (CCF 1.0237 in its model); recursive Level 2 falls below 1 (0.9494). Residual complexity reaches dense state behavior and alpha is approximately 1. |
| 32 | Compress the transition operator rather than the residual | Predicate-aware result is bounded by the Stage 29 filter; non-predicate operator families have OCF at or below 1. Operator application stays candidate-proportional; alpha approximately 1. |
| 33–37 | Sustained energy, uncore-floor reduction, adaptive operating-point control | Whole-package ECF varied, with reported sustained records around 78–80x and transient peaks higher. These are energy/hardware outcomes; operation-count CCF stayed at the previously defined kernel value. |
| 38 | Residual-expansive/SIMD lane representation | Exact, but 2,470 ops/hash versus 2,466.14 control (+3.86 modeled units/hash); throughput changed slightly while energy/hash worsened. It is parallel execution, not computational compression. |
| 39 | Pool/protocol integration | Systems validation, not a new computational-compression hypothesis. This synthesis did not run or repeat any pool activity. |
| 40 | Carry-save nonce algebra; differential sparsity; target/backward inversion; matrix-rank expansion; bitslicing | All five SHA-specific routes failed to reduce candidate work; bitslicing was less dense than native SHA-NI. The broad theoretical claims in the report should be read as reported evidence, not universal proofs. |
| 41 | Fourteen cross-candidate representations, including functional superposition, transducers, polynomial interpolation, generating functions, and multi-header batching | Exact common prefix work is retained; candidate-specific work remains linear. Reported 2,454 ops/hash uses a different accounting baseline and does not support a sublinear result. |
| 42 | Search partitions, target navigation, backward preimages, branch-and-bound, reachable sets, certificates, candidate-set algebra, residual hierarchies | No new reusable candidate classes or sublinear work. Hierarchical residual OAF is below 1; alpha is approximately 1. The 2,454 figure carries forward the Stage 41 model. |
| 43 | No matching Stage 43 report/result artifact found in this checkout | No Stage 43 conclusion is inferred. |
| 44 | Exact XOR-differential future-transition classes | Complete signatures (state plus schedule suffix) were unique for tested candidates. Signature construction itself was charged; no future work was eliminated. |
| 45 | Residual XOR/GF(2) bases and sparse/adjacent-difference encodings | Finite sampled residuals have exact compact bases, but rank/correction/encoding/reconstruction/carry-analysis work scales with candidates. Total CCF 0.150234 in its model; no computational compression. |
| 46 | SHA transformation factorization, then reusable-operator substitution | Exact reconstructions, but carry-dependent work and reuse overhead dominate. Part 2 reports 43,873 ops notionally reused versus -175,492 net reuse gain; CCF 0.761159 and alpha approximately 1. |
| 47 | Exact 193-bit final-predicate representation; then early exit at final feed-forward | The 193-bit representation is not a work saving by itself. Part 2 skips six or seven unused feed-forward adds after all 64 rounds; on its 1,360 tested candidates the net modeled saving is 6,800 units (5/candidate), exact but very small and target-specific. |
| 48 | Pairwise/reusable XOR, modular-add, rotation/shift, Ch/Maj, schedule-delta operators | Pairwise deltas reconstruct by definition but require target states to construct. First-pair reuse fails on later pairs; carry-sensitive XOR propagation fails frequently. Total work exceeds baseline; zero SHA operations eliminated. |
| 49 | Forward/backward round splits at rounds 16/32/48 in both nonce-dependent compressions | Inversion recovers every tested middle state, but all 6 split classes had unique state-plus-suffix-schedule structures. Backward and reconstruction work increase total work; no SHA operations eliminated. |

Primary evidence includes [the Stage 10 audit](../../docs/STAGE10_AUDIT_VERDICT.md), [the Stage 10 progress synthesis](../../docs/STAGE10_COMPLETE_RESEARCH_PROGRESS_REPORT.md), [Stage 29](../../docs/STAGE29_PREDICATE_COMPRESSION_FINAL.md), [Stage 31](../../docs/STAGE31_FINAL_REPORT.md), [Stage 32](../../docs/STAGE32_FINAL_REPORT.md), [Stage 38](../../docs/STAGE38_RESIDUAL_COMPUTE_EXPANSION_REPORT.md), [Stage 42](../../docs/STAGE42_FINAL_REPORT.md), and the isolated [Stage 44](../stage44/stage44_report.md) through [Stage 49](../stage49/part1/stage49_part1_report.md) reports.

## Assumptions That Repeatedly Failed

1. **Small finite fit implies a general operator.** Exact residual/basis fits on a tested family did not predict unseen nonce transitions; pair-specific deltas are descriptions, not reusable transformations.
2. **Nonce adjacency or batching preserves a sparse differential.** Schedule/state differences spread through modular additions, Ch/Maj, and rotations; exact future signatures stayed unique in tested domains.
3. **Carries can be deferred or treated as XOR-linear.** Carry-save, carry transducers, XOR-differential propagation, and basis methods either needed carry resolution or accumulated candidate-specific corrections.
4. **A compact representation means fewer operations.** Stage 45 bases and Stage 47's 193-bit predicate encoding reduced representation size, not SHA work. Construction, corrections, decoding, matching, and verification must be charged.
5. **Invertibility or a midpoint automatically gives meet-in-the-middle savings.** Rounds are invertible given their schedule, but producing endpoints/schedules and matching/reconstructing cost work; Stage 49 found no repeated middle structure.
6. **Predicate bits can be pruned early without a proof.** Sound rejection exists only when a final-word relation certifies it; speculative earlier pruning yielded false negatives or no bound.
7. **General symbolic/collective methods collapse cryptographic work.** SAT/BDD/ANF/tensor/DAG representations either expanded, remained linear, or paid equivalent decoding work.
8. **Independent optimizations multiply.** Several reports reused already-credited prefix, padding, or target work. Stage 10's 3,390 claim is the clearest audited double count; Stage 13/14/15 and later baselines also differ and require ledger reconciliation.
9. **Throughput, ECF, CCF, and operation counts are interchangeable.** SIMD, SHA-NI, multicore execution, register residency, lower J/hash, qubit count, and gate/T-count changes are separate metrics. Energy/throughput gains do not establish fewer SHA operations.
10. **A fitted alpha below one proves sublinear work.** Finite-size intercepts, model choice, and measurement noise can move an estimate. Across the SHA endpoints, reported alpha values are approximately 1; Stage 50 does not assume alpha below 1.

## Exact Reusable Structures Discovered

These are exact, but only the first items have repeatedly supported direct classical SHA work reduction:

1. **Per-template midstate:** The first 64 header bytes are invariant across nonce trials and can be compressed once per job/template.
2. **Fixed first-pass prefix:** Block 1 words before nonce injection are fixed. Early rounds/schedule terms (commonly rounds 0–2) can be hoisted; a later Stage 22 kernel reports rounds 0–1 hoisting that overlaps this same structure.
3. **Fixed padding and zero schedule terms:** Bitcoin's 80-byte header tail and the second SHA-256 32-byte digest block have known padding/length words and zero regions. Constant folding and zero-addition pruning are exact.
4. **MSB addition/XOR identity:** $(x+2^{31})\bmod 2^{32}=x\oplus 2^{31}$, with the audited rotation/Ch propagation used by the schedule specialization. This is a local exact identity, not a general XOR/add commutation law.
5. **SHA register delay line:** Six round registers are shifted copies of prior registers. DRDP uses direct stream indexing to avoid representation/move work; this is structural dataflow reuse, not cross-candidate state reuse.
6. **Final-word target relation:** The Hash-2 register relation connecting the final high word to an earlier round enables exact early rejection for applicable targets. It is target-specific and saves only trailing work.
7. **Small local Boolean identities:** Factored Ch/Maj forms are exact gate-level rewrites; their benefit depends on the implementation/cost model and does not create cross-candidate reuse.
8. **Finite-family exact encodings:** Stage 45 residual bases and Stage 48 pairwise XOR/add deltas reconstruct observed states exactly; Stage 49 inverse rounds reconstruct exact midpoints. None yielded a reusable candidate operator with net SHA-work savings.

No exact reusable full middle-state/suffix structure across distinct candidates was found in the measured Stage 44 or Stage 49 sets. Stage 46's reported reusable-operation count was negative after its reuse overhead.

## Measured Work Versus Other Improvements

**Reported operation reductions, each within its own model:** Stage 7 DRDP; Stage 8's 3,856-to-3,540 result; the independently audited Stage 10 3,856-to-3,472 result; Stage 11's logical 3,088-to-3,064 losing-candidate filter (no physical gain on SHA-NI); Stage 29's 3,088-to-3,000 target-aware model; Stage 31's small Level-1 ROC factor with Level 2 regressing; and Stage 47 Part 2's five net modeled units/candidate. Later reports use 3,346, 3,088, 3,000, 2,466.14, and 2,454-unit baselines with differing inclusion rules. These cannot be added or compared as one common operation ledger without reconciliation.

**Not computational work reduction:** Stage 13/Stage 22 bitslicing or vector width; Stage 20 register/memory traffic and runtime; Stages 22–37 energy/affinity/throughput results; Stage 16A qubit and reversible-gate reductions; and Stage 38 SIMD lane expansion. Stage 38 in fact reports more modeled work than its frozen control despite a small hashrate change.

## Properties Not Yet Adequately Tested

1. **Full-width Boolean structure of the final predicate as a function of nonce bits.** Prior ANF/spectral work emphasized reduced-width circuits or intermediate states; sampled output differentials do not determine the whole 32-bit nonce function.
2. **Higher-order nonce derivatives of the final predicate.** Adjacent-pair/XOR differences do not characterize derivatives over multi-bit affine nonce cubes or how target comparisons alter those derivatives.
3. **Injectivity and collision fibers of the complete compression map including feed-forward.** Round inversion with a known schedule is not a proof that the feed-forward compression map is bijective, nor a collision analysis over its reachable inputs.
4. **Exact reachable-image constraints at the SHA-256d pass boundary.** Most specialization treats Hash 2's input as an arbitrary 256-bit digest or exploits only padding. Its exact dependence on a fixed-header, 32-bit nonce family has not been synthesized as a proven restricted-domain operator with full construction cost.
5. **Transferable exact structure across block templates.** Prefix work is reusable within one fixed template; the reports do not establish a shared operator or certificate that transfers across independent headers/extranonces.

These are open experimental questions, not assumed sources of savings. The Stage 43 evidence gap and conflicting historical operation ledgers also remain unresolved.

## Exactly Three Next Hypotheses

### H1 — Low-Degree Algebraic Structure of the Full PoW Predicate on Nonce Cubes

- **Mechanism:** Treat the exact Boolean predicate $P(n)=[\mathrm{SHA256d}(H,n)\le T]$ as a function of $k$ free nonce bits on a fixed affine subcube. Fit a bounded-degree algebraic normal form (ANF) from part of the cube and test its truth table on every remaining point.
- **Why different:** Earlier ANF/spectral analyses used reduced-width state functions; Stage 44/48 focused on state/operator differences. This tests the complete canonical SHA-256d predicate over real 32-bit nonce encodings on exhaustively enumerable subdomains.
- **Measurable prediction:** At least one tested cube has degree/support small enough that shared monomial evaluation and XOR accumulation cost less than evaluating the omitted candidates with the same-model SHA-256d baseline. Record degree, term count, synthesis work, apply work, and exact savings separately.
- **Exactness requirement:** Exhaustive equality with the canonical predicate for every point in each tested cube; FP=0, FN=0. No inference beyond those cubes without a separate proof.
- **Falsification criterion:** No bounded-degree fit is exact on held-out cube points, or construction plus application plus correction/verification costs at least the direct SHA work. A constant all-FALSE fit on a hard target does not count; include a nontrivial target and report acceptance counts.
- **Possible computational-saving mechanism:** A genuinely sparse low-degree predicate could permit shared monomial generation over a nonce cube, replacing many full SHA evaluations with one shared Boolean feature computation and per-candidate accumulation.

### H2 — Injectivity and Collision Structure of Feed-Forward Compression

- **Mechanism:** Separate the reversible 64-round state permutation (given a fixed schedule) from the feed-forward map $C_m(H)=H+R_m(H)$, with addition component-wise modulo $2^{32}$. Search for collisions and characterize fibers, first exhaustively at small word widths and then on structured/full-width samples.
- **Why different:** Stage 49 reversed round steps from known endpoints; that does not answer whether the complete feed-forward compression map is one-to-one. This isolates the mathematical boundary that makes round inversion insufficient.
- **Measurable prediction:** Collision count/fiber-size distribution versus width and message block; cost of any exact inverse or collision certificate versus the forward compression cost.
- **Exactness requirement:** Every reported collision is verified word-for-word; any claimed injectivity theorem must cover the full stated domain, not only sampled states.
- **Falsification criterion:** A single verified collision falsifies injectivity; if injective, an inverse whose construction/application cost is not below forward evaluation falsifies the proposed saving route.
- **Possible computational-saving mechanism:** A low-cost inverse or exploitable fiber structure could support a backward target search or eliminate redundant final-state computations. No saving follows from reversibility alone.

### H3 — Exact Hash-2 Specialization on the Reachable Pass-1 Digest Image

- **Mechanism:** For one fixed header template and a bounded nonce subdomain, represent the exact set of Pass-1 digests and synthesize a Hash-2/predicate evaluator with don't-care freedom only outside that reachable set.
- **Why different:** Existing Hash-2 specialization uses fixed padding and constant schedule words; Stage 45/46 test bases and operators on sampled states. This uses the full relation from nonce to reachable Pass-1 digest as the restricted domain for second-pass synthesis.
- **Measurable prediction:** A compact circuit/DAG may reduce per-candidate Hash-2 work on a held-out part of the same nonce subdomain; report image size, representation, construction, application, correction, and verification costs.
- **Exactness requirement:** Every reconstructed Pass-1 digest, final digest, and predicate equals the canonical oracle over the complete declared subdomain; FP=0, FN=0.
- **Falsification criterion:** The restricted evaluator fails on any declared candidate, does not generalize from synthesis to held-out candidates, or total cost including image construction and validation is no lower than the canonical pipeline.
- **Possible computational-saving mechanism:** Reachability constraints could simplify otherwise-unnecessary Hash-2 branches or schedule/state cases, beyond fixed padding constants.

## Selection and Small Part 1 Design

**Selected: H1, the full-predicate nonce-cube ANF test.** Selection is based only on novelty of the measured object and ease of exhaustive exact testing: it has a small, finite truth table, uses the canonical oracle directly, and can be falsified without asserting a global SHA lower bound. It is not selected because success is expected.

**Small experiment:**

1. Fix the Genesis 76-byte header prefix and use eight deterministic nonce cubes, each with $k=8$ free bits and 24 fixed nonce bits.
2. Define four low-byte cubes as $n=(p\ll8)|i$ for $i\in[0,255]$ and $p\in\{0,\texttt{0x13579B},\texttt{0x800000},\texttt{0xFFFFFF}\}$. Define two high-byte cubes as $n=(i\ll24)|s$ for $s\in\{\texttt{0x0055AA},\texttt{0x00C0FF}\}$. Define two interleaved-bit cubes by varying positions $\{0,4,8,12,16,20,24,28\}$ and $\{1,5,9,13,17,21,25,29\}$ respectively, with all other bits fixed to zero.
3. Evaluate all 256 points in every cube against both a nontrivial diagnostic target ($T=2^{255}-1$) and the Genesis difficulty-1 target. Record acceptance counts so a constant-false fit cannot masquerade as useful structure. Use a fixed seeded shuffle of each cube's indices to select 128 training rows and 128 held-out rows.
4. Fit ANFs with degree caps $d=1,2,3,4,8$ over GF(2) using only training labels; predict all held-out labels, then compare the selected fit against all oracle labels in the cube.
5. Count monomials, nonlinear ANDs, XOR accumulation, fit/construction work, application work, correction work, verification work, and storage bits. Compare online application cost with the same-model canonical SHA-256d cost; report discovery/verification cost separately and do not hide it in an amortization claim.
6. Exactness gate: a candidate ANF is considered exact only if it matches all 256 oracle predicate values in that cube with FP=FN=0. Any claimed transfer to another cube/header requires a fresh exact test or proof.
7. Stop after this Part 1. Promote no compression claim unless total measured computational work is lower after construction and all corrections; report alpha without presuming it is below one.

The experiment is deliberately small and may simply confirm dense/high-degree behavior. Its value is a clean, exact measurement of a previously under-tested function domain, not an expected breakthrough.

## Accounting and Evidence Caveats

- Stage 10's independent audit rejects the 3,390 figure and validates 3,472 under its model. Later artifacts report Stage 13/14 combined 3,346, Stage 17/20 3,088, Stage 29 3,000, and Stage 40–42 figures near 2,454–2,466.14. Their ledgers use different baselines, inclusion rules, and names for CCF/ECF; no sum or ratio across them is asserted here.
- Stage 31–32 and Stage 40–42 contain broad claims about injectivity, entropy, impossibility, or full-domain lower bounds that do not follow solely from finite candidate samples. This report treats the measured sweeps as evidence over their tested domains and does not restate those claims as universal theorems.
- Stage 43 has no matching artifact in this checkout. Nothing is inferred for that stage.
- The Stage 39 report records historical pool activity, but this Stage 50 analysis performed none.