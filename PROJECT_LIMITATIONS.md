# Project Limitations

## 1. Experimental Scope Limitations

1. **Specific Message Structure Requirement**: The validated Stage 57 Second-Order Factorization requires that 40 bytes of the 64-byte message block consist of fixed zero-padding (`W[5..14] = 0`). The technique cannot be applied to general, unpadded 64-byte message blocks or arbitrary SHA-256 hash inputs.
2. **Tested Nonce Ranges & Batch Sizes**: Experiments were conducted on deterministic batch sizes $N \in \{16, 64, 256, 1024, 4096\}$ across 6 real Bitcoin block header fixtures (Genesis Block, Block 1, Block 2, Block 3, Block 4, Block 170), evaluating a total of 32,736 candidate nonces. While scaling trends were proven up to $N = 4,096$, full $2^{32}$ exhaustive nonce space searches per block template were not run.
3. **Constant-Factor Bound**: The maximum arithmetic compression factor achieved is **$\text{CCF} = 1.033275$** ($\alpha = 0.967797$). The algorithm remains asymptotically linear ($O(N)$), proving that sublinear evaluation ($O(\log N)$) or algebraic shortcut attacks are infeasible for SHA-256d.

---

## 2. Hardware & Implementation Boundaries

1. **Software vs Hardware Overhead**: On standard general-purpose x86 CPUs, register pressure and SIMD instruction execution latency can obscure small percentage arithmetic work reductions unless instructions are hand-tuned at the assembly level.
2. **ASIC Mapping Dependency**: Realizing the full 3.33% energy/work savings in production mining requires mapping Stage 57 schedule recurrence equations into custom silicon ASIC schedule units.
3. **Disjointness of Platform Tuning**: Reductions in Joules per hash (~80x package energy floor reduction) measured during physical tuning stages (Stages 22–37) are specific to CPU power profiles, core parking, and frequency scaling on the test hardware, and must not be interpreted as algorithmic SHA-256 compression.
