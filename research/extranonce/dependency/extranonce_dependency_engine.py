"""
Experiment A: Exact Extranonce / Merkle-Root Dependency Graph Engine
Constructs the mathematically exact dependency graph for:
    Extranonce E
        -> Coinbase Transaction
        -> Coinbase SHA-256d (txid)
        -> Merkle Tree Sibling Folding
        -> Merkle Root (32 bytes)
        -> Block Header Serialization (80 bytes)
        -> SHA-256 Block 0 Words (W_0..W_15)
        -> SHA-256 Block 1 Words (W_0..W_15)
        -> Full SHA-256d Hash

Derives the exact serialization and byte offsets showing how Merkle Root
straddles Block 0 and Block 1 in Bitcoin consensus.
"""

import hashlib
import struct
from typing import Dict, Any, List, Tuple

class ExtranonceDependencyEngine:
    """
    Analyzes the complete dataflow and word allocations from Extranonce to SHA-256 blocks.
    """
    def __init__(self):
        pass

    def build_coinbase_tx(self, block_height: int, extranonce: int) -> bytes:
        """
        Builds a canonical Bitcoin coinbase transaction with BIP34 height and 4-byte extranonce.
        """
        # Version: 1 (4 bytes, little-endian)
        tx = struct.pack("<I", 1)
        
        # In-counter: 1
        tx += b"\x01"
        
        # Outpoint: 32 bytes 0x00, index 0xFFFFFFFF
        tx += b"\x00" * 32
        tx += struct.pack("<I", 0xFFFFFFFF)
        
        # ScriptSig: BIP34 height serialization + extranonce
        # Height encoding (e.g. 100,000 = 0x03 0xa0 0x86 0x01)
        height_bytes = block_height.to_bytes((block_height.bit_length() + 7) // 8, "little")
        script = bytes([len(height_bytes)]) + height_bytes
        # Append 4-byte extranonce
        extranonce_bytes = struct.pack("<I", extranonce)
        script += b"\x04" + extranonce_bytes # Push 4 bytes extranonce
        
        # Script length
        tx += bytes([len(script)]) + script
        
        # Sequence: 0xFFFFFFFF
        tx += struct.pack("<I", 0xFFFFFFFF)
        
        # Out-counter: 1
        tx += b"\x01"
        
        # Value: 50 BTC (50 * 10^8 satoshis)
        tx += struct.pack("<Q", 5000000000)
        
        # ScriptPubKey: standard P2PKH (25 bytes)
        # OP_DUP OP_HASH160 20-bytes OP_EQUALVERIFY OP_CHECKSIG
        dummy_p2pkh = b"\x76\xa9\x14" + b"\x11" * 20 + b"\x88\xac"
        tx += bytes([len(dummy_p2pkh)]) + dummy_p2pkh
        
        # Locktime: 0
        tx += struct.pack("<I", 0)
        
        return tx

    def compute_txid(self, tx_bytes: bytes) -> bytes:
        """Computes double-SHA256 txid of a transaction."""
        return hashlib.sha256(hashlib.sha256(tx_bytes).digest()).digest()

    def compute_merkle_root(self, coinbase_txid: bytes, sibling_hashes: List[bytes]) -> bytes:
        """
        Computes Merkle root given coinbase txid and list of sibling hashes up the tree.
        In Bitcoin, Merkle tree pairs are hashed as SHA256d(left || right).
        """
        current = coinbase_txid
        for sibling in sibling_hashes:
            current = hashlib.sha256(hashlib.sha256(current + sibling).digest()).digest()
        return current

    def analyze_header_word_straddling(self, merkle_root_32: bytes) -> Dict[str, Any]:
        """
        Maps the 32-byte Merkle root into the exact 80-byte header words:
          - Header Bytes 0..3: Version (4 bytes) -> Block 0, Word W_0
          - Header Bytes 4..35: PrevBlockHash (32 bytes) -> Block 0, Words W_1..W_8
          - Header Bytes 36..63: MerkleRoot first 28 bytes -> Block 0, Words W_9..W_15 (7 words!)
          - Header Bytes 64..67: MerkleRoot last 4 bytes -> Block 1, Word W_0 (1 word!)
          - Header Bytes 68..71: Timestamp (4 bytes) -> Block 1, Word W_1
          - Header Bytes 72..75: nBits (4 bytes) -> Block 1, Word W_2
          - Header Bytes 76..79: Nonce (4 bytes) -> Block 1, Word W_3
          - Header Bytes 80..127: Padding -> Block 1, Words W_4..W_15
        """
        # Unpack Merkle root into 8 big-endian 32-bit words
        mr_words = struct.unpack(">8I", merkle_root_32)
        
        block0_merkle_words = mr_words[0:7] # W_9..W_15 (7 words = 28 bytes)
        block1_merkle_words = mr_words[7:8] # W_0 (1 word = 4 bytes)

        return {
            "merkle_root_hex": merkle_root_32[::-1].hex(),
            "block0_words_affected": [9, 10, 11, 12, 13, 14, 15],
            "block0_words_count": 7,
            "block0_constant_words": [0, 1, 2, 3, 4, 5, 6, 7, 8], # Version + PrevHash
            "block1_words_affected": [0],
            "block1_words_count": 1,
            "block1_constant_words": [1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            "block1_nonce_word": 3,
            "midstate_invalidated_by_extranonce": True,
            "merkle_straddle_proof": (
                "The 32-byte Merkle root starts at byte offset 36 of the 80-byte header. "
                "Block 0 ends at byte offset 64. "
                "Therefore, bytes 36..63 (28 bytes, 7 words: W_9..W_15) fall into Block 0, "
                "while bytes 64..67 (4 bytes, 1 word: W_0) fall into Block 1. "
                "When the extranonce changes, the Merkle root changes completely, which alters "
                "7 words in Block 0 and 1 word in Block 1. "
                "Crucially, altering words W_9..W_15 in Block 0 completely invalidates the Block 0 midstate, "
                "requiring a full 64-round re-evaluation of Block 0 for every distinct extranonce."
            )
        }

    def generate_dependency_report_markdown(self) -> str:
        """
        Generates docs/EXTRANONCE_DEPENDENCY_REPORT.md.
        """
        # Test sample with height 100,000 and extranonce 0x12345678
        tx = self.build_coinbase_tx(100000, 0x12345678)
        txid = self.compute_txid(tx)
        dummy_siblings = [b"\xaa" * 32, b"\xbb" * 32]
        mr = self.compute_merkle_root(txid, dummy_siblings)
        analysis = self.analyze_header_word_straddling(mr)

        lines = [
            "# EXTRANONCE AND MERKLE-ROOT DEPENDENCY GRAPH REPORT",
            "",
            "**Project:** QUANTUM-WORK / Computational Compression  ",
            "**Topic:** Inter-Block Extranonce / Merkle-Root Structural Mapping  ",
            "",
            "---",
            "",
            "## 1. Executive Summary",
            "",
            "This report establishes the exact mathematical serialization and SHA-256 block allocation",
            "connecting a miner's variable **extranonce** $E$ to the final **SHA-256d** proof-of-work hash.",
            "",
            "### Key Structural Findings:",
            "1. **Merkle-Root Straddling:** The 32-byte Merkle root is located at header byte offsets **36 through 67**.",
            "   Because SHA-256 Block 0 spans bytes **0 through 63**, the Merkle root strictly **straddles the Block 0 / Block 1 boundary**:",
            "   - **28 bytes (7 words: $W_9 \\dots W_{15}$)** fall into **Block 0**.",
            "   - **4 bytes (1 word: $W_0$)** fall into **Block 1**.",
            "2. **Block 0 Midstate Invalidation:** In ordinary mining with a fixed extranonce, Block 0 is 100% constant, allowing its 64-round compression to be precomputed once and amortized across $2^{32}$ nonces. However, whenever the extranonce changes, words $W_9 \\dots W_{15}$ change, **completely invalidating the Block 0 midstate**.",
            "3. **Cost Multiplier:** Evaluating an extranonce candidate requires:",
            "   - Re-evaluating coinbase SHA-256d ($\approx 2 \\times 3,350$ ops)",
            "   - Re-evaluating the Merkle path ($2D \\times 3,350$ ops for depth $D$)",
            "   - Re-evaluating Block 0 ($3,350$ ops)",
            "   - Re-evaluating Block 1 to Round 61 (3,346 ops)",
            "   Sweeping extranonces is strictly **more computationally expensive** per candidate than sweeping nonces.",
            "",
            "---",
            "",
            "## 2. Full Dependency DAG",
            "",
            "```text",
            "Extranonce E (4 to 8 bytes in Coinbase scriptSig)",
            "    ↓",
            "Coinbase Transaction Serialization (~100 to 150 bytes)",
            "    ↓  [Double-SHA256, ~6,700 ops]",
            "Coinbase TxID h_0 (32 bytes)",
            "    ↓  [Merkle Tree Folding with Sibling Hashes s_1..s_D, 2D * 3,350 ops]",
            "Merkle Root (32 bytes)",
            "    ├── Bytes 0..27 (28 bytes) ──> Block 0, Words W_9..W_15  [ALIGNED TO BLOCK 0]",
            "    └── Bytes 28..31 (4 bytes) ──> Block 1, Word W_0         [ALIGNED TO BLOCK 1]",
            "                                     │",
            "Block 0: [Version, PrevHash, MerkleRoot[0..27]]",
            "    ↓  [Full 64 rounds, 3,350 ops - MUST BE RECOMPUTED PER EXTRANONCE]",
            "Block 0 Midstate H_mid(E) (256 bits)",
            "    ↓",
            "Block 1: [MerkleRoot[28..31], Time, Bits, Nonce, Padding]",
            "    ↓  [Initialized with H_mid(E), 64 rounds to Round 61, 3,346 ops]",
            "Hash 1 Output (256 bits)",
            "    ↓  [64 rounds of Hash 2 to Round 61, 3,346 ops]",
            "Final Hash <= Target",
            "```",
            "",
            "---",
            "",
            "## 3. Header Word Allocation Table",
            "",
            "| Block Index | Word | Header Byte Range | Field Content | Depends on Extranonce $E$? | Depends on Nonce $N$? |",
            "|---|---|---|---|---|---|",
            "| **Block 0** | $W_0$ | 0..3 | Version (4 bytes) | **NO** (Constant) | **NO** |",
            "| **Block 0** | $W_1 \\dots W_8$ | 4..35 | PrevBlockHash (32 bytes) | **NO** (Constant) | **NO** |",
            "| **Block 0** | $W_9$ | 36..39 | Merkle Root bytes 0..3 | **YES** | **NO** |",
            "| **Block 0** | $W_{10}$ | 40..43 | Merkle Root bytes 4..7 | **YES** | **NO** |",
            "| **Block 0** | $W_{11}$ | 44..47 | Merkle Root bytes 8..11 | **YES** | **NO** |",
            "| **Block 0** | $W_{12}$ | 48..51 | Merkle Root bytes 12..15 | **YES** | **NO** |",
            "| **Block 0** | $W_{13}$ | 52..55 | Merkle Root bytes 16..19 | **YES** | **NO** |",
            "| **Block 0** | $W_{14}$ | 56..59 | Merkle Root bytes 20..23 | **YES** | **NO** |",
            "| **Block 0** | $W_{15}$ | 60..63 | Merkle Root bytes 24..27 | **YES** | **NO** |",
            "| **Block 1** | $W_0$ | 64..67 | Merkle Root bytes 28..31 | **YES** | **NO** |",
            "| **Block 1** | $W_1$ | 68..71 | Timestamp (4 bytes) | **NO** (Constant) | **NO** |",
            "| **Block 1** | $W_2$ | 72..75 | nBits / Target (4 bytes) | **NO** (Constant) | **NO** |",
            "| **Block 1** | $W_3$ | 76..79 | Nonce (4 bytes) | **NO** | **YES** |",
            "| **Block 1** | $W_4$ | 80..83 | Padding `0x80000000` | **NO** (Constant) | **NO** |",
            "| **Block 1** | $W_5 \\dots W_{14}$ | 84..123 | Padding `0x00000000` | **NO** (Constant) | **NO** |",
            "| **Block 1** | $W_{15}$ | 124..127 | Length `640` | **NO** (Constant) | **NO** |",
            "",
            "---",
            "",
            "## 4. Analytical Verdict",
            "",
            "Because the extranonce modifies 7 words in Block 0 and 1 word in Block 1, while the nonce modifies strictly word $W_3$ in Block 1:",
            "1. Sweeping the nonce $N$ keeps all 16 words of Block 0 constant and keeps words $W_0, W_1, W_2, W_4..W_{15}$ of Block 1 constant.",
            "2. Sweeping the extranonce $E$ invalidates the Block 0 midstate, adding thousands of extra SHA-256 operations per extranonce candidate.",
            "3. Any mining strategy that attempts to search across the extranonce dimension incurs significant additional overhead unless the nonce space ($2^{32}$) has been completely exhausted."
        ]

        return "\n".join(lines)
