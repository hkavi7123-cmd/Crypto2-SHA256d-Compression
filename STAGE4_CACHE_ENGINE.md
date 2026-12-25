# STAGE 4 — TRANSFORMATION CACHE ENGINE: DETAILED SOFTWARE SPECIFICATION

**Document:** Transformation Cache Engine Module & Specification  
**Stage:** Stage 4  
**Date:** 2026-09-28  

---

## 1. Directory Structure

```
cache/
    __init__.py
    cache_entry.py              # TransformationCacheEntry data class & serialization
    cache_engine.py             # TransformationCacheEngine core registry & query engine
    cache_policy.py             # CachePolicy enum & decision gates (Policies 1–4)
    break_even.py               # Analytical & empirical N_break_even solver
    transform_types.py          # Implementations for Types A, B, C, D, E, F
    ledger_integration.py       # STAGE4.CACHE.* global ledger integration

experiments/stage4/
    __init__.py
    stage4_bench.py             # Comprehensive Stage 4 benchmark across all workloads & policies
    sha256_cache_investigation.py # Dedicated SHA-256d nonce-transition & cache reuse study
    generate_stage4_artifacts.py# Dumps JSON ledgers, manifests, and tables

artifacts/stage4/
    cache/                      # Serialized deterministic JSON cache entries
    codegen/                    # Emitted standalone cached target Python modules
    ledgers/                    # stage4_global_ledger.json, stage4_new_operations.json, etc.
    stage4_results.json         # Master machine-readable benchmark results
    stage4_transformations.json # Discovered and cached transformation specifications
    stage4_cache_manifest.json  # Manifest of active cache entries
```

---

## 2. Core Class Specifications

### 2.1 `TransformationCacheEntry` (`cache/cache_entry.py`)
- Represents a single immutable, deterministic cached transformation.
- Attributes:
  - `transformation_id`: str (e.g., `STAGE4.TRANS.TYPE_A.001`)
  - `source_workload_id`: str
  - `transformation_type`: str (`TYPE_A` to `TYPE_F`)
  - `input_signature`: str (canonical hash of input constraints)
  - `state_signature`: str (canonical hash of invariant state)
  - `dependency_signature`: str (DAG topological hash)
  - `preconditions`: Dict[str, Any]
  - `transformation_graph`: Dict[str, Any]
  - `output_mapping`: Dict[str, str]
  - `verification_rule`: Dict[str, Any]
  - `costs`: Dict[str, float] (construction, lookup, apply, verify, memory, transfer)
  - `break_even`: Dict[str, Any] (n_break_even, asymptotic_ccr, asymptotic_mu)
  - `exactness_class`: str (`EXACT`, `NUMERICALLY_APPROXIMATE`, `HEURISTIC`, `INVALID`)
  - `provenance`: str
  - `ledger_operation_ids`: List[str]
- Methods:
  - `matches_preconditions(input_context: Dict[str, Any]) -> bool`
  - `to_dict() -> Dict[str, Any]`
  - `to_json() -> str`
  - `from_dict(d: Dict[str, Any]) -> TransformationCacheEntry`

### 2.2 `TransformationCacheEngine` (`cache/cache_engine.py`)
- In-memory and on-disk deterministic transformation cache registry.
- Methods:
  - `register_transformation(entry: TransformationCacheEntry) -> bool`
  - `lookup_transformation(workload_id: str, input_sig: str, state_sig: str, context: Dict) -> Optional[TransformationCacheEntry]`
  - `apply_cached_transformation(entry: TransformationCacheEntry, target_inputs: List[Any]) -> Tuple[List[Any], Dict[str, float]]`
  - `execute_with_policy(policy: CachePolicy, workload_name: str, N: int, baseline_fn, transform_fn, context: Dict) -> CacheExecutionResult`
  - `save_manifest(filepath: str) -> None`

### 2.3 `BreakEvenAnalyzer` (`cache/break_even.py`)
- Methods:
  - `compute_break_even(c_single: float, c_construct: float, c_lookup: float, c_apply: float, c_verify: float, c_storage: float = 0.0) -> Tuple[int, float, float]`
  - Returns: `(n_break_even, asymptotic_ccr, asymptotic_mu)`

### 2.4 `SHA256CacheInvestigator` (`experiments/stage4/sha256_cache_investigation.py`)
- Investigates:
  1. Adjacent nonce transitions ($n \to n+1$)
  2. Nonce stride transitions ($n \to n+\Delta$)
  3. Carry-boundary transitions ($0\text{x}\dots\text{ff} \to 0\text{x}\dots 00$)
  4. Nonce block prefix sharing (historical Stage 10/13/14 classified as `BASELINE_INTEGRATED`)
- Measures actual ALU operations, bitwise exactness against Python `hashlib` oracle ($FP=0, FN=0$), and cache overhead.
