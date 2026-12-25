"""
Unit tests for stage20_physical/workload.py
"""

from stage20_physical.workload import (
    compute_workload_a_scalar,
    compute_workload_b_scalar,
    compute_workload_c_scalar,
    compute_workload_d_scalar,
    compute_workload_e_scalar,
    compute_workload_f_scalar,
    compute_workload_g_trajectory,
    compute_workload_h_scalar,
    compute_workload_i_reduced_sha,
    compute_workload_j_sha256d
)

def test_workload_a_eval():
    # y = 3x^3 + 5x^2 - 7x + 11 mod 2^32
    # For x = 0: y = 11
    assert compute_workload_a_scalar(0) == 11
    # For x = 1: 3 + 5 - 7 + 11 = 12
    assert compute_workload_a_scalar(1) == 12

def test_workload_b_eval():
    res = compute_workload_b_scalar(0x12345678)
    assert isinstance(res, int)
    assert 0 <= res <= 0xFFFFFFFF

def test_workload_c_eval():
    out = compute_workload_c_scalar((1, 0, 0, 0))
    # Col 0 of MATRIX_C is [1, 5, 9, 13] + B [17, 19, 23, 29] = [18, 24, 32, 42]
    assert out == (18, 24, 32, 42)

def test_workload_d_eval():
    out = compute_workload_d_scalar((1, 1, 1, 1))
    # H4 * [1, 1, 1, 1]^T = [4, 0, 0, 0]
    assert out == (4, 0, 0, 0)

def test_workload_e_eval():
    # For x = 0: c0 = 41
    assert compute_workload_e_scalar(0) == 41

def test_workload_f_eval():
    res = compute_workload_f_scalar(0)
    assert isinstance(res, int)

def test_workload_g_trajectory():
    traj = compute_workload_g_trajectory(0xACE1, 10)
    assert len(traj) == 10
    assert len(set(traj)) == 10  # distinct states

def test_workload_h_eval():
    res = compute_workload_h_scalar(0x12345678)
    assert isinstance(res, int)

def test_workload_i_reduced_sha():
    state = compute_workload_i_reduced_sha(1)
    assert len(state) == 8
    assert all(isinstance(w, int) for w in state)

def test_workload_j_sha256d():
    h_bytes, meets_target = compute_workload_j_sha256d(2083236893)
    assert len(h_bytes) == 32
    assert isinstance(meets_target, bool)
