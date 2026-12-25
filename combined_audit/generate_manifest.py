"""Canonical Operation Manifest Generator for SHA-256d Bitcoin PoW.

Constructs the exact, deterministic 3,472 baseline operations comprising:
- Hash 1 Block 1: 1,697 operations (Schedule: 502 ops, Compression: 1,187 ops, Feedforward: 8 ops)
- Hash 2 Block 0: 1,775 operations (Schedule: 563 ops, Compression: 1,212 ops)
Total = 3,472 operations.
"""

from typing import List, Dict, Any
import json
import os


def generate_canonical_manifest() -> List[Dict[str, Any]]:
    manifest: List[Dict[str, Any]] = []

    # =========================================================================
    # HASH 1 (Block 1): 1,697 Operations
    # =========================================================================

    # 1. Block 1 Message Schedule (502 operations)
    # W18: 6 ops (sigma0: 5 ops, add: 1 op)
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR7",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA0", "operation_type": "ROTR",
        "description": "Hash 1 Schedule W18: sigma0(W3) rotr 7", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR18",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA0", "operation_type": "ROTR",
        "description": "Hash 1 Schedule W18: sigma0(W3) rotr 18", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.SHR3",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA0", "operation_type": "SHR",
        "description": "Hash 1 Schedule W18: sigma0(W3) shr 3", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.XOR1",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA0", "operation_type": "XOR",
        "description": "Hash 1 Schedule W18: sigma0(W3) xor 1", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.XOR2",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA0", "operation_type": "XOR",
        "description": "Hash 1 Schedule W18: sigma0(W3) xor 2", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W18.ADD",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 1 Schedule W18: C18 + sigma0(W3)", "baseline_cost": 1
    })

    # W19: 1 op (add)
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W19.ADD",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 1 Schedule W19: C19 + W3", "baseline_cost": 1
    })

    # W20: 6 ops (sigma1: 5 ops, xor: 1 op)
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W20.SIGMA1.ROTR17",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA1", "operation_type": "ROTR",
        "description": "Hash 1 Schedule W20: sigma1(W18) rotr 17", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W20.SIGMA1.ROTR19",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA1", "operation_type": "ROTR",
        "description": "Hash 1 Schedule W20: sigma1(W18) rotr 19", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W20.SIGMA1.SHR10",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA1", "operation_type": "SHR",
        "description": "Hash 1 Schedule W20: sigma1(W18) shr 10", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W20.SIGMA1.XOR1",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA1", "operation_type": "XOR",
        "description": "Hash 1 Schedule W20: sigma1(W18) xor 1", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W20.SIGMA1.XOR2",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "SIGMA1", "operation_type": "XOR",
        "description": "Hash 1 Schedule W20: sigma1(W18) xor 2", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W20.XOR_CONST",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "XOR", "operation_type": "XOR",
        "description": "Hash 1 Schedule W20: sigma1(W18) xor 0x80000000", "baseline_cost": 1
    })

    # W21: 5 ops (sigma1: 5 ops)
    for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH1.SCHEDULE.W21.SIGMA1.{sub}",
            "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
            "component": "SIGMA1", "operation_type": op_t,
            "description": f"Hash 1 Schedule W21: sigma1(W19) {sub}", "baseline_cost": 1
        })

    # W22..W29 (8 words * 6 ops = 48 ops)
    for t in range(22, 30):
        for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH1.SCHEDULE.W{t}.SIGMA1.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 1 Schedule W{t}: sigma1(W{t-2}) {sub}", "baseline_cost": 1
            })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.SCHEDULE.W{t}.ADD",
            "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 1 Schedule W{t}: sigma1(W{t-2}) + W{t-7}", "baseline_cost": 1
        })

    # W30: 7 ops (sigma1: 5 ops, add1: 1 op, add2: 1 op)
    for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH1.SCHEDULE.W30.SIGMA1.{sub}",
            "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
            "component": "SIGMA1", "operation_type": op_t,
            "description": f"Hash 1 Schedule W30: sigma1(W28) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W30.ADD1",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 1 Schedule W30: sigma1(W28) + W23", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.SCHEDULE.W30.ADD2",
        "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 1 Schedule W30: ... + sigma0_W15", "baseline_cost": 1
    })

    # W31..W63 (33 words * 13 ops = 429 ops)
    for t in range(31, 64):
        for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH1.SCHEDULE.W{t}.SIGMA1.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 1 Schedule W{t}: sigma1(W{t-2}) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("ROTR7", "ROTR"), ("ROTR18", "ROTR"), ("SHR3", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH1.SCHEDULE.W{t}.SIGMA0.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
                "component": "SIGMA0", "operation_type": op_t,
                "description": f"Hash 1 Schedule W{t}: sigma0(W{t-15}) {sub}", "baseline_cost": 1
            })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.SCHEDULE.W{t}.ADD1",
            "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 1 Schedule W{t}: sigma1 + W{t-7}", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.SCHEDULE.W{t}.ADD2",
            "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 1 Schedule W{t}: ... + sigma0", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.SCHEDULE.W{t}.ADD3",
            "hash": "HASH1", "block": "BLOCK1", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 1 Schedule W{t}: ... + W{t-16}", "baseline_cost": 1
        })

    # Schedule total: 6 + 1 + 6 + 5 + 48 + 7 + 429 = 502 ops.

    # 2. Block 1 Compression Rounds (1,187 operations)
    # Round 3 (3 ops)
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND3.T1.ADD_W3",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND3",
        "component": "T1", "operation_type": "ADD",
        "description": "Hash 1 Round 3: C_round3 + W3", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND3.STATE.ADD_E",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND3",
        "component": "STATE", "operation_type": "ADD",
        "description": "Hash 1 Round 3: e4 = d3 + T1", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND3.STATE.ADD_A",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND3",
        "component": "STATE", "operation_type": "ADD",
        "description": "Hash 1 Round 3: a4 = T1 + C_T2", "baseline_cost": 1
    })

    # Round 4 (specialized: 14 ops vs 20 ops)
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.CH.AND",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "CH", "operation_type": "AND",
        "description": "Hash 1 Round 4: e4 & Ch1", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.CH.XOR",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "CH", "operation_type": "XOR",
        "description": "Hash 1 Round 4: Ch0 ^ (e4 & Ch1)", "baseline_cost": 1
    })
    for sub in ["ROTR6", "ROTR11", "ROTR25", "XOR1", "XOR2"]:
        op_t = "ROTR" if "ROTR" in sub else "XOR"
        manifest.append({
            "operation_id": f"SHA256D.HASH1.ROUND4.SIGMA1.{sub}",
            "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
            "component": "SIGMA1", "operation_type": op_t,
            "description": f"Hash 1 Round 4: Sigma1(e4) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.T1.ADD1",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "T1", "operation_type": "ADD",
        "description": "Hash 1 Round 4: Sigma1(e4) + ch4", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.T1.ADD2",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "T1", "operation_type": "ADD",
        "description": "Hash 1 Round 4: ... + C_round4", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.MAJ.AND",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "MAJ", "operation_type": "AND",
        "description": "Hash 1 Round 4: a4 & M1", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.MAJ.XOR",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "MAJ", "operation_type": "XOR",
        "description": "Hash 1 Round 4: M0 ^ (a4 & M1)", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.T2.ADD",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "T2", "operation_type": "ADD",
        "description": "Hash 1 Round 4: Sigma0(a4) + maj4", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.STATE.ADD_E",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "STATE", "operation_type": "ADD",
        "description": "Hash 1 Round 4: e5 = d4 + T1_4", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH1.ROUND4.STATE.ADD_A",
        "hash": "HASH1", "block": "BLOCK1", "round": "ROUND4",
        "component": "STATE", "operation_type": "ADD",
        "description": "Hash 1 Round 4: a5 = T1_4 + T2_4", "baseline_cost": 1
    })

    # Rounds 5..14 (10 rounds * 19 ops = 190 ops; W_t = 0 bypass avoids ADD_W)
    for r in range(5, 15):
        # Sigma1: 5 ops
        for sub in ["ROTR6", "ROTR11", "ROTR25", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH1.ROUND{r}.SIGMA1.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 1 Round {r}: Sigma1(e) {sub}", "baseline_cost": 1
            })
        # Ch: 3 ops
        for sub, op_t in [("AND", "AND"), ("NOT_AND", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH1.ROUND{r}.CH.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
                "component": "CH", "operation_type": op_t,
                "description": f"Hash 1 Round {r}: Ch(e,f,g) {sub}", "baseline_cost": 1
            })
        # Sigma0: 5 ops
        for sub in ["ROTR2", "ROTR13", "ROTR22", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH1.ROUND{r}.SIGMA0.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
                "component": "SIGMA0", "operation_type": op_t,
                "description": f"Hash 1 Round {r}: Sigma0(a) {sub}", "baseline_cost": 1
            })
        # Maj: 3 ops
        for sub, op_t in [("AND1", "AND"), ("AND2", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH1.ROUND{r}.MAJ.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
                "component": "MAJ", "operation_type": op_t,
                "description": f"Hash 1 Round {r}: Maj(a,b,c) {sub}", "baseline_cost": 1
            })
        # Additions: 3 additions (T1_ADD_K, STATE_ADD_E, STATE_ADD_A)
        manifest.append({
            "operation_id": f"SHA256D.HASH1.ROUND{r}.T1.ADD_K",
            "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
            "component": "T1", "operation_type": "ADD",
            "description": f"Hash 1 Round {r}: h + Sigma1 + ch + K256[{r}]", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.ROUND{r}.STATE.ADD_E",
            "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 1 Round {r}: e = d + T1", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.ROUND{r}.STATE.ADD_A",
            "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 1 Round {r}: a = T1 + T2", "baseline_cost": 1
        })

    # Rounds 15..63 (49 rounds * 20 ops = 980 ops)
    for r in range(15, 64):
        # Sigma1: 5 ops
        for sub in ["ROTR6", "ROTR11", "ROTR25", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH1.ROUND{r}.SIGMA1.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 1 Round {r}: Sigma1(e) {sub}", "baseline_cost": 1
            })
        # Ch: 3 ops
        for sub, op_t in [("AND", "AND"), ("NOT_AND", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH1.ROUND{r}.CH.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
                "component": "CH", "operation_type": op_t,
                "description": f"Hash 1 Round {r}: Ch(e,f,g) {sub}", "baseline_cost": 1
            })
        # Sigma0: 5 ops
        for sub in ["ROTR2", "ROTR13", "ROTR22", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH1.ROUND{r}.SIGMA0.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
                "component": "SIGMA0", "operation_type": op_t,
                "description": f"Hash 1 Round {r}: Sigma0(a) {sub}", "baseline_cost": 1
            })
        # Maj: 3 ops
        for sub, op_t in [("AND1", "AND"), ("AND2", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH1.ROUND{r}.MAJ.{sub}",
                "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
                "component": "MAJ", "operation_type": op_t,
                "description": f"Hash 1 Round {r}: Maj(a,b,c) {sub}", "baseline_cost": 1
            })
        # Additions: 4 additions
        manifest.append({
            "operation_id": f"SHA256D.HASH1.ROUND{r}.T1.ADD_K",
            "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
            "component": "T1", "operation_type": "ADD",
            "description": f"Hash 1 Round {r}: h + Sigma1 + ch + K256[{r}]", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.ROUND{r}.T1.ADD_W",
            "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
            "component": "T1", "operation_type": "ADD",
            "description": f"Hash 1 Round {r}: ... + W[{r}]", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.ROUND{r}.STATE.ADD_E",
            "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 1 Round {r}: e = d + T1", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH1.ROUND{r}.STATE.ADD_A",
            "hash": "HASH1", "block": "BLOCK1", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 1 Round {r}: a = T1 + T2", "baseline_cost": 1
        })

    # 3. Block 1 Feedforward Additions (8 ops)
    for i, var in enumerate(["A", "B", "C", "D", "E", "F", "G", "H"]):
        manifest.append({
            "operation_id": f"SHA256D.HASH1.FEEDFORWARD.ADD_{var}",
            "hash": "HASH1", "block": "BLOCK1", "round": "FEEDFORWARD",
            "component": "FEEDFORWARD", "operation_type": "ADD",
            "description": f"Hash 1 Feedforward: H[{i}] + {var.lower()}", "baseline_cost": 1
        })

    # Hash 1 total: 502 + 3 + 14 + 190 + 980 + 8 = 1,697 ops.

    # =========================================================================
    # HASH 2 (Block 0): 1,775 Operations
    # =========================================================================

    # 1. Hash 2 Schedule (563 operations)
    # W16: 6 ops (sigma0: 5 ops, add: 1 op)
    for sub, op_t in [("ROTR7", "ROTR"), ("ROTR18", "ROTR"), ("SHR3", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W16.SIGMA0.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "SIGMA0", "operation_type": op_t,
            "description": f"Hash 2 Schedule W16: sigma0(W1) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W16.ADD",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W16: sigma0(W1) + W0", "baseline_cost": 1
    })

    # W17: 7 ops (sigma0: 5 ops, add1: 1 op, add2: 1 op)
    for sub, op_t in [("ROTR7", "ROTR"), ("ROTR18", "ROTR"), ("SHR3", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W17.SIGMA0.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "SIGMA0", "operation_type": op_t,
            "description": f"Hash 2 Schedule W17: sigma0(W2) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W17.ADD1",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W17: sigma0(W2) + W1", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W17.ADD2",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W17: ... + SIGMA1_W15", "baseline_cost": 1
    })

    # W18..W21 (4 words * 12 ops = 48 ops)
    # Each word: sigma1 (5 ops) + sigma0 (5 ops) + 2 adds = 12 ops
    for t in range(18, 22):
        for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.SIGMA1.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 2 Schedule W{t}: sigma1(W{t-2}) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("ROTR7", "ROTR"), ("ROTR18", "ROTR"), ("SHR3", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.SIGMA0.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
                "component": "SIGMA0", "operation_type": op_t,
                "description": f"Hash 2 Schedule W{t}: sigma0(W{t-15}) {sub}", "baseline_cost": 1
            })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.ADD1",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 2 Schedule W{t}: sigma1 + sigma0", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.ADD2",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 2 Schedule W{t}: ... + W{t-16}", "baseline_cost": 1
        })

    # W22: 13 ops (sigma1: 5 ops, sigma0: 5 ops, 3 adds)
    for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W22.SIGMA1.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "SIGMA1", "operation_type": op_t,
            "description": f"Hash 2 Schedule W22: sigma1(W20) {sub}", "baseline_cost": 1
        })
    for sub, op_t in [("ROTR7", "ROTR"), ("ROTR18", "ROTR"), ("SHR3", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W22.SIGMA0.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "SIGMA0", "operation_type": op_t,
            "description": f"Hash 2 Schedule W22: sigma0(W7) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W22.ADD1",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W22: sigma1 + sigma0", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W22.ADD2",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W22: ... + W6", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W22.ADD3",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W22: ... + 0x00000100", "baseline_cost": 1
    })

    # W23: 9 ops (sigma1: 5 ops, sigma0 const: 1 op, 3 adds)
    for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W23.SIGMA1.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "SIGMA1", "operation_type": op_t,
            "description": f"Hash 2 Schedule W23: sigma1(W21) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W23.SIGMA0_CONST",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "SIGMA0", "operation_type": "CONST",
        "description": "Hash 2 Schedule W23: SIGMA0_W8 precomputed constant", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W23.ADD1",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W23: sigma1 + W16", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W23.ADD2",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W23: ... + SIGMA0_W8", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W23.ADD3",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W23: ... + W7", "baseline_cost": 1
    })

    # W24..W29 (6 words * 7 ops = 42 ops)
    for t in range(24, 30):
        for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.SIGMA1.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 2 Schedule W{t}: sigma1(W{t-2}) {sub}", "baseline_cost": 1
            })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.ADD1",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 2 Schedule W{t}: sigma1 + W{t-7}", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.ADD2",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 2 Schedule W{t}: ... + W{t-16}", "baseline_cost": 1
        })

    # W30: 9 ops (sigma1: 5 ops, sigma0 const: 1 op, 3 adds)
    for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W30.SIGMA1.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "SIGMA1", "operation_type": op_t,
            "description": f"Hash 2 Schedule W30: sigma1(W28) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W30.SIGMA0_CONST",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "SIGMA0", "operation_type": "CONST",
        "description": "Hash 2 Schedule W30: SIGMA0_W15 precomputed constant", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W30.ADD1",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W30: sigma1 + W23", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W30.ADD2",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W30: ... + SIGMA0_W15", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.SCHEDULE.W30.ADD3",
        "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
        "component": "ADD", "operation_type": "ADD",
        "description": "Hash 2 Schedule W30: ... + W14", "baseline_cost": 1
    })

    # W31..W63 (33 words * 13 ops = 429 ops)
    for t in range(31, 64):
        for sub, op_t in [("ROTR17", "ROTR"), ("ROTR19", "ROTR"), ("SHR10", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.SIGMA1.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 2 Schedule W{t}: sigma1(W{t-2}) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("ROTR7", "ROTR"), ("ROTR18", "ROTR"), ("SHR3", "SHR"), ("XOR1", "XOR"), ("XOR2", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.SIGMA0.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
                "component": "SIGMA0", "operation_type": op_t,
                "description": f"Hash 2 Schedule W{t}: sigma0(W{t-15}) {sub}", "baseline_cost": 1
            })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.ADD1",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 2 Schedule W{t}: sigma1 + W{t-7}", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.ADD2",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 2 Schedule W{t}: ... + sigma0", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.SCHEDULE.W{t}.ADD3",
            "hash": "HASH2", "block": "BLOCK0", "round": "SCHEDULE",
            "component": "ADD", "operation_type": "ADD",
            "description": f"Hash 2 Schedule W{t}: ... + W{t-16}", "baseline_cost": 1
        })

    # Hash 2 schedule total: 6 + 7 + 48 + 13 + 8 + 42 + 8 + 429 = 563 ops.

    # 2. Hash 2 Compression (1,212 operations)
    # Rounds 0..7 (8 rounds * 20 ops = 160 ops)
    for r in range(8):
        for sub in ["ROTR6", "ROTR11", "ROTR25", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.SIGMA1.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Sigma1(e) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("AND", "AND"), ("NOT_AND", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.CH.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "CH", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Ch(e,f,g) {sub}", "baseline_cost": 1
            })
        for sub in ["ROTR2", "ROTR13", "ROTR22", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.SIGMA0.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "SIGMA0", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Sigma0(a) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("AND1", "AND"), ("AND2", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.MAJ.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "MAJ", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Maj(a,b,c) {sub}", "baseline_cost": 1
            })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.T1.ADD_K",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "T1", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: h + Sigma1 + ch + K256[{r}]", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.T1.ADD_W",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "T1", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: ... + W2[{r}]", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.STATE.ADD_E",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: e = d + T1", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.STATE.ADD_A",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: a = T1 + T2", "baseline_cost": 1
        })

    # Round 8: 19 ops (KW8_FOLD pre-folded constant saves 1 add)
    for sub in ["ROTR6", "ROTR11", "ROTR25", "XOR1", "XOR2"]:
        op_t = "ROTR" if "ROTR" in sub else "XOR"
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND8.SIGMA1.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "ROUND8",
            "component": "SIGMA1", "operation_type": op_t,
            "description": f"Hash 2 Round 8: Sigma1(e) {sub}", "baseline_cost": 1
        })
    for sub, op_t in [("AND", "AND"), ("NOT_AND", "AND"), ("XOR", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND8.CH.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "ROUND8",
            "component": "CH", "operation_type": op_t,
            "description": f"Hash 2 Round 8: Ch(e,f,g) {sub}", "baseline_cost": 1
        })
    for sub in ["ROTR2", "ROTR13", "ROTR22", "XOR1", "XOR2"]:
        op_t = "ROTR" if "ROTR" in sub else "XOR"
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND8.SIGMA0.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "ROUND8",
            "component": "SIGMA0", "operation_type": op_t,
            "description": f"Hash 2 Round 8: Sigma0(a) {sub}", "baseline_cost": 1
        })
    for sub, op_t in [("AND1", "AND"), ("AND2", "AND"), ("XOR", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND8.MAJ.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "ROUND8",
            "component": "MAJ", "operation_type": op_t,
            "description": f"Hash 2 Round 8: Maj(a,b,c) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH2.ROUND8.T1.ADD_KW8",
        "hash": "HASH2", "block": "BLOCK0", "round": "ROUND8",
        "component": "T1", "operation_type": "ADD",
        "description": "Hash 2 Round 8: h + Sigma1 + ch + KW8_FOLD", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.ROUND8.STATE.ADD_E",
        "hash": "HASH2", "block": "BLOCK0", "round": "ROUND8",
        "component": "STATE", "operation_type": "ADD",
        "description": "Hash 2 Round 8: e = d + T1", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.ROUND8.STATE.ADD_A",
        "hash": "HASH2", "block": "BLOCK0", "round": "ROUND8",
        "component": "STATE", "operation_type": "ADD",
        "description": "Hash 2 Round 8: a = T1 + T2", "baseline_cost": 1
    })

    # Rounds 9..14 (6 rounds * 19 ops = 114 ops; W_t = 0 zero bypass skips ADD_W)
    for r in range(9, 15):
        for sub in ["ROTR6", "ROTR11", "ROTR25", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.SIGMA1.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Sigma1(e) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("AND", "AND"), ("NOT_AND", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.CH.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "CH", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Ch(e,f,g) {sub}", "baseline_cost": 1
            })
        for sub in ["ROTR2", "ROTR13", "ROTR22", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.SIGMA0.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "SIGMA0", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Sigma0(a) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("AND1", "AND"), ("AND2", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.MAJ.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "MAJ", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Maj(a,b,c) {sub}", "baseline_cost": 1
            })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.T1.ADD_K",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "T1", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: h + Sigma1 + ch + K256[{r}]", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.STATE.ADD_E",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: e = d + T1", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.STATE.ADD_A",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: a = T1 + T2", "baseline_cost": 1
        })

    # Round 15: 19 ops (KW15_FOLD pre-folded constant saves 1 add)
    for sub in ["ROTR6", "ROTR11", "ROTR25", "XOR1", "XOR2"]:
        op_t = "ROTR" if "ROTR" in sub else "XOR"
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND15.SIGMA1.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "ROUND15",
            "component": "SIGMA1", "operation_type": op_t,
            "description": f"Hash 2 Round 15: Sigma1(e) {sub}", "baseline_cost": 1
        })
    for sub, op_t in [("AND", "AND"), ("NOT_AND", "AND"), ("XOR", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND15.CH.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "ROUND15",
            "component": "CH", "operation_type": op_t,
            "description": f"Hash 2 Round 15: Ch(e,f,g) {sub}", "baseline_cost": 1
        })
    for sub in ["ROTR2", "ROTR13", "ROTR22", "XOR1", "XOR2"]:
        op_t = "ROTR" if "ROTR" in sub else "XOR"
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND15.SIGMA0.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "ROUND15",
            "component": "SIGMA0", "operation_type": op_t,
            "description": f"Hash 2 Round 15: Sigma0(a) {sub}", "baseline_cost": 1
        })
    for sub, op_t in [("AND1", "AND"), ("AND2", "AND"), ("XOR", "XOR")]:
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND15.MAJ.{sub}",
            "hash": "HASH2", "block": "BLOCK0", "round": "ROUND15",
            "component": "MAJ", "operation_type": op_t,
            "description": f"Hash 2 Round 15: Maj(a,b,c) {sub}", "baseline_cost": 1
        })
    manifest.append({
        "operation_id": "SHA256D.HASH2.ROUND15.T1.ADD_KW15",
        "hash": "HASH2", "block": "BLOCK0", "round": "ROUND15",
        "component": "T1", "operation_type": "ADD",
        "description": "Hash 2 Round 15: h + Sigma1 + ch + KW15_FOLD", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.ROUND15.STATE.ADD_E",
        "hash": "HASH2", "block": "BLOCK0", "round": "ROUND15",
        "component": "STATE", "operation_type": "ADD",
        "description": "Hash 2 Round 15: e = d + T1", "baseline_cost": 1
    })
    manifest.append({
        "operation_id": "SHA256D.HASH2.ROUND15.STATE.ADD_A",
        "hash": "HASH2", "block": "BLOCK0", "round": "ROUND15",
        "component": "STATE", "operation_type": "ADD",
        "description": "Hash 2 Round 15: a = T1 + T2", "baseline_cost": 1
    })

    # Rounds 16..60 (45 rounds * 20 ops = 900 ops)
    for r in range(16, 61):
        for sub in ["ROTR6", "ROTR11", "ROTR25", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.SIGMA1.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "SIGMA1", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Sigma1(e) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("AND", "AND"), ("NOT_AND", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.CH.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "CH", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Ch(e,f,g) {sub}", "baseline_cost": 1
            })
        for sub in ["ROTR2", "ROTR13", "ROTR22", "XOR1", "XOR2"]:
            op_t = "ROTR" if "ROTR" in sub else "XOR"
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.SIGMA0.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "SIGMA0", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Sigma0(a) {sub}", "baseline_cost": 1
            })
        for sub, op_t in [("AND1", "AND"), ("AND2", "AND"), ("XOR", "XOR")]:
            manifest.append({
                "operation_id": f"SHA256D.HASH2.ROUND{r}.MAJ.{sub}",
                "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
                "component": "MAJ", "operation_type": op_t,
                "description": f"Hash 2 Round {r}: Maj(a,b,c) {sub}", "baseline_cost": 1
            })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.T1.ADD_K",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "T1", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: h + Sigma1 + ch + K256[{r}]", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.T1.ADD_W",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "T1", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: ... + W2[{r}]", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.STATE.ADD_E",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: e = d + T1", "baseline_cost": 1
        })
        manifest.append({
            "operation_id": f"SHA256D.HASH2.ROUND{r}.STATE.ADD_A",
            "hash": "HASH2", "block": "BLOCK0", "round": f"ROUND{r}",
            "component": "STATE", "operation_type": "ADD",
            "description": f"Hash 2 Round {r}: a = T1 + T2", "baseline_cost": 1
        })

    # Hash 2 compression total: 160 + 19 + 114 + 19 + 900 = 1,212 ops.

    return manifest


if __name__ == "__main__":
    ops = generate_canonical_manifest()
    total_cost = sum(x["baseline_cost"] for x in ops)
    print(f"Total Canonical Baseline Operations: {len(ops)}")
    print(f"Total Weighted Cost: {total_cost}")
    assert len(ops) == 3472, f"Expected 3472 operations, got {len(ops)}"
    assert total_cost == 3472, f"Expected 3472 weighted cost, got {total_cost}"

    # Check uniqueness of operation_ids
    ids = [x["operation_id"] for x in ops]
    assert len(ids) == len(set(ids)), f"Duplicate operation_ids found! {len(ids)} vs {len(set(ids))}"
    print("All 3,472 operation IDs are unique and reconciled!")

    # Save to combined_audit/canonical_operation_manifest.json
    out_path = os.path.join(os.path.dirname(__file__), "canonical_operation_manifest.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(ops, f, indent=2)
    print(f"Saved canonical manifest to {out_path}")
