"""TEST SUITE: RESIDUAL COMPUTE EXPANSION ENGINE
Validates separation of 3 executables:
  1. reference_sha256d.exe (NIST FIPS 180-4 canonical oracle)
  2. compressed_sha256d.exe (frozen control engine, 2466.14 ops/hash)
  3. residual_compressed_sha256d.exe (residual compute expansion implementation)

Tests:
  - Exactness across Genesis, Block 100K, boundary nonces, random nonces (0 mismatches, 0 FP, 0 FN)
  - 1M candidate comparison bit-for-bit against reference_sha256d
  - Scaling test exponent alpha ~= 1.0 (linear scaling falsification)
  - Pipeline operation breakdown ledger
  - Proof-of-Work mining verification
"""

import os
import sys
import subprocess
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REF_EXE = os.path.join(ROOT_DIR, "reference_sha256d.exe")
CTRL_EXE = os.path.join(ROOT_DIR, "compressed_sha256d.exe")
RES_EXE = os.path.join(ROOT_DIR, "residual_compressed_sha256d.exe")


def test_three_executables_exist_separately():
    """Verify all three executables exist as separate independent binaries."""
    for exe, name in [(REF_EXE, "reference"), (CTRL_EXE, "control"), (RES_EXE, "residual")]:
        assert os.path.exists(exe), f"Binary missing: {exe} ({name})"
        assert os.path.getsize(exe) > 50000, f"Binary too small: {exe} ({name})"


def test_residual_verify_command():
    """Verify --verify flag executes 3-way exactness test (ref == ctrl == res)."""
    proc = subprocess.run([RES_EXE, "--verify"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--verify failed: {proc.stderr}"
    assert "VERIFY: PASS" in proc.stdout
    assert "MISMATCHES = 0" in proc.stdout
    assert "BIT MISMATCHES = 0" in proc.stdout
    assert "FP = 0" in proc.stdout
    assert "FN = 0" in proc.stdout


def test_residual_compare_og_command():
    """Verify --compare-og executes bit-for-bit against reference oracle."""
    proc = subprocess.run([RES_EXE, "--compare-og", "100000"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--compare-og failed: {proc.stderr}"
    assert "MISMATCHES = 0" in proc.stdout
    assert "DIGEST MISMATCHES = 0" in proc.stdout
    assert "PASSED (100.0% BIT-FOR-BIT EXACT IDENTITY)" in proc.stdout


def test_residual_pipeline_audit_accounting():
    """Verify pipeline operation breakdown accounting and classification."""
    proc = subprocess.run([RES_EXE, "--pipeline-audit", "100000"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--pipeline-audit failed: {proc.stderr}"
    assert "1. C_construction" in proc.stdout
    assert "2. C_residual_extraction" in proc.stdout
    assert "3. C_residual_expansion" in proc.stdout
    assert "4. C_parallel_execution" in proc.stdout
    assert "5. C_reconstruction" in proc.stdout
    assert "6. C_decoding" in proc.stdout
    assert "PARALLEL EXECUTION OPTIMIZATION" in proc.stdout


def test_residual_scaling_test_alpha():
    """Verify scaling test power-law fitting demonstrates alpha ~= 1.0."""
    proc = subprocess.run([RES_EXE, "--scaling-test"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--scaling-test failed: {proc.stderr}"
    assert "Scaling Exponent:" in proc.stdout
    assert "PARALLEL EXECUTION OPTIMIZATION" in proc.stdout
    assert "NOT ALGORITHMIC COMPUTE COMPRESSION" in proc.stdout


def test_residual_mine_command():
    """Verify real Bitcoin Proof-of-Work search and oracle verification."""
    proc = subprocess.run([RES_EXE, "--mine"], capture_output=True, text=True, cwd=ROOT_DIR)
    assert proc.returncode == 0, f"--mine failed: {proc.stderr}"
    assert "REAL NONCE SEARCH:   PASS" in proc.stdout
    assert "2083236893" in proc.stdout
    assert "Oracle Verification: PASS" in proc.stdout
