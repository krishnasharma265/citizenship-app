# Phase 1 verification · 2026-12-18

Local environment used uv 0.13.12, CPython 3.14.10 and Docker Compose v5.8.1. Commands below omit the workspace rtk wrapper. The CI workflow was created but has not run on GitHub.

| Check | Observed result |
|---|---|
| uv sync --directory backend --cache-dir /tmp/citizenpath-uv | Installed 30 packages including the editable project. Locked offline sync subsequently checked 30 packages. |
| timeout 30 backend/.venv/bin/pytest backend/tests -q | 11 passed, 1 warning in 0.20s on final run. |
| .venv/bin/ruff format . then .venv/bin/ruff format --check . in backend | Initially reformatted two files. Final check reported seven formatted files. |
| .venv/bin/ruff check . in backend | Passed. |
| .venv/bin/mypy in backend | Strict mode passed on seven files after correcting HTTP exception handler argument typing. |
| backend/.venv/bin/uvicorn citizenpath.bootstrap:create_app --factory --port 18080 --no-access-log | A local Python subprocess probe asserted HTTP 200 and exact JSON at /health/live before terminating the server. Shutdown completed. |
| docker compose config -q and docker compose up --build --wait backend | Configuration validated, image built and container healthy. |
| curl -fsS -i http://127.0.0.1:8000/health/live | HTTP 200, `{"status":"ok"}`, request ID and no-store header. Compose service and network removed with docker compose down. |
| git check-ignore and Python SHA-256 comparison | Ignored .env, backend/.env.production, private.key and virtual environment examples. All 26 existing research, archive and blueprint files matched the initial snapshot. |

Coverage includes environment precedence, malformed hosts, production guardrails, independent factories, lifecycle events, liveness, redacted HTTP and validation failures, unhandled error responses and request correlation.

Sandbox restrictions blocked PyPI DNS, Docker access and local binding. The first sandboxed Pytest session stalled after eight cases and was terminated. The complete suite ran successfully twice outside the sandbox. Starlette warns that its TestClient integration with httpx is deprecated. Evaluate a supported replacement before upgrading the test stack. No warning suppression applied.

No production deployment, security audit, database checks, readiness probe or performance validation was performed. This evidence applies to the Phase 1 foundation only.

# Phase 2 verification · 2026-12-18

Before edits, the existing 11 tests passed in 0.19s with the known Starlette warning. Ruff lint and formatting passed and strict Mypy checked seven files. No blocking foundation issue.

Added SQLAlchemy 2.0.59 with asyncio support, asyncpg 0.32.0 and Alembic 1.20.1 via uv add and regenerated the lock. Local quality commands used the backend virtual environment. Corrected import ordering, formatting, a Ruff timeout naming issue and an inferred Any return from the readiness scalar before the final run.

| Command or check | Final evidence |
|---|---|
| ruff check . and ruff format --check . | Passed, 13 files formatted |
| mypy | Strict check passed, 12 source files |
| pytest -q with POSTGRES_TEST_PASSWORD | 22 passed in 0.59s, zero skipped, one existing Starlette TestClient deprecation warning |
| docker compose --profile test config -q and up --build -d --wait | Backend, PostgreSQL 17 and separate tmpfs test database healthy |
| alembic heads, upgrade head, current, check through compose exec | Successful. No head or current revision. No new upgrade operations detected. PostgreSQL relation listing contained only alembic_version. |
| Stop development PostgreSQL, request both probes and restart PostgreSQL | Ready initially ok, then HTTP 503 with safe error and correlation ID, live HTTP 200, ready HTTP 200 after restart without API restart |
| docker compose --profile test down --volumes | Removed only the disposable cp2verify project and its verification volume |

Integration tests used loopback port 55433 and a dedicated database. Demonstrated injected scoped access, pool return and disposal, permanent session close, commit, explicit and implicit rollback, application and database exceptions, subsequent session reuse and repeatable Alembic upgrades. The transaction probe used a temporary table scoped to a single database connection. No feature schema migration or downgrade was available to exercise.

Compose verification used project cp2verify and a separate temporary environment file. Hosted CI, production permissions, TLS, failover, backups, cancellation under load and pool sizing remain unverified.

