"""Independent Batch Recurrence Measurement."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stage10.pipeline_constructive import Stage10ConstructiveScanner

hdr_76 = bytes([0x55] * 76)
scanner = Stage10ConstructiveScanner(hdr_76, 0)

batch_sizes = [1, 2, 4, 8, 16, 32, 64, 256, 1024]
results = []
for B in batch_sizes:
    hits, avg_ops = scanner.scan_range(1000, B)
    tot = avg_ops * B
    results.append((B, tot, avg_ops))

print(f"{'B':<6} | {'Total Ops':<12} | {'Avg Ops/Cand':<14} | {'G(B) vs B=1':<12}")
print("-" * 52)
c1 = results[0][1]
for B, tot, avg in results:
    g_b = (B * c1) / tot
    print(f"{B:<6} | {tot:<12.1f} | {avg:<14.3f} | {g_b:<12.5f}")
