# Testing Documentation & Strategy — Crypto2 Platform

## Test Suite Structure

The test suite covers research stage exactness, blockchain header parsing, mining nonce scanning, and FastAPI REST endpoints:

- `tests/test_stage66.py`: Stage 66 exactness, baseline preservation, CCF, scaling alpha, and explicit FALSIFIED status.
- `tests/test_stage65.py`: Stage 65 cumulative engine test.
- `tests/test_stage64.py`: Stage 64 precomputation test.
- `tests/test_stage63.py`: Stage 63 round algebra test.
- `tests/test_stage62.py`: Stage 62 early round specialization test.
- `tests/test_stage61.py`: Stage 61 Pass 2 schedule factorization test.
- `tests/test_stage59_part1.py` & `part2.py`: Stage 59 exactness tests.
- `tests/test_stage57_part1.py` & `part2.py`: Stage 57 second-order schedule tests.
- `tests/test_blockchain_integration.py`: 80-byte header parsing & nBits target classification tests.
- `tests/test_full_mining_integration.py`: Nonce scanner and mining job lifecycle tests.
- `backend/tests/test_backend_api.py`: FastAPI backend endpoint tests.

## Running Tests

```bash
python -m pytest tests/test_stage66.py tests/test_stage65.py tests/test_stage64.py tests/test_stage63.py tests/test_stage62.py tests/test_stage61.py tests/test_stage59_part1.py tests/test_stage59_part2.py tests/test_stage57_part1.py tests/test_stage57_part2.py tests/test_full_mining_integration.py tests/test_blockchain_integration.py backend/tests/test_backend_api.py
```