# Phase 3 verification · 2026-12-18

Before editing, started the cp3verify test profile on PostgreSQL 17. All 22 inherited tests ran in 0.66 seconds, Ruff lint and formatting and strict Mypy passed, alembic upgrade head and check passed. The existing Starlette warning was nonblocking.

uv added argon2-cffi 25.1.0, PyJWT 2.15.1, cryptography 51.0.1, email-validator 2.4.0 and PyOTP 2.12.5. Generated and reviewed the first revision on the isolated database. Executed upgrade head, check, downgrade base, upgrade head and check. Both checks reported no new operations. Corrected Mypy errors in a query result and test ASGI application narrowing. The API and worker build initially succeeded. A later duplicate worker rebuild encountered a Docker registry DNS failure. Compose now runs both processes from the same local backend image.

| Final command or exercise | Result |
|---|---|
| ruff check . and ruff format --check . | Passed, 35 formatted files |
| mypy | Passed, 34 source files |
| alembic upgrade head and alembic check | Passed, no model drift |
| pytest -q --tb=short | 28 passed, zero skipped, one existing Starlette httpx TestClient deprecation warning in 3.87 seconds |
| docker compose up --wait --no-build --pull never backend worker after backend rebuild and database upgrade | Both processes started using the same image |
| HTTP smoke from worker container via Compose network | CSRF 200, registration 202, encrypted local mail decrypted privately, verify 204, login 200, profile 200, refresh 200, closing 202. PostgreSQL count was zero after worker erasure. |

The additional tests cover JWT signature, claims and algorithm rejection, capabilities, CSRF, rate limits, concurrent replay fencing, password reset, preferences, revocation, inactivity, staff OTP replay, lease recovery, retries, expiry and cleanup. No email left the local environment. No hosted CI, live SMTP, real user data, public frontend, independent security audit, load test or production rollout.

# Phase 4 verification · 2026-12-18

Baseline before edits used disposable PostgreSQL 17 and the locked backend environment. All 28 previous tests passed, Ruff check and format passed, strict Mypy passed and Alembic upgrade head and check reported no drift.

Generated revision 980d51d34974 on the test database. Reviewed the table changes and added freeze triggers. Executed alembic upgrade head, check, downgrade 39be6d18f7f2, upgrade head and check. The reverse migration was exercised only on the disposable test database. Both checks found no new operations. Fixed type annotations and a SQL expression typing issue before the final run.

| Final command or exercise | Observed evidence |
|---|---|
| ruff check . and ruff format --check . | Passed, 58 files formatted |
| mypy | Passed, 57 source files |
| alembic upgrade head and alembic check | Passed without new operations |
| pytest -q with isolated PostgreSQL | 46 passed in 5.29 seconds, zero skipped. One inherited Starlette httpx TestClient deprecation warning. |
| python -m citizenpath.import_content content/canada.demo.json | Ten records passed local validation |
| python -m citizenpath.import_content --schema | Generated schema matches the tested bundle definition |
| Docker Compose API and separate development PostgreSQL | Built the image, applied both revisions from scratch, checked drift and confirmed empty public lessons |
| CLI dry-run and repeated apply against Docker | Synthetic MFA editor authenticated over HTTP. Test harness supplied the prompted token in memory. Dry-run left zero releases and audit rows. Apply created ten drafts and ten audit rows. Second apply returned ten unchanged with counts steady. Lessons, practice prompts, chapters and guidance stayed empty. |
| Documentation verification | Six legal research SHA-256 checksums unchanged. Relative links and fenced blocks checked. |

Eighteen additional test cases cover bilingual validation, option labels and key validity, schema consistency, duplicate keys and properties, official links, unsafe text, rights gates, law dates, module imports, prerequisite cycles, transaction rollback, review permissions, stale versions, publication, source replacement, expiration, withdrawal, SQL immutability, pool separation and public answer redaction. Synthetic clearance metadata was used only in isolated tests. No real content approval or licensing decision was performed. Hosted CI, high-volume performance, browser rendering and editorial security audits were not executed.
