# EXTRANONCE AND MERKLE-ROOT DEPENDENCY GRAPH REPORT

**Project:** QUANTUM-WORK / Computational Compression  
**Topic:** Inter-Block Extranonce / Merkle-Root Structural Mapping  

---

## 1. Executive Summary

This report establishes the exact mathematical serialization and SHA-256 block allocation
connecting a miner's variable **extranonce** $E$ to the final **SHA-256d** proof-of-work hash.

### Key Structural Findings:
1. **Merkle-Root Straddling:** The 32-byte Merkle root is located at header byte offsets **36 through 67**.
   Because SHA-256 Block 0 spans bytes **0 through 63**, the Merkle root strictly **straddles the Block 0 / Block 1 boundary**:
   - **28 bytes (7 words: $W_9 \dots W_{15}$)** fall into **Block 0**.
   - **4 bytes (1 word: $W_0$)** fall into **Block 1**.
2. **Block 0 Midstate Invalidation:** In ordinary mining with a fixed extranonce, Block 0 is 100% constant, allowing its 64-round compression to be precomputed once and amortized across $2^{32}$ nonces. However, whenever the extranonce changes, words $W_9 \dots W_{15}$ change, **completely invalidating the Block 0 midstate**.
3. **Cost Multiplier:** Evaluating an extranonce candidate requires:
   - Re-evaluating coinbase SHA-256d ($pprox 2 \times 3,350$ ops)
   - Re-evaluating the Merkle path ($2D \times 3,350$ ops for depth $D$)
   - Re-evaluating Block 0 ($3,350$ ops)
   - Re-evaluating Block 1 to Round 61 (3,346 ops)
   Sweeping extranonces is strictly **more computationally expensive** per candidate than sweeping nonces.

---

## 2. Full Dependency DAG

```text
Extranonce E (4 to 8 bytes in Coinbase scriptSig)
    ↓
Coinbase Transaction Serialization (~100 to 150 bytes)
    ↓  [Double-SHA256, ~6,700 ops]
Coinbase TxID h_0 (32 bytes)
    ↓  [Merkle Tree Folding with Sibling Hashes s_1..s_D, 2D * 3,350 ops]
Merkle Root (32 bytes)
    ├── Bytes 0..27 (28 bytes) ──> Block 0, Words W_9..W_15  [ALIGNED TO BLOCK 0]
    └── Bytes 28..31 (4 bytes) ──> Block 1, Word W_0         [ALIGNED TO BLOCK 1]
                                     │
Block 0: [Version, PrevHash, MerkleRoot[0..27]]
    ↓  [Full 64 rounds, 3,350 ops - MUST BE RECOMPUTED PER EXTRANONCE]
Block 0 Midstate H_mid(E) (256 bits)
    ↓
Block 1: [MerkleRoot[28..31], Time, Bits, Nonce, Padding]
    ↓  [Initialized with H_mid(E), 64 rounds to Round 61, 3,346 ops]
Hash 1 Output (256 bits)
    ↓  [64 rounds of Hash 2 to Round 61, 3,346 ops]
Final Hash <= Target
```

---

## 3. Header Word Allocation Table

| Block Index | Word | Header Byte Range | Field Content | Depends on Extranonce $E$? | Depends on Nonce $N$? |
|---|---|---|---|---|---|
| **Block 0** | $W_0$ | 0..3 | Version (4 bytes) | **NO** (Constant) | **NO** |
| **Block 0** | $W_1 \dots W_8$ | 4..35 | PrevBlockHash (32 bytes) | **NO** (Constant) | **NO** |
| **Block 0** | $W_9$ | 36..39 | Merkle Root bytes 0..3 | **YES** | **NO** |
| **Block 0** | $W_{10}$ | 40..43 | Merkle Root bytes 4..7 | **YES** | **NO** |
| **Block 0** | $W_{11}$ | 44..47 | Merkle Root bytes 8..11 | **YES** | **NO** |
| **Block 0** | $W_{12}$ | 48..51 | Merkle Root bytes 12..15 | **YES** | **NO** |
| **Block 0** | $W_{13}$ | 52..55 | Merkle Root bytes 16..19 | **YES** | **NO** |
| **Block 0** | $W_{14}$ | 56..59 | Merkle Root bytes 20..23 | **YES** | **NO** |
| **Block 0** | $W_{15}$ | 60..63 | Merkle Root bytes 24..27 | **YES** | **NO** |
| **Block 1** | $W_0$ | 64..67 | Merkle Root bytes 28..31 | **YES** | **NO** |
| **Block 1** | $W_1$ | 68..71 | Timestamp (4 bytes) | **NO** (Constant) | **NO** |
| **Block 1** | $W_2$ | 72..75 | nBits / Target (4 bytes) | **NO** (Constant) | **NO** |
| **Block 1** | $W_3$ | 76..79 | Nonce (4 bytes) | **NO** | **YES** |
| **Block 1** | $W_4$ | 80..83 | Padding `0x80000000` | **NO** (Constant) | **NO** |
| **Block 1** | $W_5 \dots W_{14}$ | 84..123 | Padding `0x00000000` | **NO** (Constant) | **NO** |
| **Block 1** | $W_{15}$ | 124..127 | Length `640` | **NO** (Constant) | **NO** |

---

## 4. Analytical Verdict

Because the extranonce modifies 7 words in Block 0 and 1 word in Block 1, while the nonce modifies strictly word $W_3$ in Block 1:
1. Sweeping the nonce $N$ keeps all 16 words of Block 0 constant and keeps words $W_0, W_1, W_2, W_4..W_{15}$ of Block 1 constant.
2. Sweeping the extranonce $E$ invalidates the Block 0 midstate, adding thousands of extra SHA-256 operations per extranonce candidate.
3. Any mining strategy that attempts to search across the extranonce dimension incurs significant additional overhead unless the nonce space ($2^{32}$) has been completely exhausted.