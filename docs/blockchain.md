# Blockchain Integration Documentation — Crypto2 Platform

## Bitcoin Block Header Format

Standard Bitcoin block headers are exactly 80 bytes (640 bits):

| Field | Size | Byte Order | Description |
|:---|:---|:---|:---|
| `version` | 4 bytes | Little-Endian | Block version number |
| `prev_block_hash` | 32 bytes | Internal Byte-Order | 256-bit hash of the previous block header |
| `merkle_root` | 32 bytes | Internal Byte-Order | 256-bit Merkle tree root of transactions |
| `nTime` | 4 bytes | Little-Endian | Unix epoch timestamp |
| `nBits` | 4 bytes | Little-Endian | Compact representation of block target |
| `nonce` | 4 bytes | Little-Endian | 32-bit candidate nonce |

## Known Block Vectors

The integration layer is verified against deterministic known Bitcoin block vectors (`research/blockchain/known_vectors.json`):
- Genesis Block (#0) (`nonce=2083236893`) -> Hash `000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f`
- Block #1 (`nonce=2573394689`) -> Hash `00000000839a8e6886ab5951d76f411475428afc90947ee320161bbf18eb6048`
- Block #2 (`nonce=1889418792`) -> Hash `00000000d1145790a8694403d4063f323d499e655c83426834d4ce2f8dd4a2ee`
- Block #3 (`nonce=2595206198`) -> Hash `00000000c937983704a73af28acdec37b049d214adbda81d7e2a3dd146f6ed09`
- Block #4 (`nonce=2145410362`) -> Hash `0000000099c744455f58e6c6e98b671e1bf7f37346bfd4cf5d0274ad8ee660cb`
- Block #170 (`nonce=2900867883`) -> Hash `bda70d7ecdf60f6ca4cffd40ab144a003d5029982a35d70f3b3769f13e834d1e`
