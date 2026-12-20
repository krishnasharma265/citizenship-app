# Phase 9H integration report · 2026-12-20

**Technical stabilization passed within the available environments. Production is blocked.** All publication and migration activity used synthetic records on a private PostgreSQL 18 cluster. The browser database and backend regression database were separate. There was no live customer data, external mail delivery, production publication, specification activation or deployment.

## Results by workflow

| Scope | Verified evidence |
|---|---|
| 9A staff entry | Staff MFA, restoration, restricted routes, learner denial, session listing and logout in Chrome. API tests cover rotation, ownership and revocation. |
| 9B learning | Synthetic chapters, topics, concepts and bilingual lesson revisions through authoring, revision history and exact parent associations. |
| 9C bank | Chrome created separate practice and mock questions and a review-only proposal. API tests cover inventory filters, pinned attempts, withdrawal, answer confidentiality and timeout recovery. |
| 9D editorial | Submission, independent decisions, approval separate from publication, rejection, correction, replacement and withdrawal. Explicit 404 checks for rejected and draft references. |
| 9E legal | Source registration, evidence checks, bilingual guidance and learner reads. No legal authority conferred on fixtures. |
| 9F imports | JSON and CSV validation and confirmation, invalid files, duplicates, stale previews, retry behavior, rollback and receipt history. |
| 9G staff | Account filters, suspension, reactivation, role restrictions, revocation, analytics, correlated audit retrieval and both CSV downloads. |
| Cross-application | Real learner API completions from six disposable accounts. Two writes for the last learner increased aggregate completion count once. API tests cover English and French reads, practice evidence, unchanged historical pins and separate mock scoring. Host Flutter used real HTTP to read published chapters, topics, lessons and pinned references in English and French. |

## Execution record

- Backend locked environment with POSTGRES_TEST_PASSWORD for isolated cp_test on loopback 55433. Ran `pytest -q --tb=short` (96 passed, 43.61 s), then `pytest -q --tb=short tests/test_review.py tests/test_question_admin.py` (4 passed, 3.70 s). No test skips. `ruff check`, `ruff format --check` and `mypy src tests migrations tools` passed. See [benchmarks](ADMIN_PERFORMANCE_REPORT.md) and [restore evidence](DATABASE_MIGRATION_REPORT.md).
- Started `uvicorn citizenpath.bootstrap:create_app --factory --no-access-log --port 8001` and `python -m citizenpath.workers.run` with isolated testing settings. GET /health/live and /health/ready returned ok. Observed worker process running and graceful API shutdown. Worker functions were exercised in erasure, cleanup and mail recovery tests. No heartbeat or end-to-end production delivery claim. Structured lifecycle and request logs were observed. Tests verify safe errors and correlation.
- In admin ran `npm run lint`, `npm run typecheck`, `npm test` (18 passed), `npm run build` (passed) and `CP_TEST_DIR="$D" npm run e2e` (11 passed in 46.2 s). Headless Chrome used Vite on localhost:5173 and the real API. Checked form labels, table roles, narrow navigation at 360×740, focus transfer and return, Escape, light and dark themes. Firefox 156.0.1 via geckodriver 0.37.1 in headless mode passed MFA, Users table and dark theme. WebKit runtime absent. No accessibility certification.
- In mobile ran `adb devices` (empty), `flutter analyze --no-pub` (clean), `flutter test --no-pub -r expanded` (77 passed). For the opt-in host test, run backend test_mobile_inventory.py::test_study_history in isolated cp_test and start the testing API on 127.0.0.1:8001 against that same database. Run `flutter test --no-pub -r expanded test/live_study.dart` (1 passed). The real learning client used an in-memory credential store for public reads. No Android installation, native storage, lifecycle or iOS verification.
- [Security assessment](SECURITY_ASSESSMENT.md) and [advisory checks](DEPENDENCY_AUDIT_REPORT.md) document independent limits.

## Defects and reruns

- **Medium, resolved**. Staff question listing slowed after large draft imports. Reused a unique recursive result through a left join. Median dropped from 1,901 to 114 ms. Repeated benchmark, inventory, publication and browser checks passed.
- **Low, resolved**. Two foundation tests inherited testing mail settings while checking development defaults. Clear mail mode and public origin in the test fixture. Fresh run with the same testing environment passed.
- **Low, open**. Starlette warns about its httpx TestClient integration. Review during a planned dependency update.
- Harness issues included an unset temporary directory in the initial environment writer, a missing logs.json fixture in the first Chrome run and Firefox driver request format and submit selector mismatches. Corrected the local commands and reran successfully. No product security changes.

No confirmed unresolved critical or high administration defect. Legacy registration dates and worker heartbeat remain unavailable. Follow the [consolidated checklist](PRODUCTION_READINESS_CHECKLIST.md) for remaining work and approvals.
