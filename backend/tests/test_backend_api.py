"""Pytest test suite for FastAPI backend endpoints (Stage 1–100 audited API)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_api_status_endpoint() -> None:
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ONLINE"
    assert data["total_stages"] == 100
    assert data["canonical_baseline_ops"] == 4592
    assert data["stage57_61_64_ops"] == 4233
    assert data["cumulative_engine_ops"] == 3987
    assert data["gross_ops_saved"] == 605
    assert data["exactness_mismatches"] == 0
    assert data["exponential_scaling_demonstrated"] is False
    assert data["physical_energy_measured"] is False


def test_api_research_endpoint() -> None:
    response = client.get("/api/research")
    assert response.status_code == 200
    data = response.json()
    assert data["total_stages"] == 100
    assert data["exactness"] is True
    assert data["mismatches"] == 0
    assert data["stage70_work"] == 3987


def test_api_stages_endpoint() -> None:
    response = client.get("/api/stages")
    assert response.status_code == 200
    data = response.json()
    assert "stages" in data
    assert data["total_stages"] == 100
    assert len(data["stages"]) == 100
    assert "outcome_counts" in data


def test_api_benchmark_endpoint() -> None:
    response = client.get("/api/benchmark")
    assert response.status_code == 200
    data = response.json()
    assert data["canonical_miner"]["candidate_ops"] == 4592
    assert data["factorized_miner_s64"]["candidate_ops"] == 4233
    assert data["cumulative_miner"]["candidate_ops"] == 3987


def test_api_block_validate_endpoint() -> None:
    genesis_hex = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
    response = client.post("/api/block/validate", json={"header_hex": genesis_hex})
    assert response.status_code == 200
    data = response.json()
    assert data["is_canonical_matched"] is True
    assert data["is_valid_block"] is True
    assert data["calculated_hash_hex"] == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def test_api_block_validate_malformed_hex_returns_400() -> None:
    resp = client.post("/api/block/validate", json={"header_hex": "zzzz"})
    assert resp.status_code == 400
    resp2 = client.post("/api/block/validate", json={"header_hex": "00" * 10})
    assert resp2.status_code == 400


def test_api_mining_lifecycle() -> None:
    start_resp = client.post("/api/mining/start", json={
        "job_id": "pytest_job",
        "nonce_start": 2083236890,
        "nonce_end": 2083236895,
        "max_candidates": 10,
    })
    assert start_resp.status_code == 200

    status_resp = client.get("/api/mining/status")
    assert status_resp.status_code == 200

    stop_resp = client.post("/api/mining/stop")
    assert stop_resp.status_code == 200
    assert stop_resp.json()["status"] == "STOPPED"
