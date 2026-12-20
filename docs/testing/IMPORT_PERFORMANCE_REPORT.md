# Phase 9F import performance

Measured on 2026-12-20 using the locked backend environment, loopback PostgreSQL 18 and FastAPI TestClient. One editor sent sequential JSON requests against a fresh disposable cp_test database. The workload repeats the ten-record [synthetic mixed template](../../admin/public/import-v1/example.json) with distinct keys and matching exact references. Each batch contains sources, curriculum, practice and mock questions and a guide with a checklist. Every application response was checked for validated or completed status.

| Records | Atomic batches | Input bytes | Preview wall s | Execute wall s | Process CPU s | Peak RSS KiB |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 1 × 100 | 45,686 | 0.061 | 0.063 | 0.098 | 131,308 |
| 1,000 | 2 × 500 | 459,178 | 0.052 | 0.317 | 0.260 | 143,596 |
| 10,000 | 20 × 500 | 4,617,754 | 0.737 | 3.959 | 3.150 | 146,284 |

Wall times sum time.perf_counter around each TestClient request, including response generation. Input bytes count each file once even though it is transmitted twice. CPU uses time.process_time across each workload including fixture generation. RSS is the Linux process high-water mark from resource.getrusage, cumulative across workloads in one pytest process. It includes the test runner, client and application. PostgreSQL CPU, memory, browser time, network latency and human confirmation delay are excluded.

One run per size in ascending order. Startup and warmed connections can affect results. The 1,000 and 10,000 workloads are multiple independent transactions. No single request above 500 records was accepted. These observations establish neither production throughput nor concurrent capacity.

## Reproduce

Use only the isolated test configuration from the project README with a fresh cp_test database on port 55433. Supply POSTGRES_TEST_PASSWORD privately. From backend/ with the locked environment active run the following.

```sh
pytest -q -s tests/benchmark_import.py
```

The MEASURE lines report records, input bytes, preview wall seconds, execution wall seconds, CPU seconds and peak RSS KiB in that order. The test writes 11,100 disposable drafts. Destroy the isolated fixture database after inspection. Do not point this benchmark at a development or production catalogue.
