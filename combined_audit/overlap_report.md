# Global Operation Overlap Audit Report

**Baseline Operations**: 3472
**Total Overlap Events Detected**: 75
**Distinct Overlapping Operations**: 75

## 1. Pairwise Intersections

| Stage Pair | Overlapping Operations | Accounting Treatment |
|:---|:---:|:---|
| `Stage10` ∩ `Stage13` | **0** | Deduplicated via Set Union |
| `Stage10` ∩ `Stage14` | **75** | Deduplicated via Set Union |
| `Stage13` ∩ `Stage14` | **0** | Deduplicated via Set Union |

**Triple Overlap (`Stage10 ∩ Stage13 ∩ Stage14`)**: **0**

## 2. Itemized Duplicate Claims (Sample)

| Operation ID | First Claimed By | Also Claimed By | Counted as New Saving? |
|:---|:---:|:---:|:---:|
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA1.ROTR6` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA1.ROTR11` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA1.ROTR25` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA1.XOR1` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA1.XOR2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.CH.AND` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.CH.NOT_AND` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.CH.XOR` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA0.ROTR2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA0.ROTR13` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA0.ROTR22` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA0.XOR1` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.SIGMA0.XOR2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.MAJ.AND1` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.MAJ.AND2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.MAJ.XOR` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.T1.ADD_K` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.T1.ADD_W` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.STATE.ADD_E` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND61.STATE.ADD_A` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA1.ROTR6` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA1.ROTR11` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA1.ROTR25` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA1.XOR1` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA1.XOR2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.CH.AND` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.CH.NOT_AND` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.CH.XOR` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA0.ROTR2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA0.ROTR13` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA0.ROTR22` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA0.XOR1` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.SIGMA0.XOR2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.MAJ.AND1` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.MAJ.AND2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.MAJ.XOR` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.T1.ADD_K` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.T1.ADD_W` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.STATE.ADD_E` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND62.STATE.ADD_A` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.SIGMA1.ROTR6` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.SIGMA1.ROTR11` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.SIGMA1.ROTR25` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.SIGMA1.XOR1` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.SIGMA1.XOR2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.CH.AND` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.CH.NOT_AND` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.CH.XOR` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.SIGMA0.ROTR2` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| `SHA256D.HASH2.EARLY_EXIT.ROUND63.SIGMA0.ROTR13` | `Stage10` | `['Stage14']` | **NO (OVERLAP)** |
| ... and 25 more overlapping operations | | | |
