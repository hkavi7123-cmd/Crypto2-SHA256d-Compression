# Thread-Safe Nonce Range Scheduler

## 1. Disjoint Range Guarantee
The PFTA scheduler partitions the 32-bit nonce space into non-overlapping contiguous intervals:
$$\text{Worker } i \leftarrow [S_i, S_i + C_i)$$
where $S_{i+1} = S_i + C_i$.
No two workers ever evaluate overlapping nonces ($\cap \text{Interval}_i = \emptyset$).

## 2. Dynamic Chunk Sizing
Chunk size $C$ is dynamically adapted across $[1\text{K}, 1\text{M}]$ nonces:
- Small chunks during startup / warmup to minimize ramp latency.
- Large chunks during sustained high-throughput execution to amortize thread synchronization.

## 3. Immediate Target Interruption
Upon discovery of a block hash meeting target difficulty:
1. Atomically set `is_stopped = 1` and `target_found = 1`.
2. Cease further range allocations.
3. Trigger independent dual-oracle certification.
