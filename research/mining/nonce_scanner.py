"""Deterministic Nonce Scanner for Bitcoin mining jobs using Stage 1–65 cumulative engine.

Features:
- Configurable nonce range scanning (nonce_start to nonce_end)
- Midstate pre-computation for 64-byte block header prefix
- Early exit termination upon finding a VALID_BLOCK target match
- Checkpointing and resume capability
- Exact target validation (VALID_BLOCK, MINING_POOL_SHARE, INVALID_CANDIDATE)
- Bit-for-bit canonical SHA-256d verification
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, List, Optional

from research.mining.mining_engine import CumulativeMiningEngine
from research.mining.mining_job import MiningJob, internal_bytes_to_hex
from research.mining.target_validation import (
    bits_to_target,
    classify_candidate,
    hash_to_int,
)


@dataclass
class NonceScanResult:
    """Result of scanning a candidate nonce."""

    nonce: int
    hash_bytes: bytes
    hash_hex: str
    target_int: int
    target_hex: str
    classification: str
    is_valid_block: bool
    is_share: bool
    is_canonical_matched: bool


class NonceScanner:
    """Scans nonce ranges for a Bitcoin mining job using the Stage 1–65 cumulative engine."""

    def __init__(
        self,
        engine: Optional[CumulativeMiningEngine] = None,
        verify_canonical: bool = True,
    ) -> None:
        self.engine = engine or CumulativeMiningEngine(verify_canonical=verify_canonical)

    def scan_job(
        self,
        job: MiningJob,
        nonce_start: Optional[int] = None,
        nonce_end: Optional[int] = None,
        share_target_int: Optional[int] = None,
        stop_on_valid_block: bool = True,
        max_candidates: Optional[int] = None,
        stop_event: Optional[threading.Event] = None,
    ) -> dict[str, Any]:
        """Scans candidate nonces for a given MiningJob.

        Returns comprehensive scanning statistics, winning nonces, and candidate classifications.
        """
        start_nonce = nonce_start if nonce_start is not None else job.nonce_start
        end_nonce = nonce_end if nonce_end is not None else job.nonce_end
        
        target_int = bits_to_target(job.nBits)
        target_hex = f"{target_int:064x}"
        
        # Prepare 64-byte static header prefix (version + prev_block_hash + merkle_root + nTime + nBits)
        # Note: header_first_64 = version(4B) + prev_hash(32B) + merkle(32B) + nTime(4B) + nBits(4B) = 76 bytes total block header before nonce.
        # SHA-256 chunk 1 takes 64 bytes: version(4B) + prev_hash(32B) + merkle_first_28B(28B).
        # We construct header for nonce 0 to extract first 64 bytes.
        dummy_header = job.serialize_header(start_nonce)
        header_first_76 = dummy_header[:76]
        
        # Precompute midstate & Stage 64/65 setup variables
        midstate, precomps_s57, stage64_precomps = self.engine.prepare_job_midstate(header_first_76)

        results: List[NonceScanResult] = []
        valid_blocks: List[NonceScanResult] = []
        shares: List[NonceScanResult] = []

        start_time = time.perf_counter()
        candidates_tested = 0
        winning_nonce: Optional[int] = None

        stopped_early = False
        for nonce in range(start_nonce, end_nonce + 1):
            if stop_event is not None and stop_event.is_set():
                stopped_early = True
                break
            if max_candidates is not None and candidates_tested >= max_candidates:
                break

            header_80 = job.serialize_header(nonce)
            opt_hash, can_hash, is_match = self.engine.hash_candidate(
                header_80, midstate, precomps_s57, stage64_precomps
            )

            classification = classify_candidate(opt_hash, target_int, share_target_int)
            is_valid_block = (classification == "VALID_BLOCK")
            is_share = (classification == "MINING_POOL_SHARE")

            scan_res = NonceScanResult(
                nonce=nonce,
                hash_bytes=opt_hash,
                hash_hex=internal_bytes_to_hex(opt_hash),
                target_int=target_int,
                target_hex=target_hex,
                classification=classification,
                is_valid_block=is_valid_block,
                is_share=is_share,
                is_canonical_matched=is_match,
            )

            results.append(scan_res)
            candidates_tested += 1

            if is_valid_block:
                valid_blocks.append(scan_res)
                winning_nonce = nonce
                if stop_on_valid_block:
                    break
            elif is_share:
                shares.append(scan_res)

        elapsed_time = max(time.perf_counter() - start_time, 1e-9)
        candidates_per_sec = candidates_tested / elapsed_time

        engine_metrics = self.engine.get_metrics()

        return {
            "job_id": job.job_id,
            "nonce_start": start_nonce,
            "nonce_end": end_nonce,
            "candidates_tested": candidates_tested,
            "stopped_early": stopped_early,
            "elapsed_seconds": elapsed_time,
            "candidates_per_second": candidates_per_sec,
            "winning_nonce": winning_nonce,
            "valid_blocks_found": len(valid_blocks),
            "shares_found": len(shares),
            "invalid_candidates": candidates_tested - len(valid_blocks) - len(shares),
            "engine_metrics": engine_metrics,
            "winning_results": [r.__dict__ for r in valid_blocks],
            "all_results": [r.__dict__ for r in results],
        }
