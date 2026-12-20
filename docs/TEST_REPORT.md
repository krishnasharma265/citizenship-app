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

## 2026-12-18 — Phase 5 practice

Used the existing backend virtual environment and disposable Docker PostgreSQL 17 on loopback port 55433. The backend ran in process through FastAPI TestClient. Fixtures used isolated synthetic accounts and approvals through the existing import, submit and review operations. No changes to production content.

| Executed from backend | Observed result |
|---|---|
| Baseline alembic upgrade head, alembic check, pytest -q --tb=short | No drift. 46 passed in 21.15 s with one warning |
| Baseline ruff check ., ruff format --check ., mypy | Passed. 58 formatted files and 57 typed files |
| alembic revision --autogenerate -m practice | Generated and reviewed 2eb0f5165dd5 |
| alembic upgrade head, check, downgrade 980d51d34974, upgrade head, check | Passed on disposable database. Both checks reported no new operations |
| Initial focused pytest tests/test_practice.py -q --tb=short -x | Three passed and one failed. The injected recorder exception produced a sanitized HTTP 500. Updated the assertion to check the HTTP contract and unchanged session before retry |
| Final downgrade to 980d51d34974, upgrade head, alembic check | Passed after migration formatting. No drift |
| pytest -q --tb=short --show-capture=no | 53 passed in 35.76 s, zero skipped. One inherited Starlette TestClient httpx deprecation warning |
| ruff check ., ruff format --check ., mypy | Passed. 66 formatted files and 65 typed files |

Seven additional cases include both grading formats, random selection query structure, combined curriculum filters, mock exclusion, insufficient inventory, localization, option stability, guest expiry and pruning, authorized history, conflicting and identical concurrent requests, atomic rollback, event counts and content invalidation. Existing migration and module boundary checks ran in the full suite. Randomness distribution, load, hosted CI, browser behaviour, live worker scheduling, production security review and content clearance were outside this run.

## 2026-12-18 — Phase 6 examination engine

The Phase 5 baseline recorded 53 passing tests. Before changes, the existing locked environment passed Ruff lint, formatting (66 files) and strict Mypy (65 source files). A new temporary Docker PostgreSQL 17 instance on loopback port 55433 reached Phase 5 head without drift. The final combined run exercised all prior tests.

| Executed in backend virtual environment | Result |
|---|---|
| alembic revision --autogenerate -m examinations | Generated 6bb9e08194f5. Reviewed DDL and added progress check changes and freeze triggers |
| alembic upgrade head, check, downgrade 2eb0f5165dd5, upgrade head, check | Successful disposable round trip. Both checks reported no new operations |
| pytest tests/test_examinations.py -q -x --tb=short --show-capture=no | 6 passed in 15.67 s before strengthening concurrent creation and specification replacement assertions |
| pytest -q --tb=short --show-capture=no | 59 passed in 49.25 s. Zero skips and one inherited warning |
| ruff check ., ruff format --check ., mypy | Passed. 73 formatted files and 72 strictly typed files |

The synthetic suite used the existing ingestion, submission and independent approval operations in isolated PostgreSQL. It exercised bilingual random selection, shortage, pinned versions and order, answer recovery, hidden keys, foreign access, concurrent creation, conflicting saves, concurrent submit, 14/20 and 15/20, unanswered questions, terminal mutation protection, expiry and withdrawal. The module boundary test now includes examination dependencies and service isolation.

The timeout test persisted a simulated overdue attempt, rejected a late save, injected recorder failure after a write and retried the worker operation in a fresh unit of work. This verifies transaction recovery without waiting 45 minutes. A live worker process restart, real disconnection, production volume, browser tests, hosted CI and security audit were outside the run.

The installed Starlette testclient.py first imports httpx2. Its fallback to the installed httpx emits StarletteDeprecationWarning through FastAPI TestClient. The warning remains visible. Review test transport compatibility during a planned dependency update. No package or lockfile change was made.

A separate PostgreSQL transaction deleted eight synthetic completed attempts and found zero orphan item rows. The transaction was rolled back before removing the disposable container.

## 2026-12-18 — Phase 7 learning analytics

Verified the Phase 6 baseline against the prior 59-case report, then ran the full regression suite once with Phase 7. Used the locked backend virtual environment, FastAPI TestClient and a disposable PostgreSQL 17 Docker container on loopback port 55433. The database was removed afterward.

