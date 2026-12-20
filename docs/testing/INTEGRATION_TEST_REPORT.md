# Phase 8H integration · 2026-12-20

**Backend passed. Mobile end-to-end execution blocked.** All journey results below use FastAPI TestClient with real PostgreSQL. Only the probes and anonymous progress request used the live HTTP server.

## Environment and commands

Linux, uv 0.13.12, CPython 3.14.10, PostgreSQL 18.6. Docker responded to `docker ps` outside the sandbox. Existing containers were left alone. Used host binaries and the locked backend environment. No installations. The sandbox denied socket creation, so loopback execution used approved host access.

The following command record omits generated secrets, logging redirections and the rtk wrapper. D was a private temporary directory. The bootstrap password file contained a fresh random value. PGPASSWORD and POSTGRES_TEST_PASSWORD used that value. The development URL pointed to cp_dev on the same port with role cp_test. JWT and Fernet keys were freshly generated. The test configuration replaces the URL and keys. Use the [README test procedure](../../README.md#integration-tests-and-quality-checks) for a separate disposable Compose alternative.

```sh
initdb -D "$D/db" -U cp_test --auth=scram-sha-256 --pwfile="$D/password"
pg_ctl -D "$D/db" -o "-p 55433 -k $D -h 127.0.0.1" -l "$D/log" start
createdb -h 127.0.0.1 -p 55433 -U cp_test cp_dev
createdb -h 127.0.0.1 -p 55433 -U cp_test cp_test
cd backend
source .venv/bin/activate
alembic upgrade head
alembic current
alembic check
python -m citizenpath.workers.run &
uvicorn citizenpath.bootstrap:create_app --factory --no-access-log &
curl -i http://localhost:8000/health/{live,ready}
curl -i http://localhost:8000/api/v1/me/progress
uv run --locked --offline pytest -q
pytest -q tests/test_mobile_inventory.py -k study
ruff check
ruff format --check .
mypy
```

Head 9ec0039a5560, no pending schema changes. Worker process observed running with no logged cycle errors. No live mail dispatch or live erasure job demonstrated. Initial HTTP probes both returned 200. Anonymous progress returned 401. After stopping the worker and running pg_ctl stop, liveness stayed 200 and readiness returned generic 503. A restart without port options hit occupied port 5432. Repeating the explicit start above restored readiness to 200 without API restart. Stopped API and cluster and removed temporary data and keys.

Baseline 71 passed. New study test passed alone. Recreated only the disposable cp_test database and repeated the full suite. **72 passed, zero skipped, one warning in 64.07 seconds.** Ruff passed, 81 files formatted. Mypy passed on 80 source files.

## Journey and failure evidence

| Area | Passed backend evidence | Remaining mobile evidence |
|---|---|---|
| Identity | test_identity covers registration, verification, login, profile, rotation, concurrent refresh, replay revocation, recovery, reset, logout, deletion proof, denial after deletion and erasure routine | Real mail links, cold restoration, expired access handling, remote session controls and account switching |
| Learning and guidance | test_study_history reads localized lessons and checklists, repeats completions and practice answers and checks two events per category against a second account with zero. test_content checks invalid pins, expiry and withdrawal | Navigation, language and theme changes, browser handoff and dashboard refresh |
| Practice and progress | test_mobile_inventory, test_practice and test_progress cover both languages, guest and member sessions, pre-answer fields, expiry, history, evidence concurrency and erasure | Network loss, cached state and retry after interruption |
| Mock | test_mobile_exam and test_examinations cover separate inventory, unauthorized access, shortage, stale versions, repeat submission, deadline recovery and review restrictions | Background, termination, reconnect and device clock behaviour |

The new opt-in study fixture extends the original bilingual cards with two lessons and a synthetic guide. The chapter, two topics, concepts, six practice questions and separate mock inventory use test-only names and API import, editor submission and reviewer approval. Learner activity creates history through API calls. Existing lower-level tests also use direct database fixtures. No synthetic data was published to the development server or production. No Flutter client connected. See [device report](DEVICE_TEST_REPORT.md).
