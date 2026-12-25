# STAGE 3 — COMPUTATIONAL COMPRESSION COMPILER: DETAILED COMPILER DESIGN

**Document:** Compiler Module & Interface Specification  
**Stage:** Stage 3  
**Date:** 2026-09-28  

---

## 1. Directory & Package Structure

```
compiler/
    __init__.py
    trace/
        __init__.py
        execution_tracer.py     # Deterministic execution tracing engine
    ir/
        __init__.py
        compiler_ir.py          # Rich compiler IR nodes, instructions, program graphs
    canonical/
        __init__.py
        canonicalizer.py        # Rewrite engine: commutative, CSE, constant folding
    factorization/
        __init__.py
        factorizer.py           # Cross-instance common subgraph & invariant extractor
    transform/
        __init__.py
        discovery.py            # Static invariant, delta recurrence, kernel extraction
    accounting/
        __init__.py
        cost_auditor.py         # MultiResourceCostLedger auditor & acceptance gate
        global_ledger.py        # Global set-union deduplication across compilations
    codegen/
        __init__.py
        target_codegen.py       # Emits standalone, runnable transformed target Python code
    compiler_pipeline.py        # Master end-to-end compiler orchestration pipeline

experiments/stage3/
    __init__.py
    stage3_bench.py             # Benchmark driver across 7 test workloads & scaling
    stage3_results.json         # Complete machine-readable experimental data

artifacts/stage3/
    dags/                       # Serialized Work-DAGs
    codegen/                    # Emitted target code files
    ledgers/                    # Operation & resource ledger JSONs
    plots/                      # Marginal cost and CCR scaling curves
```

---

## 2. Core Class Interfaces

### 2.1 `ExecutionTracer` (`compiler/trace/execution_tracer.py`)
- `start_instance(instance_id: int, region: str = "DEFAULT") -> None`
- `emit_op(op: OpType, inputs: List[Value], output_val: Any, constants: List[Any], resource: ResourceType, memory_effect: Dict) -> TraceEvent`
- `finish_instance() -> None`
- `to_ir_program() -> IRProgram`

### 2.2 `IRProgram` & `IRNode` (`compiler/ir/compiler_ir.py`)
- `IRNode`: encapsulates `node_id`, `op`, `inputs`, `output`, `constants`, `instance_id`, `region_id`, `semantic_signature`, `is_invariant`, `is_shared`.
- `IRProgram`: manages collection of `IRNode`s, topological ordering, input/output boundary analysis, dependency graphs.

### 2.3 `SemanticCanonicalizer` (`compiler/canonical/canonicalizer.py`)
- `canonicalize(program: IRProgram) -> IRProgram`
- Normalizes commutative operands by deterministic value ID ordering.
- Folds constant expressions at compile time.
- Applies identity rewrites ($x+0=x, x\times 1=x$).
- Deduplicates structurally equivalent expressions via semantic signatures.

### 2.4 `GraphFactorizer` (`compiler/factorization/factorizer.py`)
- `factorize(program: IRProgram) -> FactorizationResult`
- Identifies invariant nodes (identical operations and constant inputs across all instances).
- Identifies shared subgraphs $\mathcal{G}_{\text{shared}}$ computed once.
- Constructs residual subgraphs $\mathcal{G}_{\text{residual}, i}$ for each instance.
- Isolates cut interface values $\mathcal{I}$.

### 2.5 `TransformationDiscovery` (`compiler/transform/discovery.py`)
- Investigates:
  1. Static invariant extraction
  2. Delta recurrence: $F(x_{k+1}) = T(F(x_k), \Delta_k)$
  3. Shared kernel / Green's function factorization
  4. Multi-instance batch sharing

### 2.6 `CostAuditor` (`compiler/accounting/cost_auditor.py`)
- Computes:
  - $W_{\text{independent}}(N) = N \cdot C(1)$
  - $W_{\text{shared}}$, $W_{\text{residual}}$, $W_{\text{construction}}$, $W_{\text{lookup}}$, $W_{\text{verification}}$, $W_{\text{transfer}}$
  - $\text{CCR}(N) = W_{\text{independent}} / W_{\text{total}}$
  - $\mu(N) = \Delta W / \Delta W_{\text{ind}}$
- Applies Acceptance Gate: rejects if $W_{\text{total}} \ge W_{\text{independent}}$ or $\mu(N) \ge 1.0$.

### 2.7 `TargetCodeGenerator` (`compiler/codegen/target_codegen.py`)
- Generates standalone Python code implementing:
  - `precompute_shared_state()`
  - `evaluate_instance_residual()`
  - `evaluate_ensemble()`
- Emits execution verification harnesses.
