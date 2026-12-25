# Stage 6 SHA-256 Canonical Intermediate Representation (SHA6_IR)

## 1. Mathematical Formalism

SHA-256 consists of two fundamentally distinct algebraic domains operating over 32-bit registers:
1. **The Boolean Field $(\mathbb{F}_2^{32}, \oplus, \land, \lor, \neg)$**: Bitwise XOR, AND, OR, NOT, ROTR, and SHR.
2. **The Integer Residue Ring $(\mathbb{Z}/2^{32}\mathbb{Z}, +)$**: Word addition modulo $2^{32}$, containing carry propagation dynamics.

SHA6_IR strictly preserves domain tags on all expressions and avoids treating modular addition as linear over $\mathbb{F}_2$.

## 2. Full 64-Round Graph Statistics

- **Total Directed Graph Nodes**: 2384
- **Critical Path Length (Graph Depth)**: 513
- **Average Fan-in**: 1.62 (Max: 2)
- **Average Fan-out**: 1.62 (Max: 11)
- **Average Intermediate Lifetime**: 49.43 steps (Max: 2376)
- **Cross-Round Dependency Edges**: 1232

### Node Operation Distribution

| Operation Type | Algebraic Domain | Count | Percentage |
| :--- | :--- | :---: | :---: |
| `INPUT` | Ring Z/(2^32 Z) | 24 | 1.01% |
| `ROTR` | Field GF(2)^32 | 576 | 24.16% |
| `SHR` | Field GF(2)^32 | 96 | 4.03% |
| `XOR` | Field GF(2)^32 | 640 | 26.85% |
| `ADD_MOD32` | Ring Z/(2^32 Z) | 600 | 25.17% |
| `CONST` | Ring Z/(2^32 Z) | 64 | 2.68% |
| `AND` | Field GF(2)^32 | 320 | 13.42% |
| `NOT` | Field GF(2)^32 | 64 | 2.68% |

### Structural Scaling vs Round Sweep

| Rounds ($r$) | Total Nodes | Graph Depth | Cross-Round Edges | Ring Nodes (Add/Const) | Field Nodes (Logic/Rot) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | 59 | 9 | 35 | 40 | 19 |
| 2 | 86 | 17 | 54 | 48 | 38 |
| 4 | 140 | 33 | 92 | 64 | 76 |
| 8 | 248 | 65 | 168 | 96 | 152 |
| 12 | 356 | 97 | 244 | 128 | 228 |
| 16 | 464 | 129 | 320 | 160 | 304 |
| 20 | 624 | 161 | 396 | 204 | 420 |
| 24 | 784 | 193 | 472 | 248 | 536 |
| 28 | 944 | 225 | 548 | 292 | 652 |
| 32 | 1104 | 257 | 624 | 336 | 768 |
| 40 | 1424 | 321 | 776 | 424 | 1000 |
| 48 | 1744 | 385 | 928 | 512 | 1232 |
| 56 | 2064 | 449 | 1080 | 600 | 1464 |
| 64 | 2384 | 513 | 1232 | 688 | 1696 |

## 3. Determinism & Verification

Every node in SHA6_IR is topologically indexed and deterministic. Concrete evaluation matches the NIST SHA-256 standard and Python `hashlib` byte-for-byte across all tested rounds.
