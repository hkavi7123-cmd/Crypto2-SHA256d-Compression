"""Stage 68: Message-Schedule Dependency Graph Compression.

Constructs the explicit directed acyclic dependency graph (DAG) for both Pass 1 Chunk 2
W[0..63] and Pass 2 Chunk 1 U[0..63]. Classifies every node as CONSTANT, HEADER_INVARIANT,
or NONCE_TAINTED, measures exact duplicate-subexpression (CSE) counts after Stage 57/61
factorization, and verifies bit-for-bit schedule reconstruction and final SHA-256d output.
"""

from __future__ import annotations

from typing import Any

from research.common.sha256d_audit_utils import (
    canonical_sha256d_instrumented,
    hashlib_sha256d,
    load_real_headers,
    optimized_sha256d_instrumented,
    prepare_header_precomps_instrumented,
)


def analyze_schedule_dag(initial_classes: list[str]) -> dict[str, Any]:
    """Propagates taint classes through W[i] = s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16]."""
    assert len(initial_classes) == 16
    classes = list(initial_classes)
    edges = 0
    sigma0_evals_needed: dict[int, int] = {}
    sigma1_evals_needed: dict[int, int] = {}
    per_word: list[dict[str, Any]] = []

    for i in range(16, 64):
        srcs = [(i - 2, "s1"), (i - 7, "id"), (i - 15, "s0"), (i - 16, "id")]
        edges += 4
        tainted_inputs = 0
        header_inputs = 0
        const_inputs = 0
        for idx, fn in srcs:
            cls = classes[idx]
            if cls == "NONCE":
                tainted_inputs += 1
                if fn == "s0":
                    sigma0_evals_needed[idx] = sigma0_evals_needed.get(idx, 0) + 1
                elif fn == "s1":
                    sigma1_evals_needed[idx] = sigma1_evals_needed.get(idx, 0) + 1
            elif cls == "HEADER":
                header_inputs += 1
            else:
                const_inputs += 1

        if tainted_inputs > 0:
            node_cls = "NONCE"
        elif header_inputs > 0:
            node_cls = "HEADER"
        else:
            node_cls = "CONST"
        classes.append(node_cls)
        per_word.append({
            "word": i,
            "class": node_cls,
            "nonce_deps": tainted_inputs,
            "header_deps": header_inputs,
            "const_deps": const_inputs,
        })

    # CSE opportunity exists only if the exact same sigma0(W[idx]) or sigma1(W[idx]) is used >1 time
    dup_s0 = sum(v - 1 for v in sigma0_evals_needed.values() if v > 1)
    dup_s1 = sum(v - 1 for v in sigma1_evals_needed.values() if v > 1)
    return {
        "total_nodes": 64,
        "expanded_nodes": 48,
        "dependency_edges": edges,
        "nonce_tainted_expanded": sum(1 for c in classes[16:] if c == "NONCE"),
        "header_invariant_expanded": sum(1 for c in classes[16:] if c == "HEADER"),
        "constant_expanded": sum(1 for c in classes[16:] if c == "CONST"),
        "duplicate_sigma0_cse_hits": dup_s0,
        "duplicate_sigma1_cse_hits": dup_s1,
        "unique_nonce_sigma0_calls": len(sigma0_evals_needed),
        "unique_nonce_sigma1_calls": len(sigma1_evals_needed),
        "first_full_nonce_saturated_word": next((w["word"] for w in per_word if w["nonce_deps"] == 4), None),
        "per_word_summary": per_word[:20],
    }


def run_stage68() -> dict[str, Any]:
    # Pass 1 Chunk 2: W[0..2]=HEADER, W[3]=NONCE, W[4]=CONST(0x80000000), W[5..14]=CONST(0), W[15]=CONST(0x280)
    p1_init = ["HEADER", "HEADER", "HEADER", "NONCE"] + ["CONST"] * 12
    # Pass 2 Chunk 1: U[0..7]=NONCE (depend on Pass 1 digest), U[8..15]=CONST padding
    p2_init = ["NONCE"] * 8 + ["CONST"] * 8

    p1_dag = analyze_schedule_dag(p1_init)
    p2_dag = analyze_schedule_dag(p2_init)

    # Verify exact W[0..63] and U[0..63] reconstruction across 6 headers x 8 nonces
    headers = load_real_headers()
    w_mismatches = 0
    u_mismatches = 0
    digest_mismatches = 0
    total_evals = 0
    for h in headers:
        pre, _ = prepare_header_precomps_instrumented(h["header76"])
        for i in range(8):
            nonce = (h["nonce"] + i) & 0xFFFFFFFF
            hdr80 = h["header76"] + nonce.to_bytes(4, "little")
            d_ref = hashlib_sha256d(hdr80)
            d_can, m_can = canonical_sha256d_instrumented(h["header76"], nonce, pre["midstate"])
            d_opt, m_opt = optimized_sha256d_instrumented(pre, nonce, use_boolean_min=False)
            total_evals += 1
            if m_opt["W"] != m_can["W"]:
                w_mismatches += 1
            if m_opt["U"] != m_can["U"]:
                u_mismatches += 1
            if d_opt != d_ref or d_can != d_ref:
                digest_mismatches += 1

    # Notice: each index idx is shifted by a FIXED offset (-2 for s1, -15 for s0), so
    # every nonce-tainted sigma0(W[idx]) and sigma1(W[idx]) is referenced at most ONCE!
    cse_ops_saved = (p1_dag["duplicate_sigma0_cse_hits"] + p1_dag["duplicate_sigma1_cse_hits"]
                     + p2_dag["duplicate_sigma0_cse_hits"] + p2_dag["duplicate_sigma1_cse_hits"]) * 5

    exact = w_mismatches == 0 and u_mismatches == 0 and digest_mismatches == 0
    status = "FALSIFIED" if cse_ops_saved == 0 else "PASS"
    return {
        "stage": "Stage 68",
        "title": "Message-Schedule Dependency Graph Compression",
        "description": "Builds W[0..63] and U[0..63] dependency DAGs, propagates taint classes, and searches for exact CSE savings.",
        "outcome": "PASS" if exact else "FAIL",
        "hypothesis_status": status,
        "pass1_chunk2_dag": p1_dag,
        "pass2_chunk1_dag": p2_dag,
        "aggregate_summary": {
            "headers_tested": len(headers),
            "total_candidate_evaluations": total_evals,
            "canonical_baseline_candidate_ops_primitive": 4592,
            "stage57_61_64_candidate_ops_primitive": 4233,
            "duplicate_sigma_cse_ops_saved": cse_ops_saved,
            "total_reconstruction_mismatches": w_mismatches + u_mismatches,
            "total_digest_mismatches": digest_mismatches,
            "exactness_verified": exact,
        },
        "interpretation": (
            f"DAG taint analysis shows W[0..63] has {p1_dag['nonce_tainted_expanded']} nonce-tainted and "
            f"{p1_dag['header_invariant_expanded']} header-invariant expanded words (saturated with 4/4 nonce deps at W[{p1_dag['first_full_nonce_saturated_word']}]). "
            f"Pass 2 U[0..63] has {p2_dag['nonce_tainted_expanded']}/48 nonce-tainted words (saturated at U[{p2_dag['first_full_nonce_saturated_word']}]). "
            f"Because sigma0(W[i-15]) and sigma1(W[i-2]) map each index bijectively at distinct offsets, duplicate CSE hits = 0 "
            f"(additional ops eliminated: {cse_ops_saved}, {status})."
        ),
    }