| Executed from backend | Actual result |
|---|---|
| Baseline alembic upgrade head, alembic check, ruff check ., ruff format --check ., mypy | Phase 6 head without drift. Ruff passed on 73 files and Mypy on 72 |
| alembic revision --autogenerate -m learning_progress | Generated 9ec0039a5560. Reviewed DDL and added evidence checks and mutation guard |
| alembic upgrade head, check, downgrade 6bb9e08194f5, upgrade head, check | Passed. Both checks reported no new operations |
| pytest tests/test_progress.py -q --tb=short --show-capture=no | 9 passed in 5.31 s before the batch recorder change |
| pytest -q --tb=short --show-capture=no | 68 passed in 59.47 s, zero skipped after batching. One existing Starlette TestClient httpx deprecation warning |
| ruff check ., ruff format --check ., mypy | Passed, 79 formatted files and 78 strictly typed files |

The suite exercised sample thresholds, empty activity, source separation, multi-concept grouping, Toronto spring DST, daily and weekly buckets, streaks, readiness reasons, publication replacement and withdrawal, concurrent retries, conflicting evidence, completion rollback, direct mutation rejection, erasure, ownership and module edges. Existing exam tests now verify separate dashboard outcomes and answer counts, missed-prompt isolation and batch rollback on worker failure. No materialized aggregates exist to rebuild.

No hosted CI, production load, browser rendering, accessibility audit, production data migration or regulatory review was executed. Synthetic publication checks do not confer production rights or approval.

## 2026-12-18 — Phase 8A mobile foundation

The host is Linux. Initial inspection found no Flutter, Dart, Java, Android SDK, adb or emulator on PATH. No usable Android target or KVM device was present. Downloaded the Flutter stable Linux 3.50.3 archive and verified its SHA-256 against the release manifest before extraction. The temporary SDK at /tmp/cp8/flutter includes Dart 3.14.3. The temporary package cache is /tmp/cp8/pub. These paths are local and disposable.

| Check executed | Result |
|---|---|
| flutter --version, flutter doctor -v | Flutter 3.50.3 and Dart 3.14.3. Android toolchain absent. Only Linux and Chrome detected, neither a requested mobile target |
| Backend contract inspection and bounded FastAPI TestClient probe | 43 OpenAPI paths, including the Phase 7 routes. GET /health/live returned HTTP 200 and status ok. First sandbox probe stalled, then the bounded external probe succeeded |
| flutter create --empty --platforms=android,ios --project-name citizenpath --org ca.citizenpath --no-pub mobile | Both host projects generated |
| flutter pub add flutter_riverpod dio go_router flutter_secure_storage and flutter gen-l10n | Dependencies resolved and locked. Generated English and French delegates |
| flutter analyze --no-pub | Four initial brace lint findings corrected. Final analysis found no issues |
| dart format --output=none --set-exit-if-changed lib test tool | 22 files, zero changes |
| flutter test --no-pub -r expanded | Final run passed 13 tests in about five seconds. Five core and eight widget tests |
| flutter test --no-pub -r expanded tool/branding.dart tool/previews.dart | Exported launcher assets and headless renders. Reran previews after loading MaterialIcons explicitly and inspected both outputs |
| Local Dart ApiClient.live against a temporary loopback Uvicorn instance | Actual Dio request returned HTTP 200 and decoded status ok. Server stopped. No database readiness or authenticated request tested |
| Android XML and iOS plist parsing | Manifests, resources, Info.plist and entitlement files parsed. Checked iOS icon dimensions |

The sandbox initially denied the Flutter test runner's required localhost socket. Rerunning with socket access exposed four test harness failures. Three French cases set the single locale instead of the platform locale list. One test retained a redundant semantics handle. Corrected the harness and verified the full suite. The first preview displayed missing icon glyphs in the headless font environment. Explicit icon font loading corrected the renders.

Coverage includes initialization and invalid configuration, release and URL validation, timeout settings, cancellation, failure mapping, mock platform storage isolation, all destinations, appearance changes, French localization, reusable controls, accessibility labels and Android/iOS tap-target guidelines. Large-text French layouts ran at 320×568, 844×390 and 1024×900 with 2× scaling. The [English light](screenshots/home-en.png) and [French dark](screenshots/home-fr-dark.png) previews are Flutter widget renders.

No Android build or execution was possible without the SDK, JDK and a target. No iOS build or execution occurred on Linux. Native key storage, signing, VoiceOver, TalkBack, physical-device connectivity and app-store packaging remain untested. The previous Phase 7 result of 68 passing backend tests is historical. The backend suite was not rerun during this mobile-only change.

## 2026-12-19 — Phase 8B mobile authentication

Restored temporary Flutter 3.50.3 under /tmp/cp8 after checking the archive against the release SHA-256. Used the enforced dependency lock and regenerated en/fr delegates. No Android system toolchain was installed.

