"""Pytest test suite for Full Stage 1 to Stage 65 Cumulative Bitcoin Mining Integration."""

from __future__ import annotations

import os
import pytest

from research.mining.mining_benchmark import run_mining_benchmark
from research.mining.mining_engine import CumulativeMiningEngine
from research.mining.mining_job import MiningJob
from research.mining.nonce_scanner import NonceScanner
from research.mining.target_validation import bits_to_target, classify_candidate


def test_mining_job_serialization() -> None:
    """Verifies exact 80-byte header construction and field serialization."""
    job = MiningJob(
        job_id="test_job",
        version=1,
        prev_block_hash=bytes(32),
        merkle_root=bytes(32),
        nTime=1231006505,
        nBits=0x1d00ffff,
    )
    header80 = job.serialize_header(2083236893)
    assert len(header80) == 80
    assert header80[76:80] == (2083236893).to_bytes(4, "little")


def test_engine_exactness_genesis() -> None:
    """Verifies bit-for-bit hash equality against canonical oracle for Genesis Block."""
    engine = CumulativeMiningEngine(verify_canonical=True)
    scanner = NonceScanner(engine=engine, verify_canonical=True)
    
    genesis_job = MiningJob(
        job_id="Genesis",
        version=1,
        prev_block_hash=bytes(32),
        merkle_root=bytes.fromhex("4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b")[::-1],
        nTime=1231006505,
        nBits=0x1d00ffff,
    )
    
    scan_res = scanner.scan_job(
        genesis_job,
        nonce_start=2083236893,
        nonce_end=2083236893,
        stop_on_valid_block=False,
    )
    
    all_res = scan_res["all_results"]
    assert len(all_res) == 1
    rec = all_res[0]
    
    assert rec["is_canonical_matched"] is True
    assert rec["is_valid_block"] is True
    assert rec["hash_hex"] == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def test_target_classification() -> None:
    """Verifies target decoding and candidate nonce classification."""
    target_genesis = bits_to_target(0x1d00ffff)
    assert target_genesis == 0x00000000FFFF0000000000000000000000000000000000000000000000000000
    
    # Valid block hash (lower than target)
    valid_hash = bytes.fromhex("000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")[::-1]
    cls_valid = classify_candidate(valid_hash, target_genesis)
    assert cls_valid == "VALID_BLOCK"
    
    # Invalid candidate hash (higher than target)
    invalid_hash = bytes.fromhex("0000000100000000000000000000000000000000000000000000000000000000")[::-1]
    cls_invalid = classify_candidate(invalid_hash, target_genesis)
    assert cls_invalid == "INVALID_CANDIDATE"


def test_full_mining_benchmark_execution() -> None:
    """Runs full mining benchmark suite and verifies generated JSON and Markdown artifacts."""
    summary = run_mining_benchmark()
    
    assert summary["overall_exactness"] is True
    assert summary["total_test_vectors"] == 6
    
    metrics = summary["cumulative_metrics"]
    assert metrics["hash_mismatches"] == 0
    assert metrics["canonical_ops_per_candidate"] == 4688
    assert metrics["optimized_ops_per_candidate"] == 4264
    assert metrics["gross_ops_saved_per_candidate"] == 424
    
    # Verify file output existence
    mining_dir = os.path.join("research", "mining")
    assert os.path.exists(os.path.join(mining_dir, "mining_results.json"))
    assert os.path.exists(os.path.join(mining_dir, "mining_operation_ledger.json"))
    assert os.path.exists(os.path.join(mining_dir, "mining_report.md"))
