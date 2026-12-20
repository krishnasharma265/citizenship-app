# Phase 9G analytics benchmark · 2026-12-20

Run `pytest -q -s tests/benchmark_analytics.py` from the locked backend environment on isolated PostgreSQL 18 using the test suite database configuration. Each of 5,000 synthetic learners has a credential, lesson observation, practice session and completed mock attempt. Half the sessions complete and half the mock results pass. The fixture uses a fixed UTC observation time and rolls back. Each window runs eleven sequential dashboard aggregations in one transaction.

| UTC days | First ms | Next ten median ms | Next ten max ms | Python CPU seconds for eleven | Process peak KiB |
|---|---:|---:|---:|---:|---:|
| 7 | 66.20 | 37.39 | 42.94 | 0.106 | 140736 |
| 30 | 40.81 | 37.81 | 39.33 | 0.090 | 140736 |
| 90 | 38.57 | 37.51 | 39.24 | 0.093 | 140736 |

Wall time includes local SQL round trips and projections. Linux peak RSS is cumulative for pytest including setup. CPU and memory exclude PostgreSQL. First calls share database caches. HTTP, readiness, browser rendering, concurrent load, large editorial inventories and long histories were outside this measurement. These results support direct SQL aggregation for development. Repeat with representative scale and concurrent traffic before capacity planning.