| Automated check | Result |
|---|---|
| flutter test --no-pub -r expanded | 22 passed, including nine new authentication tests |
| flutter analyze --no-pub | No issues |
| dart format --output=none --set-exit-if-changed lib test tool | 26 files, zero changes |
| pytest tests/test_identity.py tests/test_foundation.py -q --tb=short --show-capture=no | 18 passed in 5.64 seconds on isolated PostgreSQL 18. Zero skipped. One existing Starlette TestClient httpx deprecation warning |
| Ruff check and format check on identity API, authentication service and identity tests | Passed |
| mypy src tests/test_identity.py | Passed on 65 source files |
| Temporary local Dart ApiClient against Uvicorn, FastAPI and PostgreSQL | Passed login, real HTTP cookie and CSRF exchange, rotation, bearer /me, logout and rejection of the revoked refresh. Seeded through TestClient and in-memory email |

The first race test relied on a zero-duration delay and checked before refresh began. Replaced it with an explicit signal from the fake transport. A new French dark 320×568 widget test at double text size exposed a 25-pixel header overflow. Constraining the language control resolved it. The initial live smoke correctly rejected testing mail outside the testing environment. The successful run explicitly selected testing.

Flutter used a simulated HTTPS adapter for concurrent 401s (eight reads sharing one refresh), logout during rotation, malformed cookies, session restoration, revocation, offline recovery, storage failures, protected navigation and bilingual account forms. Secure storage used a mock plugin and memory fixtures. Backend tests cover resend, CSRF and Origin rejection, single-use actions, refresh replay and session revocation. Only targeted backend suites ran.

No Android or iOS build, emulator, physical device, real Keystore or Keychain, TalkBack, VoiceOver, production TLS, SMTP delivery or browser UI was verified. See [remaining validation](MOBILE_AUTHENTICATION.md).

## 2026-12-19 — Phase 8C home and learning

| Check | Actual result |
|---|---|
| flutter analyze --no-pub | No issues |
| dart format --output=none --set-exit-if-changed lib test tool | 32 files, zero changes |
| flutter test --no-pub -r expanded test tool/previews.dart with PREVIEW_FONTS set to the SDK material_fonts directory | 32 passed, comprising 31 automated tests and one preview generator |
| pytest tests/test_content.py tests/test_progress.py -q --tb=short --show-capture=no | 27 passed in 3.36 seconds, zero skips, isolated PostgreSQL 18. One existing Starlette TestClient httpx deprecation warning |
| flutter doctor -v and flutter devices | Android SDK missing. Only Linux and Chrome detected. No Android build attempted |

Nine new learning tests exercise dashboard values, chapter and topic traversal, local filtering and title search, French guest access, exact source retrieval, adjacent lessons, signed completion, aggregate refresh, account isolation, 401 recovery, session expiry, offline retry, empty inventory, withdrawn lessons, expired references and removal during completion. A narrow French dark reader ran at 320×568 with 2× text. Its initial lifecycle simulation jumped directly from paused to resumed, which Flutter rejected. The corrected inactive-to-resumed transition confirmed withdrawal hides the open body.

The Flutter tests used a simulated Dio adapter. Backend tests separately exercised publication and progress against PostgreSQL. No live device-to-server or physical-device validation occurred. [English dashboard](screenshots/dashboard-en.png), [French dark dashboard](screenshots/dashboard-fr-dark.png) and [French test reader](screenshots/reader-fr-test.png) are 390×844 logical pixel headless renders at 2×. The dashboard uses empty test inventory and the reader uses synthetic fixture text. No draft was published. Native builds, TalkBack, VoiceOver, production connectivity, licensing, bilingual content review and release approval remain open.

## 2026-12-19 — Phase 8D mobile practice

| Check | Actual result |
|---|---|
| flutter analyze --no-pub | No issues |
| dart format --output=none --set-exit-if-changed lib test tool | 38 files, zero changes |
| flutter test --no-pub -r expanded | 42 passed, including 11 new practice tests |
| pytest tests/test_practice.py tests/test_content.py tests/test_progress.py tests/test_examinations.py tests/test_mobile_inventory.py -q --tb=short --show-capture=no | 41 passed in 11.05 seconds on isolated PostgreSQL 18. Zero skips and one inherited Starlette TestClient httpx deprecation warning |
| Ruff lint and format check on bootstrap, administration persistence and test_mobile_inventory.py | Passed |
| mypy src tests/test_mobile_inventory.py | No issues in 65 source files |
| Temporary Dart ApiClient exercise against Uvicorn, FastAPI and PostgreSQL | Passed guest and learner creation, submission, identical replay, continuation, completion, history and progress count checks |
| flutter doctor -v | Android SDK unavailable. No Android build attempted |

