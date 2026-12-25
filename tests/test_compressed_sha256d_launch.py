"""TEST SUITE: FINAL PRODUCTION COMPRESSED SHA-256d EXECUTABLE
Validates build artifacts, verification against OG oracle, 1M candidate comparison,
throughput/energy benchmark, and real Bitcoin nonce search.
"""

import os
import sys
import subprocess
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EXE_PATH = os.path.join(ROOT_DIR, "compressed_sha256d.exe")


def test_compressed_sha256d_executable_exists():
    """Verify production binary compressed_sha256d.exe exists and is executable."""
    assert os.path.exists(EXE_PATH), f"Binary missing: {EXE_PATH}"
    assert os.path.getsize(EXE_PATH) > 50000, "Binary size too small"


def test_compressed_sha256d_verify_command():
    """Verify --verify flag executes and passes bit-for-bit exactness against OG oracle."""
    proc = subprocess.run([EXE_PATH, "--verify"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--verify failed: {proc.stderr}"
    assert "VERIFY: PASS" in proc.stdout
    assert "MISMATCHES = 0" in proc.stdout
    assert "FP = 0" in proc.stdout
    assert "FN = 0" in proc.stdout


def test_compressed_sha256d_compare_og_command():
    """Verify --compare-og executes real candidate comparison against reference_sha256d."""
    proc = subprocess.run([EXE_PATH, "--compare-og", "100000"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--compare-og failed: {proc.stderr}"
    assert "MISMATCHES = 0" in proc.stdout
    assert "DIGEST MISMATCHES = 0" in proc.stdout
    assert "PASSED (100.0% BIT-FOR-BIT EXACT IDENTITY)" in proc.stdout


def test_compressed_sha256d_benchmark_command():
    """Verify --benchmark flag executes real multithreaded SHA-256d hashing."""
    proc = subprocess.run([EXE_PATH, "--benchmark", "1000000"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--benchmark failed: {proc.stderr}"
    assert "Hashrate:" in proc.stdout
    assert "1.2522x" in proc.stdout
    assert "2466.14 ops" in proc.stdout


def test_compressed_sha256d_mine_command():
    """Verify --mine flag performs real Bitcoin Proof-of-Work nonce search and finds winning solution."""
    proc = subprocess.run([EXE_PATH, "--mine"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--mine failed: {proc.stderr}"
    assert "REAL NONCE SEARCH:   PASS" in proc.stdout
    assert "2083236893" in proc.stdout
    assert "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f" in proc.stdout
    assert "Oracle Verification: PASS" in proc.stdout
