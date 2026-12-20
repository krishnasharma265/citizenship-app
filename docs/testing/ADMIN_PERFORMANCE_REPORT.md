# Administration performance · Phase 9H

Ubuntu 26.04 x86-64, Core i7-13620H, about 14.8 GiB RAM, Python 3.14.10 and loopback PostgreSQL 18 with pg_stat_statements. Disposable local measurements include ASGI TestClient, authentication, serialization and database round trips. Browser rendering and network transit are excluded. Background test activity and cache state varied.

Run the backend suite on fresh cp_test followed by `pytest -qs tests/benchmark_analytics.py tests/benchmark_import.py` and `pytest -qs tests/benchmark_staff.py`. Use a private service only. Imports persist drafts in that disposable database. The read benchmark used 2,415 question revisions, 2,279 sources, 11,489 releases and 12,528 editorial audit events. Session fixtures add accounts on each pass.

| Read workload | Requests | Median ms | Maximum ms |
|---|---:|---:|---:|
| Accounts | 10 | 5.40 | 32.60 |
| Practice question bank | 10 | 114.30 | 168.67 |
| Review queue | 10 | 10.28 | 11.96 |
| Source registry | 10 | 68.44 | 70.49 |
| Audit offset 25 | 10 | 19.61 | 35.91 |
| Mixed reads, four threads | 25 | 32.60 | 413.00 |

Both passes returned 75/75 HTTP 200. Before correction question median was 1,901 ms and mixed maximum 5,746 ms. Generic EXPLAIN showed a projected recursive subplan with an estimate above three million rows and JIT optimization. Joining the unique invalid set once preserved the eligibility predicate. Account row lock statement mean fell from 333 to 29.5 ms across 75 calls. This includes execution and waiting. It is not a direct measurement of lock wait alone. The leading non-lock statement by cumulative execution time after correction averaged 12.26 ms across 15 calls with 269,115 shared buffer hits and zero reads. PostgreSQL reported 36 MB database size, zero deadlocks and zero temporary bytes. Read test process peak RSS was 132,568 KiB. No database CPU or private RSS sampling.

| JSON records | Validation seconds | Confirmation seconds | Python CPU seconds | Peak KiB |
|---|---:|---:|---:|---:|
| 100 | 0.059 | 0.067 | 0.100 | 144488 |
| 1,000 | 0.054 | 0.332 | 0.269 | 147688 |
| 10,000 | 0.898 | 3.950 | 3.132 | 150760 |

Totals across batches of at most 500. All 23 previews and 23 confirmations succeeded. With 5,000 additional synthetic learners the direct dashboard medians for 7, 30 and 90 UTC dates were 133.89, 133.33 and 134.66 ms, respectively, across ten calls after one warmup per window. Peak RSS was 142,964 KiB. Earlier [9G measurements](ANALYTICS_PERFORMANCE_REPORT.md) used a different database state. RSS includes test setup. Repeat on production-like hardware with longer histories and mixed writes before setting capacity targets.