Flutter used a simulated Dio adapter. Coverage includes all, chapter and topic configuration, difficulty and count, guest and member credentials, CSRF, opaque options, both formats, correct and incorrect feedback, duplicate prevention, explicit retry after a lost response, summaries, history continuation and progress invalidation. It also covers empty inventory, 401, 404, 409, 410, guest timeout, return to a withdrawn question, non-replayed creation, radio semantics and French dark mode at 320×568 with double text size. The initial run passed 39 of 40. The fake adapter missed the /me/practice path. Corrected routing and added two regression cases before the final run.

The isolated inventory test exercised all six cards in English and French through real editorial and practice endpoints, with distinct editor and reviewer identities. A non-testing app using the same disposable database rejected a fresh marked import, excluded the test chapter and could not draw its questions. The separate loopback smoke used the Dart transport with two French guest turns and two English signed-in turns. Replaying each answer yielded one learner history entry and two learner observations. Temporary servers were stopped. No live production system, physical device, native screen reader, real mail delivery or app packaging was tested.

## 2026-12-19 — Phase 8E timed mock examinations

Confirmed the [Phase 8D handoff](PROGRESS.md) and [official evidence](research/legal/SOURCES.md) against revision 1 of the engine. The final Flutter suite includes the previous 42 cases. No production inventory or official exam questions were used.

| Check | Actual result |
|---|---|
| flutter analyze --no-pub | No issues |
| dart format --output=none --set-exit-if-changed lib test tool | 45 files, zero changes |
| flutter test --no-pub -r expanded | 54 passed, including 12 new mock cases |
| pytest tests/test_mobile_exam.py tests/test_examinations.py tests/test_mobile_inventory.py tests/test_practice.py tests/test_progress.py tests/test_identity.py -q --tb=short --show-capture=no | 31 passed in 16.63 seconds on disposable PostgreSQL 18, zero skipped. One inherited Starlette TestClient httpx deprecation warning |
| Ruff lint and format verification of examination API, models, service and mobile exam fixture | Passed on four files |
| mypy src tests/test_mobile_exam.py | Passed on 65 source files |
| Local Dart ApiClient against FastAPI, Uvicorn and PostgreSQL | Passed dynamic overview, French creation and replay, quoted version save, saved answer retrieval, early timeout-only request, manual submission, review, history and progress totals |
| flutter doctor -v | Unable to locate Android SDK. No Android build attempted |

Flutter used a simulated Dio adapter, a controllable elapsed clock and a two-question, 90-second specification. Tests cover navigation, review flags, indicators, manual confirmation and duplicate protection, warning semantics, time expiry, network loss, unconfirmed answers, lost creation, save and submission responses, stale changes, restored server state, lifecycle resumption, withdrawn review, invalidation, authentication expiry, insufficient inventory, progress refresh, French dark mode and 2× text on a 320×568 layout. The initial run passed 53 of 54. The target assertion expected an entire standalone label inside a combined instructions widget. Corrected the assertion and wording and reran the suite.

The [isolated mock fixture](../backend/tests/test_mobile_exam.py) created 20 fresh mock-only identities, ten per format, in the reserved testing namespace. Separate test editor and reviewer accounts submitted and approved them through the API. The test checked ownership, both formats, history projection, timeout protection, stale manual submission, repeat submission and withdrawal-based review suppression. Existing engine tests covered exact deadline, concurrency, worker rollback and recovery, snapshot changes and grade boundaries. The loopback run used a separate disposable database and in-memory mail. Servers stopped after testing.

No device build, real OS termination, physical background timing, TalkBack, VoiceOver, production TLS, hosted worker operation or official content validation was performed. Process recovery tests start with server-owned saved answers and a fresh Flutter state. The live smoke exercised the transport independently of the widget runner. Production gates remain pending.

## 2026-12-19 — Phase 8F progress dashboard

Reviewed the Phase 8E completion record and its 54-test Flutter log. The current suite retains the mock lifecycle tests and checks report invalidation on finalization. No backend code or database schema changed.

| Check | Actual result |
|---|---|
| flutter analyze --no-pub | No issues |
| dart format --output=none --set-exit-if-changed lib test tool | 50 files, zero changes |
| flutter test --no-pub -r expanded | 62 passed, including eight new progress cases |
| pytest tests/test_progress.py tests/test_examinations.py -q --tb=short --show-capture=no | 15 passed in 5.56 seconds on disposable PostgreSQL 18. One inherited Starlette TestClient httpx deprecation warning |
| Temporary live Flutter repository test against FastAPI and PostgreSQL | One passed. Checked all eight views with independently approved synthetic mock inventory. An unanswered finalized French mock produced 0% mock accuracy, null practice accuracy, one completed exam, daily and weekly activity and no missed practice prompts |
| flutter doctor -v | Android SDK unavailable. No Android build or emulator run |

