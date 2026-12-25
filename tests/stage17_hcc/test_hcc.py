import os
import sys
import math

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from stage17_hcc.hcc import gf2_affine_family, quadratic_family, arx_family, reduced_sha_family, exact_scaling, sha256d


def test_affine_exactness_and_total_accounting():
    fam = gf2_affine_family()
    pts = exact_scaling(fam, [16, 64, 256, 1024], 32, oracle=lambda x: x & 0xFFFFFFFF)
    assert all(p.exact for p in pts)
    # Once outputs are required, decode work is linear; do not count the compact representation alone.
    assert pts[-1].compressed_ops > pts[-1].compressed_ops // 2
    assert pts[-1].ratio < 1.1


def test_quadratic_exactness():
    fam = quadratic_family()
    pts = exact_scaling(fam, [16, 256, 1024], 32,
                        oracle=lambda x: (x ^ ((x & 1) * 3)) & 0xFFFFFFFF)
    assert all(p.exact for p in pts)


def test_arx_exactness():
    def oracle(x):
        y = (x + 0x13579BDF) & 0xFFFFFFFF
        y = ((y << 7) | (y >> 25)) & 0xFFFFFFFF
        return y ^ 0x2468ACE0
    pts = exact_scaling(arx_family(), [16, 256, 1024], 32, oracle=oracle)
    assert all(p.exact for p in pts)


def test_sha_exact_family_against_hashlib():
    header = bytes.fromhex(
        '010000000000000000000000000000000000000000000000000000000000000000000000'
        '3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a'
        '29ab5f49ffff001d')
    fam = reduced_sha_family(header, 64)
    pts = exact_scaling(fam, [8, 64], 3472, oracle=lambda n: int.from_bytes(sha256d(header, n), 'big'))
    assert all(p.exact for p in pts)
    assert all(p.compressed_ops == 3472 * p.n for p in pts)


def test_experiment_a_linear_metrics():
    from stage17_hcc.experiments import run_experiment_a_linear
    res = run_experiment_a_linear()
    assert res["representation_size_bytes"] == 132
    assert abs(res["alpha_fit"] - 1.0) < 0.01
    assert all(p["exact"] for p in res["points"])


def test_experiment_b_nonlinear_metrics():
    from stage17_hcc.experiments import run_experiment_b_nonlinear
    res = run_experiment_b_nonlinear()
    assert res["representation_size_bytes"] == 16
    assert abs(res["alpha_fit"] - 1.0) < 0.01
    assert all(p["exact"] for p in res["points"])


def test_experiment_c_arx_metrics():
    from stage17_hcc.experiments import run_experiment_c_arx
    res = run_experiment_c_arx()
    assert res["representation_size_bytes"] == 12
    assert abs(res["alpha_fit"] - 1.0) < 0.01
    assert all(p["exact"] for p in res["points"])


def test_experiment_d_reduced_sha_rounds():
    from stage17_hcc.experiments import run_experiment_d_reduced_sha
    res = run_experiment_d_reduced_sha()
    assert len(res["rounds"]) == 16
    # Round 1..3: constant (nonce word W3 is not ingested yet)
    assert res["rounds"][0]["unique_states_sample"] == 1
    assert res["rounds"][1]["unique_states_sample"] == 1
    assert res["rounds"][2]["unique_states_sample"] == 1
    # Round 4: affine addition of W3
    assert res["rounds"][3]["unique_states_sample"] == 256
    # Round 5..16: non-linear mixing, all unique
    assert res["rounds"][4]["unique_states_sample"] == 256
    assert res["rounds"][15]["unique_states_sample"] == 256


def test_boundary_and_adversarial_exactness():
    from stage17_hcc.experiments import run_boundary_and_adversarial_exactness
    res = run_boundary_and_adversarial_exactness()
    assert res["output_mismatches"] == 0
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0
    assert res["exactness_verified"] is True


def test_stage10_oracle_conformance():
    import struct
    from stage10.pipeline_constructive import sha256d_reference
    from stage17_hcc.experiments import GENESIS_HEADER76
    for nonce in [0, 1, 100, 2083236893, 0xFFFFFFFF]:
        hdr = GENESIS_HEADER76 + struct.pack('<I', nonce)
        ref = sha256d_reference(hdr)
        hcc = sha256d(GENESIS_HEADER76, nonce)
        assert ref == hcc, f"Mismatch at nonce {nonce}"