Widget tests used a simulated Dio adapter for missing and zero accuracy, server readiness reasons and status, streaks, chapter and concept breakdowns, review classification and source, filtered topic practice, completion refresh, inclusive dates, daily and weekly bars and semantic values, missed navigation without writes, offline retry, expired authentication, logout and account switching. French dark mode used 320 × 640 logical pixels at 2× text. The first run revealed a date header overflow, a text assertion mismatch and a stalled logout test. Interrupted that run, adjusted the picker header and simulated clock handling, and corrected the localized control finder before the passing full run.

The live check used a temporary loopback harness and in-memory credentials. Physical Android and iOS behaviour, TalkBack, VoiceOver, production HTTPS, large-volume latency and content quality remain unverified. All editorial, legal, security, privacy, operational and release gates remain in force.

## 2026-12-19 — Phase 8G account, settings and guidance

Verified the Phase 8F record and 62-test completion log before implementation. Backend routes, models, migrations and publication controls were unchanged, so the conditional backend regression run was unnecessary.

| Verification | Actual result |
|---|---|
| flutter analyze --no-pub | No issues |
| dart format --output=none --set-exit-if-changed lib test tool | 57 files, zero changes |
| flutter test --no-pub -r expanded | 77 passed, including 15 Phase 8G cases and the existing authentication, study, practice, mock and progress tests |
| Temporary live Flutter test with local FastAPI and disposable PostgreSQL 18 | One passed. Registered and verified a synthetic account, logged in twice, loaded and edited profile, rejected a stale version, cleared region, identified the current session, revoked the other session and confirmed loss of access. Requested recovery, read the empty French guidance inventory, rejected a wrong deletion password, accepted correct proof, cleared local credentials and verified login denial |
| flutter doctor -v | Unable to locate Android SDK. No Android build, emulator or device run |

Widget and unit checks cover conditional edits, signed writes, settings restoration in a fresh app scope, system theme, bold text, language switching, recovery, confirmed and cancelled revocation, listed-session ordering, deletion proof and confirmation, local cleanup, network loss, retries and authentication expiry. Synthetic guidance fixtures cover empty, expired, withdrawn and invalid-source responses, temporary checklist semantics, draft labels, official site confirmation, deceptive URL rejection and withdrawal during confirmation. French profile, security and guidance layouts exercised 320 × 568 logical pixels at double text size.

Flutter tests simulated the native settings and browser channel. No real browser launch, physical storage persistence, native Android or iOS compilation, screen reader, production email, final erasure worker or backup verification was performed. The live test used in-memory credential storage and a temporary loopback harness. No real account, document or policy was used or approved.

## Phase 8H · 2026-12-20

The [integration report](testing/INTEGRATION_TEST_REPORT.md) records 72 backend passes, zero skips, one deprecation warning, clean Ruff and Mypy checks, schema head and live outage recovery. The [device report](testing/DEVICE_TEST_REPORT.md) records failed tool lookups. No Flutter tests ran this phase. No APK or native results. See [issues](testing/KNOWN_ISSUES.md) and [readiness](testing/RELEASE_READINESS.md).

## Phase 8H.1 · 2026-12-20 · Development environment recovery

This follow-up supersedes the missing Flutter commands in the 8H run. See the [Ubuntu installation and device handoff](testing/DEVICE_TEST_REPORT.md#phase-8h1--ubuntu-recovery--2026-12-20).

| Command or check | Observed result |
|---|---|
| flutter --version and dart --version | Flutter 3.50.3 stable at 493b58a7f9, Dart 3.14.3 |
| java -version and ./gradlew --version (from mobile/android) | Corretto 17.0.21.1, Gradle 9.5.0 |
| flutter pub get --enforce-lockfile | Passed. Kept material_color_utilities 0.13.0, test_api 0.7.14 and vector_math 2.4.3 despite update notices. No lockfile change |
| flutter gen-l10n | Passed with project l10n.yaml and no tracked source change |
| flutter analyze --no-pub | No issues in 11.4 s |
| flutter test --no-pub -r expanded | 77 passed in 13 s |
| adb devices -l | No attached Android target. Flutter detected Linux and Chrome |
| alembic upgrade head, current and check | 9ec0039a5560, no new operations |
| Live backend | Dedicated PostgreSQL on 55434. API and worker active under user services. Both localhost:8000 health endpoints returned ok across commands |

The initial command-scoped API launch did not persist. Transient user services resolved that issue. No change to runtime code. Flutter tests use fixtures and mocked native channels. They provide no physical storage, Android lifecycle or iOS evidence.

### Android artifact

The [debug build command and verification](testing/DEVICE_TEST_REPORT.md#toolchain-checks-and-debug-build) succeeded. Gradle assembleDebug took 532.3 seconds. Android CMake 3.22.1 and SDK platform 35 were added under the user SDK during the build. APK v2 signature verified. Manifest inspection confirmed package, launcher and SDK levels. Both service health checks remained successful after the build. Doctor still reports unaccepted Android licenses and missing Linux desktop prerequisites. Neither blocked this APK.

- Path `mobile/build/app/outputs/flutter-apk/app-debug.apk`
- SHA-256 `7eda1c5bb9f26e71d36d3d7a295e50319be5a6eb10601d31427b842046c489d5`
- No installation, physical-device, emulator or iOS verification. The debug artifact is local and excluded from version control.

## Phase 9A · 2026-12-20 · Staff administration

Ubuntu 26.04, Node 22.23.2, local npm 11.21.3, Python 3.14 and isolated PostgreSQL 18. The offline npm cache was incomplete. npm 10.9.8 failed internally during peer resolution. A temporary npm 11 invocation installed the dependencies and produced the lockfile. No system npm upgrade. The initial lint command found no tests directory entries before browser cases were written. The completed tree passed.

| Command | Observed evidence |
|---|---|
| backend · alembic upgrade head and pytest -q | 73 passed in 61.45 s, zero skips, one existing Starlette TestClient deprecation warning |
| backend · ruff check, ruff format --check, mypy src tests migrations tools | Clean, 82 files formatted, 81 typed files passed |
| admin · npx --yes npm@11 install --prefer-offline --no-audit --no-fund | Installed 259 packages. Dependency vulnerability audit was not run |
| admin · npm run lint and npm run typecheck | Passed |
| admin · npm test | Four Vitest cases passed. Adapter-based concurrent 401 coalescing, bounded retries, changed-session isolation and abort handling |
| admin · npm run build | Strict TypeScript and Vite production build passed. Rollup discarded two unsupported Zod comment annotations. No deployment |
| admin · CP_TEST_DIR set to private disposable directory, npm run e2e | Final five Playwright cases passed in 17.0 seconds against live loopback FastAPI and PostgreSQL in headless Chrome |

The browser run used fresh MFA staff identities and a learner. Editor login, HttpOnly restoration, dashboard, search empty state, theme restoration, restricted deep link, confirmed logout and reload passed. Learner access was rejected and the cookie cleared. Reviewer navigation, horizontal fit at 360 × 740 and Escape dismissal passed. An intercepted context network failure exercised retry. An intercepted auditor logout failure verified that reload remained blocked. Browser tests used role and label queries. No screen reader or other browser engine was verified.

The backend suite covered registration role injection, CSRF, Origin, staff MFA, replay and revocation, concurrent rotation, role-specific audit denial, cross-account isolation and staff-context rejection after logout. Scanning the final browser and server logs found none of the generated fixture emails, passwords, MFA seeds or checked credential markers. This was a targeted check. No production HTTPS, penetration test or independent accessibility assessment was performed.

The disposable test cluster and enrollment files were removed. The existing mobile API and worker remained active and both mobile probes returned ok. These results do not complete Phase 8H.2 physical Android testing or iOS verification.

## Phase 9B · 2026-12-20 · Learning management

Used isolated PostgreSQL 18 databases for backend and browser testing. Alembic upgrade head and check passed. The production database and mobile catalogue were not migrated.

| Verification | Result |
|---|---|
| pytest -q | 75 passed in 51.88 s, no skips, one existing Starlette TestClient deprecation warning |
| Ruff check and format --check, Mypy src tests migrations tools | Passed. 83 files formatted and 82 source files typed |
| npm run lint, npm run typecheck, npm test | Passed. Seven Vitest tests including bilingual validation and signed mutation retry prevention |
| npm run build | Strict compilation and Vite production build passed. Rollup removed unsupported Zod comment annotations |
| npm run e2e | Six headless Chrome tests passed against real loopback FastAPI and PostgreSQL in 32.2 s |
| npm run e2e -- tests/learning.spec.ts | Extended workflow passed in 21.2 s after disabling offline mutation deferral |

The first Chrome authoring run caught a successful save followed by an invalid empty history key. Opening the server-returned key and ID fixed the failure. The final workflow created all four content types, selected exact sources and hierarchy pins, validated plain text, checked HTML rejection and preview safety, published a test chapter through an independent reviewer API session, created a replacement without altering the published revision, edited and submitted a bilingual lesson and confirmed withdrawal at a 390-pixel viewport. An offline save failed visibly. Reconnection did not replay the mutation. The test then explicitly saved the draft.

Backend cases checked role denial, history filters, pagination, exact revision lookup, stale versions, rollback-only imports, audit correlation and rollback on a deliberately failed audit insert. Existing publication, prerequisite, expiry, withdrawal, evidence, authentication and session regressions remained included. No physical-device, iOS, production, independent accessibility or load testing was performed.

## 2026-12-20 — Phase 9C

- Read-only inspection of cp_device found 9ec0039a5560, the original audit columns, the expected identity constraint and no canada-mock collision. No active database migration or data change. On disposable PostgreSQL 18, rehearsed the upgrade from 9ec0039a5560 through d89ad423c712 to f281ba374a29 with Alembic. `alembic check` found no pending schema changes. This verifies schema compatibility on a clean database. An active-data restore rehearsal is still required.
- Backend `pytest -q` passed 77 tests on a fresh isolated database after correcting an ambiguous inventory join and a missing test idempotency header. Coverage includes question validation, source and hierarchy links, pool isolation, revision races, unauthorized reads, stale decisions, shortage rejection, blocked activation, audit correlation, rollback and practice and exam regressions including pinned attempts and answer confidentiality. One Starlette TestClient/httpx deprecation warning. `ruff check`, `ruff format --check` and `mypy src tests migrations tools` passed.
- Admin `npm test` passed 9 tests across 3 files. `npm run lint` and `npm run build` (including TypeScript) passed. Vite emitted nonblocking dependency annotation warnings.
- `CP_TEST_DIR="$D" npm run e2e` passed 7 tests in headless Chrome against the local API and disposable cp_admin_test. Exercised staff sessions, denial and recovery, Phase 9B authoring, multiple-choice editing, escaped preview, true/false mock authoring, independent review, inventory filters, insufficient inventory and submission of a revised proposal. The active baseline stayed unchanged. No physical device, cross-browser, deployment or production content verification.

## 2026-12-20 — Phase 9D

- Isolated PostgreSQL 18 only. Upgraded a disposable database to Phase 9C f281ba374a29, then ran `alembic upgrade head` to ae9d20fe2310 and `alembic check` with no pending changes. Fresh test databases exercised the full migration chain. No active database upgrade, production approval or deployment.
- `pytest -q` passed 79 tests in 25.89 seconds. The initial regression run exposed an older fixture missing the bilingual attestation. Updated publication fixtures to perform explicit approval and separate publication. Tests cover staff queue access, filters, history, comparison, independent authority, missing verification and licensing, effective dates, expiry after approval, comments and correction requests, stale revision refusal, concurrent 200/412 decisions, audit rollback, supersession, immutable records, withdrawal and historical learner regressions. One existing Starlette TestClient/httpx deprecation warning.
- `ruff check`, `ruff format --check`, `mypy src tests migrations tools` and `git diff --check` passed. Admin `npm test` passed 11 tests in four files. `npm run lint`, Prettier checks and `npm run build` including TypeScript passed. Vite emitted nonblocking dependency annotation warnings.
- `CP_TEST_DIR="$D" npm run e2e` passed 7 tests in 27 seconds using headless Chrome, the loopback API and isolated synthetic identities. The first run timed out after submitting a comment. Waiting for the persisted timeline entry passed the focused rerun. The final full run covered narrow-screen source inspection, a comment, disabled approval before attestation, approval, reopening from the approved queue, publication and documented withdrawal. The bank regression covered plain-text script rejection and unchanged exam baseline. No cross-browser, mobile device or production verification.

## 2026-12-20 — Phase 9E

- Disposable PostgreSQL 18 on loopback only. Applied `alembic upgrade head` to the isolated admin fixture database. `alembic current` reported Phase 9D head ae9d20fe2310 and `alembic check` found no pending operations. No active database access or migration was needed.
- `pytest -q` passed 81 tests in 28.83 seconds on a fresh database. New coverage includes URL and script rejection, bilingual validation, source revisions and edit races, classification gates, licensing, verification gaps, legacy source pins, effective cutoffs, stale records, affected content, withdrawal, authorization and audit history. Existing editorial, rollback, immutable snapshot, learner, practice and exam regressions passed. One existing Starlette TestClient/httpx deprecation warning.
- `ruff check`, `ruff format --check`, `mypy src tests migrations tools` and `git diff --check` passed. Admin `npm test` passed 14 tests in five files. `npm run lint`, Prettier and `npm run build` including TypeScript passed. Nonblocking Vite dependency annotation warnings remain.
- `CP_TEST_DIR="$D" npm run e2e` passed eight headless Chrome tests in 28.9 seconds against the isolated local API and synthetic identities. An initial populated textarea lookup timed out. Selecting by accessible textbox role passed the focused rerun and full suite. Exercised source creation, unsafe URLs, escaped preview, missing evidence, revision editing, submission, history, rule and guide drafting, unavailable pins and existing independent review and withdrawal flows.
- The tests verify software controls using isolated fixtures. No external legal assertions or licenses were verified. No production content, device, cross-browser or deployment acceptance is implied.

## 2026-12-20 — Phase 9F

- Verified Phase 9E schema at ae9d20fe2310 on disposable PostgreSQL 18. Applied `alembic upgrade head` through b9f14ec31501. `alembic check` reported no pending operations. No active database migration.
- `pytest -q` passed 90 tests in 32.67 seconds on a fresh database. Coverage includes JSON and CSV, malformed files, size limits, bilingual checks, XSS, missing pins, pool conflicts, duplicate policies, actor permissions, CSRF and Origin, nonmutating previews, checksum and policy mismatch, stale receipts, concurrent replay, audit correlation, rollback, published predecessor immutability and learner regressions. An initial test found hyphenated receipt IDs where HTTP correlation uses compact hex. Corrected and retested. One existing Starlette TestClient/httpx warning.
- `pytest -q -s tests/benchmark_import.py` passed separately on a fresh isolated database. See [measured wall time, CPU and RSS](testing/IMPORT_PERFORMANCE_REPORT.md). `python -m citizenpath.import_content ../admin/public/import-v1/example.json` validated ten records locally.
- `ruff check`, `ruff format --check`, `mypy src tests migrations tools` and `git diff --check` passed. Admin `npm test` passed 16 tests including CSV formula escaping. ESLint, Prettier and `npm run build` with strict TypeScript passed. Vite emitted nonblocking dependency annotation warnings.
- `CP_TEST_DIR="$D" npm run e2e` passed nine headless Chrome tests in 38.6 seconds with the real local API and synthetic identities. Verified CSV error reporting and download, invalidation after policy changes, CSV and JSON draft execution, history after reload and existing staff workflows. No production, device or other browser verification.

## Phase 9G · 2026-12-20

- Isolated PostgreSQL 18 upgrade from b9f14ec31501 to ca907ac017ab and Alembic check passed. Fresh database pytest run passed 95 tests in 32.38 seconds with one Starlette TestClient deprecation warning. Ruff checks and format passed. Mypy passed 99 source files.
- Covered role and session boundaries, protected administrator, stale versions, rollback on event failure, audit immutability and filters, purpose-bound downloads, CSV escaping, erasure worker compatibility, D7 retention, empty windows, UTC boundaries and practice withdrawal independent of mock inventory. Existing authentication, import and editorial regressions passed.
- Admin typecheck, lint, 18 Vitest tests and production build passed. Playwright ran 11 tests in headless Chrome against the local API and disposable identities in 42.2 seconds. Verified MFA, account suspension and reactivation, reporting window, correlation filtering and both downloads. First run timed out on the Role locator. Using the accessible combobox name corrected the test.
- Fixed a PostgreSQL registration grouping error during focused testing. [Isolated analytics benchmark](testing/ANALYTICS_PERFORMANCE_REPORT.md) passed separately. No active database, production data or physical devices were used.

## Phase 9H · 2026-12-20

Fresh PostgreSQL tests passed 96/96 with one Starlette deprecation warning. Four targeted review and inventory tests passed again after adding hidden reference assertions. The three explicit benchmarks passed. Admin passed 18 unit and 11 Chrome tests, lint, typecheck and production build. Firefox passed a limited smoke test. Flutter analysis passed, with 77 regression tests and one separate live API test passing on the host. No WebKit or physical-device result.

See [commands, failed attempts and coverage](testing/ADMIN_INTEGRATION_REPORT.md), [database rehearsal](testing/DATABASE_MIGRATION_REPORT.md), [performance](testing/ADMIN_PERFORMANCE_REPORT.md), [security](testing/SECURITY_ASSESSMENT.md), [dependencies](testing/DEPENDENCY_AUDIT_REPORT.md) and [release gates](testing/PRODUCTION_READINESS_CHECKLIST.md).
